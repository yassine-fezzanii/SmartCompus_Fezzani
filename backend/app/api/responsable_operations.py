from datetime import time
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_responsable, password_hash
from app.api.responsable_catalog import _commit, _get_or_404, _patch_values
from app.api.schemas import (
    AdmissionCreate,
    AdmissionGestion,
    AdmissionStatus,
    AdmissionUpdate,
    CreneauEmploiCreate,
    CreneauEmploiGestion,
    CreneauEmploiUpdate,
    DepartementCreate,
    DepartementGestion,
    DepartementUpdate,
    InscriptionEtudiantCreate,
    InscriptionEtudiantGestion,
    InscriptionEtudiantUpdate,
    GestionTarif,
    NoteEtudiantCreate,
    NoteEtudiantGestion,
    NoteEtudiantUpdate,
    PortalUser,
    TarifCreate,
    TarifUpdate,
    UserRole,
    UtilisateurCreate,
    UtilisateurUpdate,
    Weekday,
)
from app.db.models.academic import (
    Formation,
    Matiere,
    ProgrammeEtude,
    ProgrammeMatiere,
    Specialite,
    Tarif,
)
from app.db.models.operations import CreneauEmploi, Departement, InscriptionEtudiant, NoteEtudiant
from app.db.models.users_admissions import DemandePreinscription, Utilisateur
from app.db.session import get_db
from starlette.concurrency import run_in_threadpool

router = APIRouter(
    prefix="/responsable/gestion",
    tags=["responsable-gestion"],
    dependencies=[Depends(get_current_responsable)],
)


async def _response_rows(db: AsyncSession, statement: Any, schema: type[Any]) -> list[Any]:
    result = await db.execute(statement)
    return [schema.model_validate(dict(row._mapping)) for row in result]


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


async def _validate_active_responsable_removal(
    db: AsyncSession,
    user: Utilisateur,
    updates: dict[str, Any] | None = None,
) -> None:
    changes = updates or {}
    if user.role != "RESPONSABLE" or not user.est_actif:
        return
    removes_access = changes.get("role", user.role) != "RESPONSABLE" or changes.get("est_actif", True) is False
    if not removes_access:
        return
    active_count = await db.scalar(
        select(func.count())
        .select_from(Utilisateur)
        .where(Utilisateur.role == "RESPONSABLE", Utilisateur.est_actif.is_(True))
    ) or 0
    if active_count <= 1:
        raise _conflict("Le dernier compte Responsable actif ne peut pas être désactivé ou rétrogradé.")


@router.get("/users", response_model=list[PortalUser])
async def list_users(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    role: UserRole | None = None,
    est_actif: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[Utilisateur]:
    statement = select(Utilisateur)
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Utilisateur.nom.ilike(pattern),
                Utilisateur.prenom.ilike(pattern),
                Utilisateur.email.ilike(pattern),
            )
        )
    if role:
        statement = statement.where(Utilisateur.role == role)
    if est_actif is not None:
        statement = statement.where(Utilisateur.est_actif.is_(est_actif))
    result = await db.scalars(
        statement.order_by(Utilisateur.nom, Utilisateur.prenom)
        .offset(offset)
        .limit(limit)
    )
    return list(result.all())


@router.post("/users", response_model=PortalUser, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UtilisateurCreate,
    db: AsyncSession = Depends(get_db),
) -> Utilisateur:
    password = await run_in_threadpool(password_hash.hash, payload.password)
    user = Utilisateur(
        nom=payload.nom,
        prenom=payload.prenom,
        email=payload.email.lower(),
        telephone=payload.telephone,
        role=payload.role,
        est_actif=payload.est_actif,
        password_hash=password,
    )
    db.add(user)
    await _commit(db, "Cette adresse électronique est déjà utilisée.")
    await db.refresh(user)
    return user


@router.patch("/users/{user_id}", response_model=PortalUser)
async def update_user(
    user_id: UUID,
    payload: UtilisateurUpdate,
    responsable: Utilisateur = Depends(get_current_responsable),
    db: AsyncSession = Depends(get_db),
) -> Utilisateur:
    user = await _get_or_404(db, Utilisateur, user_id, "Utilisateur")
    values = _patch_values(payload, ("nom", "prenom", "email", "role", "est_actif"))
    if user.id == responsable.id and (
        values.get("role", user.role) != "RESPONSABLE"
        or values.get("est_actif", user.est_actif) is False
    ):
        raise _conflict("Vous ne pouvez pas désactiver ou rétrograder votre propre compte.")
    await _validate_active_responsable_removal(db, user, values)
    if "email" in values:
        values["email"] = values["email"].lower()
    if "password" in values:
        values["password_hash"] = await run_in_threadpool(password_hash.hash, values.pop("password"))
    for field, value in values.items():
        setattr(user, field, value)
    await _commit(db, "Cette adresse électronique est déjà utilisée.")
    await db.refresh(user)
    return user


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    responsable: Utilisateur = Depends(get_current_responsable),
    db: AsyncSession = Depends(get_db),
) -> None:
    user = await _get_or_404(db, Utilisateur, user_id, "Utilisateur")
    if user.id == responsable.id:
        raise _conflict("Vous ne pouvez pas supprimer votre propre compte.")
    await _validate_active_responsable_removal(db, user, {"est_actif": False})
    await db.delete(user)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise _conflict("Cet utilisateur est lié à des données qui empêchent sa suppression.") from error


async def _validate_admission(
    db: AsyncSession,
    candidat_id: UUID,
    formation_id: UUID,
    specialite_id: UUID | None,
) -> None:
    candidate = await _get_or_404(db, Utilisateur, candidat_id, "Candidat")
    if candidate.role != "CANDIDAT":
        raise HTTPException(status_code=422, detail="Le compte sélectionné n’est pas un candidat.")
    await _get_or_404(db, Formation, formation_id, "Formation")
    if specialite_id is not None:
        specialite = await _get_or_404(db, Specialite, specialite_id, "Spécialité")
        if specialite.formation_id != formation_id:
            raise HTTPException(
                status_code=422,
                detail="La spécialité doit appartenir à la formation sélectionnée.",
            )


def _admission_statement() -> Any:
    return (
        select(
            DemandePreinscription.id,
            DemandePreinscription.candidat_id,
            Utilisateur.nom.label("candidat_nom"),
            Utilisateur.prenom.label("candidat_prenom"),
            Utilisateur.email.label("candidat_email"),
            DemandePreinscription.formation_id,
            Formation.titre.label("formation_titre"),
            DemandePreinscription.specialite_id,
            Specialite.nom.label("specialite_nom"),
            DemandePreinscription.annee_universitaire,
            DemandePreinscription.statut,
            DemandePreinscription.date_soumission,
            DemandePreinscription.commentaire_responsable,
        )
        .join(Utilisateur, Utilisateur.id == DemandePreinscription.candidat_id)
        .join(Formation, Formation.id == DemandePreinscription.formation_id)
        .outerjoin(Specialite, Specialite.id == DemandePreinscription.specialite_id)
    )


@router.get("/admissions", response_model=list[AdmissionGestion])
async def list_admissions(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    statut: AdmissionStatus | None = None,
    formation_id: UUID | None = None,
    annee_universitaire: str | None = Query(default=None, max_length=9),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[AdmissionGestion]:
    statement = _admission_statement()
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Utilisateur.nom.ilike(pattern),
                Utilisateur.prenom.ilike(pattern),
                Utilisateur.email.ilike(pattern),
                Formation.titre.ilike(pattern),
            )
        )
    if statut:
        statement = statement.where(DemandePreinscription.statut == statut)
    if formation_id:
        statement = statement.where(DemandePreinscription.formation_id == formation_id)
    if annee_universitaire:
        statement = statement.where(DemandePreinscription.annee_universitaire == annee_universitaire)
    statement = statement.order_by(
        DemandePreinscription.date_soumission.desc().nulls_last(),
        DemandePreinscription.created_at.desc(),
    ).offset(offset).limit(limit)
    return await _response_rows(db, statement, AdmissionGestion)


@router.post("/admissions", response_model=AdmissionGestion, status_code=status.HTTP_201_CREATED)
async def create_admission(
    payload: AdmissionCreate,
    db: AsyncSession = Depends(get_db),
) -> AdmissionGestion:
    await _validate_admission(db, payload.candidat_id, payload.formation_id, payload.specialite_id)
    admission = DemandePreinscription(**payload.model_dump())
    db.add(admission)
    await _commit(db, "La demande de préinscription contient une référence invalide.")
    statement = _admission_statement().where(DemandePreinscription.id == admission.id)
    return (await _response_rows(db, statement, AdmissionGestion))[0]


@router.patch("/admissions/{admission_id}", response_model=AdmissionGestion)
async def update_admission(
    admission_id: UUID,
    payload: AdmissionUpdate,
    db: AsyncSession = Depends(get_db),
) -> AdmissionGestion:
    admission = await _get_or_404(db, DemandePreinscription, admission_id, "Préinscription")
    values = _patch_values(payload, ("candidat_id", "formation_id", "annee_universitaire", "statut"))
    await _validate_admission(
        db,
        values.get("candidat_id", admission.candidat_id),
        values.get("formation_id", admission.formation_id),
        values.get("specialite_id", admission.specialite_id),
    )
    for field, value in values.items():
        setattr(admission, field, value)
    await _commit(db, "La demande de préinscription contient une référence invalide.")
    statement = _admission_statement().where(DemandePreinscription.id == admission.id)
    return (await _response_rows(db, statement, AdmissionGestion))[0]


@router.delete("/admissions/{admission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_admission(
    admission_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    admission = await _get_or_404(db, DemandePreinscription, admission_id, "Préinscription")
    await db.delete(admission)
    await _commit(db, "Cette préinscription ne peut pas être supprimée.")


async def _validate_tarif(
    db: AsyncSession,
    formation_id: UUID,
    specialite_id: UUID | None,
) -> None:
    await _get_or_404(db, Formation, formation_id, "Formation")
    if specialite_id is not None:
        specialite = await _get_or_404(db, Specialite, specialite_id, "Spécialité")
        if specialite.formation_id != formation_id:
            raise HTTPException(status_code=422, detail="La spécialité n’appartient pas à cette formation.")


def _tarif_statement() -> Any:
    return (
        select(
            Tarif.id,
            Tarif.formation_id,
            Formation.titre.label("formation_titre"),
            Tarif.specialite_id,
            Specialite.nom.label("specialite_nom"),
            Tarif.annee_universitaire,
            Tarif.categorie_etudiant,
            Tarif.frais_inscription,
            Tarif.montant_scolarite,
            Tarif.devise,
            Tarif.modalites_paiement,
        )
        .join(Formation, Formation.id == Tarif.formation_id)
        .outerjoin(Specialite, Specialite.id == Tarif.specialite_id)
    )


@router.get("/tarifs", response_model=list[GestionTarif])
async def list_tarifs(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    formation_id: UUID | None = None,
    specialite_id: UUID | None = None,
    annee_universitaire: str | None = Query(default=None, max_length=9),
    categorie_etudiant: str | None = Query(default=None, max_length=50),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[GestionTarif]:
    statement = _tarif_statement()
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Formation.titre.ilike(pattern),
                Tarif.categorie_etudiant.ilike(pattern),
                Tarif.annee_universitaire.ilike(pattern),
            )
        )
    if formation_id:
        statement = statement.where(Tarif.formation_id == formation_id)
    if specialite_id:
        statement = statement.where(Tarif.specialite_id == specialite_id)
    if annee_universitaire:
        statement = statement.where(Tarif.annee_universitaire == annee_universitaire)
    if categorie_etudiant:
        statement = statement.where(Tarif.categorie_etudiant == categorie_etudiant)
    statement = statement.order_by(Formation.titre, Tarif.annee_universitaire.desc()).offset(offset).limit(limit)
    return await _response_rows(db, statement, GestionTarif)


@router.post("/tarifs", response_model=GestionTarif, status_code=status.HTTP_201_CREATED)
async def create_tarif(
    payload: TarifCreate,
    db: AsyncSession = Depends(get_db),
) -> GestionTarif:
    await _validate_tarif(db, payload.formation_id, payload.specialite_id)
    tarif = Tarif(**payload.model_dump())
    db.add(tarif)
    await _commit(db, "Le tarif contient une référence invalide ou un montant incohérent.")
    statement = _tarif_statement().where(Tarif.id == tarif.id)
    return (await _response_rows(db, statement, GestionTarif))[0]


@router.patch("/tarifs/{tarif_id}", response_model=GestionTarif)
async def update_tarif(
    tarif_id: UUID,
    payload: TarifUpdate,
    db: AsyncSession = Depends(get_db),
) -> GestionTarif:
    tarif = await _get_or_404(db, Tarif, tarif_id, "Tarif")
    values = _patch_values(
        payload,
        ("formation_id", "annee_universitaire", "categorie_etudiant", "frais_inscription", "montant_scolarite", "devise"),
    )
    await _validate_tarif(
        db,
        values.get("formation_id", tarif.formation_id),
        values.get("specialite_id", tarif.specialite_id),
    )
    for field, value in values.items():
        setattr(tarif, field, value)
    await _commit(db, "Le tarif contient une référence invalide ou un montant incohérent.")
    statement = _tarif_statement().where(Tarif.id == tarif.id)
    return (await _response_rows(db, statement, GestionTarif))[0]


@router.delete("/tarifs/{tarif_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tarif(tarif_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    tarif = await _get_or_404(db, Tarif, tarif_id, "Tarif")
    await db.delete(tarif)
    await _commit(db, "Ce tarif ne peut pas être supprimé.")


@router.get("/departements", response_model=list[DepartementGestion])
async def list_departments(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    est_actif: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[Departement]:
    statement = select(Departement)
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(or_(Departement.code.ilike(pattern), Departement.nom.ilike(pattern)))
    if est_actif is not None:
        statement = statement.where(Departement.est_actif.is_(est_actif))
    result = await db.scalars(statement.order_by(Departement.nom).offset(offset).limit(limit))
    return list(result.all())


@router.post(
    "/departements",
    response_model=DepartementGestion,
    status_code=status.HTTP_201_CREATED,
)
async def create_department(payload: DepartementCreate, db: AsyncSession = Depends(get_db)) -> Departement:
    department = Departement(**payload.model_dump())
    db.add(department)
    await _commit(db, "Un département avec ce code existe déjà.")
    await db.refresh(department)
    return department


@router.patch("/departements/{department_id}", response_model=DepartementGestion)
async def update_department(
    department_id: UUID,
    payload: DepartementUpdate,
    db: AsyncSession = Depends(get_db),
) -> Departement:
    department = await _get_or_404(db, Departement, department_id, "Département")
    values = _patch_values(payload, ("code", "nom", "est_actif"))
    for field, value in values.items():
        setattr(department, field, value)
    await _commit(db, "Un département avec ce code existe déjà.")
    await db.refresh(department)
    return department


@router.delete("/departements/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(department_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    department = await _get_or_404(db, Departement, department_id, "Département")
    await db.delete(department)
    await _commit(db, "Ce département ne peut pas être supprimé.")


def _programme_statement() -> Any:
    return (
        select(
            InscriptionEtudiant.id,
            InscriptionEtudiant.utilisateur_id,
            InscriptionEtudiant.programme_id,
            InscriptionEtudiant.matricule,
            InscriptionEtudiant.date_inscription,
            InscriptionEtudiant.est_active,
            Utilisateur.nom.label("etudiant_nom"),
            Utilisateur.prenom.label("etudiant_prenom"),
            Utilisateur.email.label("etudiant_email"),
            Formation.titre.label("programme_titre"),
            ProgrammeEtude.annee_universitaire,
            ProgrammeEtude.niveau_annee,
            ProgrammeEtude.semestre,
        )
        .join(Utilisateur, Utilisateur.id == InscriptionEtudiant.utilisateur_id)
        .join(ProgrammeEtude, ProgrammeEtude.id == InscriptionEtudiant.programme_id)
        .join(Specialite, Specialite.id == ProgrammeEtude.specialite_id)
        .join(Formation, Formation.id == Specialite.formation_id)
    )


@router.get("/etudiants", response_model=list[InscriptionEtudiantGestion])
async def list_students(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    programme_id: UUID | None = None,
    est_actif: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[InscriptionEtudiantGestion]:
    statement = _programme_statement()
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Utilisateur.nom.ilike(pattern),
                Utilisateur.prenom.ilike(pattern),
                Utilisateur.email.ilike(pattern),
                InscriptionEtudiant.matricule.ilike(pattern),
                Formation.titre.ilike(pattern),
            )
        )
    if programme_id:
        statement = statement.where(InscriptionEtudiant.programme_id == programme_id)
    if est_actif is not None:
        statement = statement.where(InscriptionEtudiant.est_active.is_(est_actif))
    statement = statement.order_by(Utilisateur.nom, Utilisateur.prenom).offset(offset).limit(limit)
    return await _response_rows(db, statement, InscriptionEtudiantGestion)


@router.post("/etudiants", response_model=InscriptionEtudiantGestion, status_code=status.HTTP_201_CREATED)
async def create_student(
    payload: InscriptionEtudiantCreate,
    db: AsyncSession = Depends(get_db),
) -> InscriptionEtudiantGestion:
    user = await _get_or_404(db, Utilisateur, payload.utilisateur_id, "Utilisateur")
    if user.role != "CANDIDAT":
        raise HTTPException(status_code=422, detail="Seul un compte Candidat peut être inscrit comme étudiant.")
    await _get_or_404(db, ProgrammeEtude, payload.programme_id, "Programme pédagogique")
    student = InscriptionEtudiant(**payload.model_dump())
    db.add(student)
    await _commit(db, "Ce candidat est déjà inscrit ou le matricule est déjà utilisé.")
    statement = _programme_statement().where(InscriptionEtudiant.id == student.id)
    return (await _response_rows(db, statement, InscriptionEtudiantGestion))[0]


@router.patch("/etudiants/{student_id}", response_model=InscriptionEtudiantGestion)
async def update_student(
    student_id: UUID,
    payload: InscriptionEtudiantUpdate,
    db: AsyncSession = Depends(get_db),
) -> InscriptionEtudiantGestion:
    student = await _get_or_404(db, InscriptionEtudiant, student_id, "Inscription étudiante")
    values = _patch_values(payload, ("programme_id", "matricule", "date_inscription", "est_active"))
    if "programme_id" in values:
        await _get_or_404(db, ProgrammeEtude, values["programme_id"], "Programme pédagogique")
    for field, value in values.items():
        setattr(student, field, value)
    await _commit(db, "Le matricule est déjà utilisé ou ce changement est incompatible avec les notes existantes.")
    statement = _programme_statement().where(InscriptionEtudiant.id == student.id)
    return (await _response_rows(db, statement, InscriptionEtudiantGestion))[0]


@router.delete("/etudiants/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(student_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    student = await _get_or_404(db, InscriptionEtudiant, student_id, "Inscription étudiante")
    await db.delete(student)
    await _commit(db, "L’inscription étudiante ne peut pas être supprimée.")


async def _validate_programme_subject(
    db: AsyncSession,
    programme_id: UUID,
    matiere_id: UUID,
) -> None:
    if await db.get(ProgrammeMatiere, (programme_id, matiere_id)) is None:
        raise HTTPException(status_code=422, detail="Cette matière n’est pas liée au programme sélectionné.")


async def _validate_teacher(db: AsyncSession, enseignant_id: UUID | None) -> None:
    if enseignant_id is None:
        return
    teacher = await _get_or_404(db, Utilisateur, enseignant_id, "Enseignant")
    if teacher.role != "ENSEIGNANT":
        raise HTTPException(status_code=422, detail="Le compte sélectionné n’est pas un enseignant.")


async def _check_schedule_conflict(
    db: AsyncSession,
    jour: Weekday,
    start: time,
    end: time,
    room: str,
    teacher_id: UUID | None,
    ignore_id: UUID | None = None,
) -> None:
    statement = select(CreneauEmploi).where(
        CreneauEmploi.jour_semaine == jour,
        CreneauEmploi.heure_debut < end,
        CreneauEmploi.heure_fin > start,
        or_(
            CreneauEmploi.salle.ilike(room),
            CreneauEmploi.enseignant_id == teacher_id if teacher_id is not None else False,
        ),
    )
    if ignore_id is not None:
        statement = statement.where(CreneauEmploi.id != ignore_id)
    if await db.scalar(statement) is not None:
        raise _conflict("La salle ou l’enseignant est déjà occupé sur cette plage horaire.")


def _schedule_statement() -> Any:
    return (
        select(
            CreneauEmploi.id,
            CreneauEmploi.programme_id,
            CreneauEmploi.matiere_id,
            CreneauEmploi.enseignant_id,
            CreneauEmploi.jour_semaine,
            CreneauEmploi.heure_debut,
            CreneauEmploi.heure_fin,
            CreneauEmploi.salle,
            Formation.titre.label("formation_titre"),
            Specialite.nom.label("specialite_nom"),
            Formation.titre.label("programme_titre"),
            ProgrammeEtude.annee_universitaire,
            ProgrammeEtude.niveau_annee,
            ProgrammeEtude.semestre,
            Matiere.code.label("matiere_code"),
            Matiere.nom.label("matiere_nom"),
            func.concat(Utilisateur.prenom, " ", Utilisateur.nom).label("enseignant_nom"),
        )
        .join(ProgrammeEtude, ProgrammeEtude.id == CreneauEmploi.programme_id)
        .join(Specialite, Specialite.id == ProgrammeEtude.specialite_id)
        .join(Formation, Formation.id == Specialite.formation_id)
        .join(Matiere, Matiere.id == CreneauEmploi.matiere_id)
        .outerjoin(Utilisateur, Utilisateur.id == CreneauEmploi.enseignant_id)
    )


@router.get("/emplois-du-temps", response_model=list[CreneauEmploiGestion])
async def list_schedule(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    jour_semaine: Weekday | None = None,
    programme_id: UUID | None = None,
    enseignant_id: UUID | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[CreneauEmploiGestion]:
    statement = _schedule_statement()
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Formation.titre.ilike(pattern),
                Specialite.nom.ilike(pattern),
                Matiere.nom.ilike(pattern),
                CreneauEmploi.salle.ilike(pattern),
            )
        )
    if jour_semaine:
        statement = statement.where(CreneauEmploi.jour_semaine == jour_semaine)
    if programme_id:
        statement = statement.where(CreneauEmploi.programme_id == programme_id)
    if enseignant_id:
        statement = statement.where(CreneauEmploi.enseignant_id == enseignant_id)
    statement = statement.order_by(CreneauEmploi.jour_semaine, CreneauEmploi.heure_debut).offset(offset).limit(limit)
    return await _response_rows(db, statement, CreneauEmploiGestion)


@router.post("/emplois-du-temps", response_model=CreneauEmploiGestion, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    payload: CreneauEmploiCreate,
    db: AsyncSession = Depends(get_db),
) -> CreneauEmploiGestion:
    if payload.heure_fin <= payload.heure_debut:
        raise HTTPException(status_code=422, detail="L’heure de fin doit être après l’heure de début.")
    await _validate_programme_subject(db, payload.programme_id, payload.matiere_id)
    await _validate_teacher(db, payload.enseignant_id)
    await _check_schedule_conflict(
        db, payload.jour_semaine, payload.heure_debut, payload.heure_fin, payload.salle, payload.enseignant_id
    )
    slot = CreneauEmploi(**payload.model_dump())
    db.add(slot)
    await _commit(db, "Un créneau identique existe déjà ou une référence est invalide.")
    statement = _schedule_statement().where(CreneauEmploi.id == slot.id)
    return (await _response_rows(db, statement, CreneauEmploiGestion))[0]


@router.patch("/emplois-du-temps/{slot_id}", response_model=CreneauEmploiGestion)
async def update_schedule(
    slot_id: UUID,
    payload: CreneauEmploiUpdate,
    db: AsyncSession = Depends(get_db),
) -> CreneauEmploiGestion:
    slot = await _get_or_404(db, CreneauEmploi, slot_id, "Créneau")
    values = _patch_values(payload, ("programme_id", "matiere_id", "jour_semaine", "heure_debut", "heure_fin", "salle"))
    programme_id = values.get("programme_id", slot.programme_id)
    matiere_id = values.get("matiere_id", slot.matiere_id)
    teacher_id = values.get("enseignant_id", slot.enseignant_id)
    start = values.get("heure_debut", slot.heure_debut)
    end = values.get("heure_fin", slot.heure_fin)
    if end <= start:
        raise HTTPException(status_code=422, detail="L’heure de fin doit être après l’heure de début.")
    await _validate_programme_subject(db, programme_id, matiere_id)
    await _validate_teacher(db, teacher_id)
    await _check_schedule_conflict(
        db,
        values.get("jour_semaine", slot.jour_semaine),
        start,
        end,
        values.get("salle", slot.salle),
        teacher_id,
        ignore_id=slot.id,
    )
    for field, value in values.items():
        setattr(slot, field, value)
    await _commit(db, "Un créneau identique existe déjà ou une référence est invalide.")
    statement = _schedule_statement().where(CreneauEmploi.id == slot.id)
    return (await _response_rows(db, statement, CreneauEmploiGestion))[0]


@router.delete("/emplois-du-temps/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(slot_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    slot = await _get_or_404(db, CreneauEmploi, slot_id, "Créneau")
    await db.delete(slot)
    await _commit(db, "Ce créneau ne peut pas être supprimé.")


def _grade_statement() -> Any:
    return (
        select(
            NoteEtudiant.id,
            NoteEtudiant.inscription_id,
            NoteEtudiant.programme_id,
            NoteEtudiant.matiere_id,
            NoteEtudiant.evaluation,
            NoteEtudiant.note,
            NoteEtudiant.date_evaluation,
            NoteEtudiant.commentaire,
            InscriptionEtudiant.matricule,
            Utilisateur.nom.label("etudiant_nom"),
            Utilisateur.prenom.label("etudiant_prenom"),
            Matiere.code.label("matiere_code"),
            Matiere.nom.label("matiere_nom"),
            Formation.titre.label("programme_titre"),
            ProgrammeEtude.annee_universitaire,
            ProgrammeEtude.niveau_annee,
            ProgrammeEtude.semestre,
        )
        .join(InscriptionEtudiant, InscriptionEtudiant.id == NoteEtudiant.inscription_id)
        .join(Utilisateur, Utilisateur.id == InscriptionEtudiant.utilisateur_id)
        .join(Matiere, Matiere.id == NoteEtudiant.matiere_id)
        .join(ProgrammeEtude, ProgrammeEtude.id == NoteEtudiant.programme_id)
        .join(Specialite, Specialite.id == ProgrammeEtude.specialite_id)
        .join(Formation, Formation.id == Specialite.formation_id)
    )


@router.get("/notes", response_model=list[NoteEtudiantGestion])
async def list_grades(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    inscription_id: UUID | None = None,
    matiere_id: UUID | None = None,
    programme_id: UUID | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[NoteEtudiantGestion]:
    statement = _grade_statement()
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Utilisateur.nom.ilike(pattern),
                Utilisateur.prenom.ilike(pattern),
                InscriptionEtudiant.matricule.ilike(pattern),
                Matiere.nom.ilike(pattern),
                NoteEtudiant.evaluation.ilike(pattern),
            )
        )
    if inscription_id:
        statement = statement.where(NoteEtudiant.inscription_id == inscription_id)
    if matiere_id:
        statement = statement.where(NoteEtudiant.matiere_id == matiere_id)
    if programme_id:
        statement = statement.where(NoteEtudiant.programme_id == programme_id)
    statement = statement.order_by(NoteEtudiant.date_evaluation.desc()).offset(offset).limit(limit)
    return await _response_rows(db, statement, NoteEtudiantGestion)


@router.post("/notes", response_model=NoteEtudiantGestion, status_code=status.HTTP_201_CREATED)
async def create_grade(
    payload: NoteEtudiantCreate,
    db: AsyncSession = Depends(get_db),
) -> NoteEtudiantGestion:
    student = await _get_or_404(db, InscriptionEtudiant, payload.inscription_id, "Inscription étudiante")
    await _validate_programme_subject(db, student.programme_id, payload.matiere_id)
    grade = NoteEtudiant(
        inscription_id=student.id,
        programme_id=student.programme_id,
        matiere_id=payload.matiere_id,
        evaluation=payload.evaluation,
        note=payload.note,
        date_evaluation=payload.date_evaluation,
        commentaire=payload.commentaire,
    )
    db.add(grade)
    await _commit(db, "Une note existe déjà pour cette évaluation ou les données sont incohérentes.")
    statement = _grade_statement().where(NoteEtudiant.id == grade.id)
    return (await _response_rows(db, statement, NoteEtudiantGestion))[0]


@router.patch("/notes/{grade_id}", response_model=NoteEtudiantGestion)
async def update_grade(
    grade_id: UUID,
    payload: NoteEtudiantUpdate,
    db: AsyncSession = Depends(get_db),
) -> NoteEtudiantGestion:
    grade = await _get_or_404(db, NoteEtudiant, grade_id, "Note")
    values = _patch_values(payload, ("evaluation", "note", "date_evaluation"))
    for field, value in values.items():
        setattr(grade, field, value)
    await _commit(db, "Une note existe déjà pour cette évaluation ou la note doit être comprise entre 0 et 20.")
    statement = _grade_statement().where(NoteEtudiant.id == grade.id)
    return (await _response_rows(db, statement, NoteEtudiantGestion))[0]


@router.delete("/notes/{grade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_grade(grade_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    grade = await _get_or_404(db, NoteEtudiant, grade_id, "Note")
    await db.delete(grade)
    await _commit(db, "Cette note ne peut pas être supprimée.")
