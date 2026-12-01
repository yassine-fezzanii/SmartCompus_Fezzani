from typing import Any, TypeVar
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import get_current_responsable
from app.api.schemas import (
    CatalogueConditionAdmission,
    CatalogueFormation,
    CatalogueMatiere,
    CatalogueProgrammeEtude,
    CatalogueProgrammeMatiere,
    CatalogueSpecialite,
    ConditionAdmissionCreate,
    ConditionAdmissionUpdate,
    FormationCreate,
    FormationUpdate,
    MatiereCreate,
    MatiereUpdate,
    ProgrammeEtudeCreate,
    ProgrammeEtudeUpdate,
    ProgrammeMatiereCreate,
    ProgrammeMatiereUpdate,
    SpecialiteCreate,
    SpecialiteUpdate,
)
from app.db.base import Base
from app.db.models.academic import (
    ConditionAdmission,
    Formation,
    Matiere,
    ProgrammeEtude,
    ProgrammeMatiere,
    Specialite,
)
from app.db.session import get_db

router = APIRouter(
    prefix="/responsable/catalog",
    tags=["responsable-catalogue"],
    dependencies=[Depends(get_current_responsable)],
)
ModelType = TypeVar("ModelType", bound=Base)


def _formation_options() -> tuple[Any, ...]:
    return (
        selectinload(Formation.specialites)
        .selectinload(Specialite.programmes_etudes)
        .selectinload(ProgrammeEtude.programme_matieres)
        .selectinload(ProgrammeMatiere.matiere),
        selectinload(Formation.tarifs),
        selectinload(Formation.conditions_admission),
    )


def _specialite_options() -> tuple[Any, ...]:
    return (
        selectinload(Specialite.programmes_etudes)
        .selectinload(ProgrammeEtude.programme_matieres)
        .selectinload(ProgrammeMatiere.matiere),
    )


def _programme_options() -> tuple[Any, ...]:
    return (
        selectinload(ProgrammeEtude.programme_matieres)
        .selectinload(ProgrammeMatiere.matiere),
    )


async def _commit(db: AsyncSession, conflict_detail: str) -> None:
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict_detail,
        ) from error


async def _get_or_404(
    db: AsyncSession,
    model: type[ModelType],
    item_id: UUID,
    label: str,
) -> ModelType:
    item = await db.get(model, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label} introuvable.",
        )
    return item


def _patch_values(payload: BaseModel, required_fields: tuple[str, ...]) -> dict[str, Any]:
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Au moins un champ doit être fourni.",
        )
    if any(field in values and values[field] is None for field in required_fields):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Un champ obligatoire ne peut pas être nul.",
        )
    return values


async def _formation_with_details(db: AsyncSession, formation_id: UUID) -> Formation:
    formation = await db.scalar(
        select(Formation)
        .where(Formation.id == formation_id)
        .options(*_formation_options())
    )
    if formation is None:
        raise HTTPException(status_code=404, detail="Formation introuvable.")
    return formation


async def _specialite_with_details(db: AsyncSession, specialite_id: UUID) -> Specialite:
    specialite = await db.scalar(
        select(Specialite)
        .where(Specialite.id == specialite_id)
        .options(*_specialite_options())
    )
    if specialite is None:
        raise HTTPException(status_code=404, detail="Spécialité introuvable.")
    return specialite


async def _programme_with_details(db: AsyncSession, programme_id: UUID) -> ProgrammeEtude:
    programme = await db.scalar(
        select(ProgrammeEtude)
        .where(ProgrammeEtude.id == programme_id)
        .options(*_programme_options())
    )
    if programme is None:
        raise HTTPException(status_code=404, detail="Programme pédagogique introuvable.")
    return programme


async def _validate_condition_target(
    db: AsyncSession,
    formation_id: UUID,
    specialite_id: UUID | None,
) -> None:
    await _get_or_404(db, Formation, formation_id, "Formation")
    if specialite_id is None:
        return
    specialite = await _get_or_404(db, Specialite, specialite_id, "Spécialité")
    if specialite.formation_id != formation_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La spécialité doit appartenir à la formation sélectionnée.",
        )


@router.get("/formations", response_model=list[CatalogueFormation])
async def list_formations(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    niveau: str | None = Query(default=None, max_length=50),
    est_active: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[Formation]:
    statement = select(Formation).options(*_formation_options())
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Formation.code.ilike(pattern),
                Formation.titre.ilike(pattern),
                Formation.niveau.ilike(pattern),
                Formation.description.ilike(pattern),
            )
        )
    if niveau:
        statement = statement.where(Formation.niveau == niveau)
    if est_active is not None:
        statement = statement.where(Formation.est_active.is_(est_active))
    result = await db.scalars(
        statement.order_by(Formation.titre, Formation.code).offset(offset).limit(limit)
    )
    return list(result.all())


@router.post(
    "/formations",
    response_model=CatalogueFormation,
    status_code=status.HTTP_201_CREATED,
)
async def create_formation(
    payload: FormationCreate,
    db: AsyncSession = Depends(get_db),
) -> Formation:
    formation = Formation(**payload.model_dump())
    db.add(formation)
    await _commit(db, "Une formation avec ce code existe déjà ou les données sont incohérentes.")
    return await _formation_with_details(db, formation.id)


@router.patch("/formations/{formation_id}", response_model=CatalogueFormation)
async def update_formation(
    formation_id: UUID,
    payload: FormationUpdate,
    db: AsyncSession = Depends(get_db),
) -> Formation:
    formation = await _get_or_404(db, Formation, formation_id, "Formation")
    values = _patch_values(
        payload,
        ("code", "titre", "niveau", "duree_annees", "langue_enseignement", "mode", "est_active"),
    )
    for field, value in values.items():
        setattr(formation, field, value)
    await _commit(db, "Le code de formation existe déjà ou les données sont incohérentes.")
    return await _formation_with_details(db, formation_id)


@router.delete("/formations/{formation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_formation(
    formation_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    formation = await _get_or_404(db, Formation, formation_id, "Formation")
    await db.delete(formation)
    await _commit(
        db,
        "Cette formation ne peut pas être supprimée car elle est utilisée par des préinscriptions.",
    )


@router.get("/specialites", response_model=list[CatalogueSpecialite])
async def list_specialites(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    formation_id: UUID | None = None,
    est_active: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[Specialite]:
    statement = select(Specialite).options(*_specialite_options())
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Specialite.code.ilike(pattern),
                Specialite.nom.ilike(pattern),
                Specialite.description.ilike(pattern),
            )
        )
    if formation_id is not None:
        statement = statement.where(Specialite.formation_id == formation_id)
    if est_active is not None:
        statement = statement.where(Specialite.est_active.is_(est_active))
    result = await db.scalars(
        statement.order_by(Specialite.nom, Specialite.code).offset(offset).limit(limit)
    )
    return list(result.all())


@router.post(
    "/specialites",
    response_model=CatalogueSpecialite,
    status_code=status.HTTP_201_CREATED,
)
async def create_specialite(
    payload: SpecialiteCreate,
    db: AsyncSession = Depends(get_db),
) -> Specialite:
    await _get_or_404(db, Formation, payload.formation_id, "Formation")
    specialite = Specialite(**payload.model_dump())
    db.add(specialite)
    await _commit(db, "Une spécialité avec ce code existe déjà ou la formation est invalide.")
    return await _specialite_with_details(db, specialite.id)


@router.patch("/specialites/{specialite_id}", response_model=CatalogueSpecialite)
async def update_specialite(
    specialite_id: UUID,
    payload: SpecialiteUpdate,
    db: AsyncSession = Depends(get_db),
) -> Specialite:
    specialite = await _get_or_404(db, Specialite, specialite_id, "Spécialité")
    values = _patch_values(payload, ("formation_id", "code", "nom", "est_active"))
    if "formation_id" in values:
        await _get_or_404(db, Formation, values["formation_id"], "Formation")
    for field, value in values.items():
        setattr(specialite, field, value)
    await _commit(db, "Le code est déjà utilisé ou les données sont incohérentes.")
    return await _specialite_with_details(db, specialite_id)


@router.delete("/specialites/{specialite_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_specialite(
    specialite_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    specialite = await _get_or_404(db, Specialite, specialite_id, "Spécialité")
    await db.delete(specialite)
    await _commit(
        db,
        "Cette spécialité ne peut pas être supprimée car elle est utilisée par des préinscriptions.",
    )


@router.get("/programmes", response_model=list[CatalogueProgrammeEtude])
async def list_programmes(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    formation_id: UUID | None = None,
    specialite_id: UUID | None = None,
    annee_universitaire: str | None = Query(default=None, max_length=9),
    niveau_annee: int | None = Query(default=None, ge=1, le=32767),
    semestre: str | None = Query(default=None, max_length=20),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[ProgrammeEtude]:
    statement = select(ProgrammeEtude).join(Specialite).options(*_programme_options())
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                ProgrammeEtude.annee_universitaire.ilike(pattern),
                ProgrammeEtude.semestre.ilike(pattern),
                ProgrammeEtude.description.ilike(pattern),
                Specialite.code.ilike(pattern),
                Specialite.nom.ilike(pattern),
            )
        )
    if formation_id is not None:
        statement = statement.where(Specialite.formation_id == formation_id)
    if specialite_id is not None:
        statement = statement.where(ProgrammeEtude.specialite_id == specialite_id)
    if annee_universitaire:
        statement = statement.where(ProgrammeEtude.annee_universitaire == annee_universitaire)
    if niveau_annee is not None:
        statement = statement.where(ProgrammeEtude.niveau_annee == niveau_annee)
    if semestre:
        statement = statement.where(ProgrammeEtude.semestre == semestre)
    result = await db.scalars(
        statement.order_by(
            ProgrammeEtude.annee_universitaire,
            ProgrammeEtude.niveau_annee,
            ProgrammeEtude.semestre,
        )
        .offset(offset)
        .limit(limit)
    )
    return list(result.unique().all())


@router.post(
    "/programmes",
    response_model=CatalogueProgrammeEtude,
    status_code=status.HTTP_201_CREATED,
)
async def create_programme(
    payload: ProgrammeEtudeCreate,
    db: AsyncSession = Depends(get_db),
) -> ProgrammeEtude:
    await _get_or_404(db, Specialite, payload.specialite_id, "Spécialité")
    programme = ProgrammeEtude(**payload.model_dump())
    db.add(programme)
    await _commit(
        db,
        "Un programme existe déjà pour cette spécialité, année, niveau et semestre.",
    )
    return await _programme_with_details(db, programme.id)


@router.patch("/programmes/{programme_id}", response_model=CatalogueProgrammeEtude)
async def update_programme(
    programme_id: UUID,
    payload: ProgrammeEtudeUpdate,
    db: AsyncSession = Depends(get_db),
) -> ProgrammeEtude:
    programme = await _get_or_404(db, ProgrammeEtude, programme_id, "Programme pédagogique")
    values = _patch_values(
        payload,
        ("specialite_id", "annee_universitaire", "niveau_annee", "semestre"),
    )
    if "specialite_id" in values:
        await _get_or_404(db, Specialite, values["specialite_id"], "Spécialité")
    for field, value in values.items():
        setattr(programme, field, value)
    await _commit(db, "Un programme existe déjà pour cette spécialité et cette période.")
    return await _programme_with_details(db, programme_id)


@router.delete("/programmes/{programme_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_programme(
    programme_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    programme = await _get_or_404(db, ProgrammeEtude, programme_id, "Programme pédagogique")
    await db.delete(programme)
    await _commit(db, "Le programme pédagogique ne peut pas être supprimé.")


@router.post(
    "/programmes/{programme_id}/matieres/{matiere_id}",
    response_model=CatalogueProgrammeMatiere,
    status_code=status.HTTP_201_CREATED,
)
async def add_matiere_to_programme(
    programme_id: UUID,
    matiere_id: UUID,
    payload: ProgrammeMatiereCreate,
    db: AsyncSession = Depends(get_db),
) -> ProgrammeMatiere:
    await _get_or_404(db, ProgrammeEtude, programme_id, "Programme pédagogique")
    await _get_or_404(db, Matiere, matiere_id, "Matière")
    existing = await db.get(ProgrammeMatiere, (programme_id, matiere_id))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Cette matière est déjà liée au programme.")
    link = ProgrammeMatiere(
        programme_id=programme_id,
        matiere_id=matiere_id,
        **payload.model_dump(),
    )
    db.add(link)
    await _commit(db, "La matière est déjà liée à ce programme.")
    return await _programme_matiere_with_subject(db, programme_id, matiere_id)


async def _programme_matiere_with_subject(
    db: AsyncSession,
    programme_id: UUID,
    matiere_id: UUID,
) -> ProgrammeMatiere:
    link = await db.scalar(
        select(ProgrammeMatiere)
        .where(
            ProgrammeMatiere.programme_id == programme_id,
            ProgrammeMatiere.matiere_id == matiere_id,
        )
        .options(selectinload(ProgrammeMatiere.matiere))
    )
    if link is None:
        raise HTTPException(status_code=404, detail="Association matière-programme introuvable.")
    return link


@router.patch(
    "/programmes/{programme_id}/matieres/{matiere_id}",
    response_model=CatalogueProgrammeMatiere,
)
async def update_matiere_in_programme(
    programme_id: UUID,
    matiere_id: UUID,
    payload: ProgrammeMatiereUpdate,
    db: AsyncSession = Depends(get_db),
) -> ProgrammeMatiere:
    link = await db.get(ProgrammeMatiere, (programme_id, matiere_id))
    if link is None:
        raise HTTPException(status_code=404, detail="Association matière-programme introuvable.")
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=422, detail="Au moins un champ doit être fourni.")
    if any(
        values.get(field) is None
        for field in ("coefficient", "est_obligatoire")
        if field in values
    ):
        raise HTTPException(status_code=422, detail="Les champs de l'association ne peuvent pas être nuls.")
    for field, value in values.items():
        setattr(link, field, value)
    await _commit(db, "Les données de l'association sont incohérentes.")
    return await _programme_matiere_with_subject(db, programme_id, matiere_id)


@router.delete(
    "/programmes/{programme_id}/matieres/{matiere_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_matiere_from_programme(
    programme_id: UUID,
    matiere_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    link = await db.get(ProgrammeMatiere, (programme_id, matiere_id))
    if link is None:
        raise HTTPException(status_code=404, detail="Association matière-programme introuvable.")
    await db.delete(link)
    await _commit(db, "L'association matière-programme ne peut pas être supprimée.")


@router.get("/matieres", response_model=list[CatalogueMatiere])
async def list_matieres(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    credits_ects_min: int | None = Query(default=None, ge=0),
    credits_ects_max: int | None = Query(default=None, ge=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[Matiere]:
    statement = select(Matiere)
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Matiere.code.ilike(pattern),
                Matiere.nom.ilike(pattern),
                Matiere.description.ilike(pattern),
            )
        )
    if credits_ects_min is not None:
        statement = statement.where(Matiere.credits_ects >= credits_ects_min)
    if credits_ects_max is not None:
        statement = statement.where(Matiere.credits_ects <= credits_ects_max)
    result = await db.scalars(
        statement.order_by(Matiere.nom, Matiere.code).offset(offset).limit(limit)
    )
    return list(result.all())


@router.post(
    "/matieres",
    response_model=CatalogueMatiere,
    status_code=status.HTTP_201_CREATED,
)
async def create_matiere(
    payload: MatiereCreate,
    db: AsyncSession = Depends(get_db),
) -> Matiere:
    matiere = Matiere(**payload.model_dump())
    db.add(matiere)
    await _commit(db, "Une matière avec ce code existe déjà ou les données sont incohérentes.")
    await db.refresh(matiere)
    return matiere


@router.patch("/matieres/{matiere_id}", response_model=CatalogueMatiere)
async def update_matiere(
    matiere_id: UUID,
    payload: MatiereUpdate,
    db: AsyncSession = Depends(get_db),
) -> Matiere:
    matiere = await _get_or_404(db, Matiere, matiere_id, "Matière")
    values = _patch_values(payload, ("code", "nom"))
    for field, value in values.items():
        setattr(matiere, field, value)
    await _commit(db, "Le code de matière existe déjà ou les données sont incohérentes.")
    await db.refresh(matiere)
    return matiere


@router.delete("/matieres/{matiere_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_matiere(
    matiere_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    matiere = await _get_or_404(db, Matiere, matiere_id, "Matière")
    await db.delete(matiere)
    await _commit(
        db,
        "Cette matière ne peut pas être supprimée car elle est utilisée par un programme pédagogique.",
    )


@router.get(
    "/conditions-admission",
    response_model=list[CatalogueConditionAdmission],
)
async def list_conditions_admission(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    formation_id: UUID | None = None,
    specialite_id: UUID | None = None,
    type_selection: str | None = Query(default=None, max_length=50),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[ConditionAdmission]:
    statement = select(ConditionAdmission)
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                ConditionAdmission.titre.ilike(pattern),
                ConditionAdmission.diplome_requis.ilike(pattern),
                ConditionAdmission.type_selection.ilike(pattern),
                ConditionAdmission.description.ilike(pattern),
            )
        )
    if formation_id is not None:
        statement = statement.where(ConditionAdmission.formation_id == formation_id)
    if specialite_id is not None:
        statement = statement.where(ConditionAdmission.specialite_id == specialite_id)
    if type_selection:
        statement = statement.where(ConditionAdmission.type_selection == type_selection)
    result = await db.scalars(
        statement.order_by(ConditionAdmission.formation_id, ConditionAdmission.titre)
        .offset(offset)
        .limit(limit)
    )
    return list(result.all())


@router.post(
    "/conditions-admission",
    response_model=CatalogueConditionAdmission,
    status_code=status.HTTP_201_CREATED,
)
async def create_condition_admission(
    payload: ConditionAdmissionCreate,
    db: AsyncSession = Depends(get_db),
) -> ConditionAdmission:
    await _validate_condition_target(db, payload.formation_id, payload.specialite_id)
    condition = ConditionAdmission(**payload.model_dump())
    db.add(condition)
    await _commit(db, "Les références de cette condition d'admission sont incohérentes.")
    await db.refresh(condition)
    return condition


@router.patch(
    "/conditions-admission/{condition_id}",
    response_model=CatalogueConditionAdmission,
)
async def update_condition_admission(
    condition_id: UUID,
    payload: ConditionAdmissionUpdate,
    db: AsyncSession = Depends(get_db),
) -> ConditionAdmission:
    condition = await _get_or_404(
        db,
        ConditionAdmission,
        condition_id,
        "Condition d'admission",
    )
    values = _patch_values(payload, ("formation_id", "titre", "diplome_requis", "type_selection"))
    formation_id = values.get("formation_id", condition.formation_id)
    specialite_id = values.get("specialite_id", condition.specialite_id)
    await _validate_condition_target(db, formation_id, specialite_id)
    for field, value in values.items():
        setattr(condition, field, value)
    await _commit(db, "Les références de cette condition d'admission sont incohérentes.")
    await db.refresh(condition)
    return condition


@router.delete(
    "/conditions-admission/{condition_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_condition_admission(
    condition_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    condition = await _get_or_404(
        db,
        ConditionAdmission,
        condition_id,
        "Condition d'admission",
    )
    await db.delete(condition)
    await _commit(db, "La condition d'admission ne peut pas être supprimée.")
