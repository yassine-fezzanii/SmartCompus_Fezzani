import re
import unicodedata
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.schemas import (
    CatalogueCourse,
    CatalogueFormation,
    ChatRequest,
    ChatResponse,
    PortalAdmission,
    PortalSummary,
    PortalUser,
)
from app.db.session import get_db
from app.db.models.academic import (
    Formation,
    Matiere,
    ProgrammeEtude,
    ProgrammeMatiere,
    Specialite,
)
from app.db.models.users_admissions import DemandePreinscription, Utilisateur

router = APIRouter()

CATALOG_UNAVAILABLE_REPLY = (
    "Le catalogue des formations sera bientôt disponible. "
    "En attendant, vous pouvez me demander les conditions d’admission "
    "ou les étapes de préinscription."
)


def _normalize_message(message: str) -> str:
    normalized = unicodedata.normalize("NFKD", message)
    without_accents = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    return re.sub(r"\s+", " ", without_accents.casefold()).strip()


def _build_reply(message: str) -> str:
    normalized = _normalize_message(message)

    if any(
        keyword in normalized
        for keyword in ("formation", "formations", "filiere", "filieres", "parcours")
    ):
        return CATALOG_UNAVAILABLE_REPLY

    if any(
        keyword in normalized
        for keyword in ("admission", "admis", "conditions", "condition", "dossier")
    ):
        return (
            "Les conditions d’admission dépendent de la formation choisie. "
            "Préparez vos diplômes, relevés de notes et pièces d’identité, "
            "puis vérifiez les exigences propres à votre parcours dès que le catalogue sera disponible."
        )

    if any(
        keyword in normalized
        for keyword in ("preinscription", "inscription", "candidature", "candidater")
    ):
        return (
            "La préinscription se fera en trois étapes : choisir une formation, "
            "renseigner vos informations et déposer les pièces demandées. "
            "La procédure détaillée sera disponible prochainement."
        )

    return (
        "Je peux vous renseigner sur les formations, les conditions d’admission "
        "et la procédure de préinscription. Pouvez-vous préciser votre question ?"
    )


@router.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "smartcampus-api"}


@router.get(
    "/catalog/formations",
    response_model=list[CatalogueFormation],
    tags=["catalog"],
)
async def list_formations(db: AsyncSession = Depends(get_db)) -> list[Formation]:
    statement = (
        select(Formation)
        .options(
            selectinload(Formation.specialites)
            .selectinload(Specialite.programmes_etudes)
            .selectinload(ProgrammeEtude.programme_matieres)
            .selectinload(ProgrammeMatiere.matiere),
            selectinload(Formation.tarifs),
            selectinload(Formation.conditions_admission),
        )
        .order_by(Formation.titre, Formation.code)
    )
    result = await db.scalars(statement)
    return list(result.all())


@router.get("/catalog/courses", response_model=list[CatalogueCourse], tags=["catalog"])
async def list_catalog_courses(
    db: AsyncSession = Depends(get_db),
) -> list[CatalogueCourse]:
    statement = (
        select(
            Formation.titre.label("formation_titre"),
            Specialite.nom.label("specialite_nom"),
            Matiere.code.label("matiere_code"),
            Matiere.nom.label("matiere_nom"),
            ProgrammeEtude.niveau_annee,
            ProgrammeEtude.semestre,
        )
        .join(Specialite, Specialite.formation_id == Formation.id)
        .join(ProgrammeEtude, ProgrammeEtude.specialite_id == Specialite.id)
        .join(ProgrammeMatiere, ProgrammeMatiere.programme_id == ProgrammeEtude.id)
        .join(Matiere, ProgrammeMatiere.matiere_id == Matiere.id)
        .order_by(
            Formation.titre,
            Specialite.nom,
            ProgrammeEtude.niveau_annee,
            ProgrammeEtude.semestre,
            Matiere.nom,
        )
    )
    result = await db.execute(statement)
    return [CatalogueCourse.model_validate(dict(row._mapping)) for row in result]


async def _list_admissions(
    db: AsyncSession,
    limit: int | None = None,
) -> list[PortalAdmission]:
    statement = (
        select(
            DemandePreinscription.id.label("id"),
            Utilisateur.nom.label("candidat_nom"),
            Utilisateur.prenom.label("candidat_prenom"),
            Formation.titre.label("formation_titre"),
            Specialite.nom.label("specialite_nom"),
            DemandePreinscription.date_soumission.label("date_soumission"),
            DemandePreinscription.statut.label("statut"),
        )
        .join(Utilisateur, DemandePreinscription.candidat_id == Utilisateur.id)
        .join(Formation, DemandePreinscription.formation_id == Formation.id)
        .outerjoin(Specialite, DemandePreinscription.specialite_id == Specialite.id)
        .order_by(
            DemandePreinscription.date_soumission.desc().nulls_last(),
            DemandePreinscription.created_at.desc(),
        )
    )
    if limit is not None:
        statement = statement.limit(limit)
    result = await db.execute(statement)
    return [PortalAdmission.model_validate(dict(row._mapping)) for row in result]


@router.get("/portal/users", response_model=list[PortalUser], tags=["portal"])
async def list_portal_users(db: AsyncSession = Depends(get_db)) -> list[Utilisateur]:
    result = await db.scalars(
        select(Utilisateur).order_by(Utilisateur.nom, Utilisateur.prenom)
    )
    return list(result.all())


@router.get("/portal/admissions", response_model=list[PortalAdmission], tags=["portal"])
async def list_portal_admissions(
    db: AsyncSession = Depends(get_db),
) -> list[PortalAdmission]:
    return await _list_admissions(db)


@router.get("/portal/summary", response_model=PortalSummary, tags=["portal"])
async def portal_summary(db: AsyncSession = Depends(get_db)) -> PortalSummary:
    role_counts_result = await db.execute(
        select(Utilisateur.role, func.count())
        .group_by(Utilisateur.role)
    )
    role_counts = dict(role_counts_result.all())
    formations = await db.scalar(select(func.count()).select_from(Formation)) or 0
    preinscriptions = (
        await db.scalar(select(func.count()).select_from(DemandePreinscription)) or 0
    )
    matieres = await db.scalar(select(func.count()).select_from(Matiere)) or 0
    matieres_programmees = (
        await db.scalar(select(func.count()).select_from(ProgrammeMatiere)) or 0
    )
    return PortalSummary(
        candidats=role_counts.get("CANDIDAT", 0),
        enseignants=role_counts.get("ENSEIGNANT", 0),
        formations=formations,
        preinscriptions=preinscriptions,
        matieres=matieres,
        matieres_programmees=matieres_programmees,
        recent_preinscriptions=await _list_admissions(db, limit=5),
    )


@router.post("/chat", response_model=ChatResponse, tags=["chat"])
async def chat(request: ChatRequest) -> ChatResponse:
    session_id: UUID = request.session_id or uuid4()
    return ChatResponse(reply=_build_reply(request.message), session_id=session_id)
