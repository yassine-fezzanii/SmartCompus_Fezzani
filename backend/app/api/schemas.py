from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CatalogueModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=2000)
    session_id: UUID | None = None


class ChatResponse(BaseModel):
    reply: str
    session_id: UUID


class CatalogueMatiere(CatalogueModel):
    id: UUID
    code: str
    nom: str
    description: str | None
    credits_ects: int | None
    volume_horaire: int | None


class CatalogueProgrammeMatiere(CatalogueModel):
    coefficient: Decimal
    est_obligatoire: bool
    ordre: int | None
    matiere: CatalogueMatiere


class CatalogueProgrammeEtude(CatalogueModel):
    id: UUID
    specialite_id: UUID
    annee_universitaire: str
    niveau_annee: int
    semestre: str
    credits_ects: int | None
    volume_horaire_total: int | None
    description: str | None
    programme_matieres: list[CatalogueProgrammeMatiere]


class CatalogueSpecialite(CatalogueModel):
    id: UUID
    formation_id: UUID
    code: str
    nom: str
    description: str | None
    capacite_accueil: int | None
    est_active: bool
    programmes_etudes: list[CatalogueProgrammeEtude]


class CatalogueTarif(CatalogueModel):
    id: UUID
    specialite_id: UUID | None
    annee_universitaire: str
    categorie_etudiant: str
    frais_inscription: Decimal
    montant_scolarite: Decimal
    devise: str


class CatalogueConditionAdmission(CatalogueModel):
    id: UUID
    formation_id: UUID
    specialite_id: UUID | None
    titre: str
    diplome_requis: str
    moyenne_minimale: Decimal | None
    type_selection: str
    pieces_a_fournir: list[Any] | dict[str, Any] | None
    description: str | None


class CatalogueFormation(CatalogueModel):
    id: UUID
    code: str
    titre: str
    niveau: str
    duree_annees: int
    langue_enseignement: str
    mode: str
    description: str | None
    est_active: bool
    specialites: list[CatalogueSpecialite]
    tarifs: list[CatalogueTarif]
    conditions_admission: list[CatalogueConditionAdmission]


class CatalogueCourse(BaseModel):
    formation_titre: str
    specialite_nom: str
    matiere_code: str
    matiere_nom: str
    niveau_annee: int
    semestre: str


class PortalUser(CatalogueModel):
    id: UUID
    nom: str
    prenom: str
    email: str
    role: str
    est_actif: bool
    telephone: str | None = None


class PortalAdmission(BaseModel):
    id: UUID
    candidat_nom: str
    candidat_prenom: str
    formation_titre: str
    specialite_nom: str | None
    date_soumission: datetime | None
    statut: str


class PortalSummary(BaseModel):
    candidats: int
    enseignants: int
    formations: int
    preinscriptions: int
    matieres: int
    matieres_programmees: int
    recent_preinscriptions: list[PortalAdmission]


class CatalogueInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class FormationCreate(CatalogueInput):
    code: str = Field(min_length=1, max_length=30)
    titre: str = Field(min_length=1, max_length=200)
    niveau: str = Field(min_length=1, max_length=50)
    duree_annees: int = Field(gt=0, le=32767)
    langue_enseignement: str = Field(default="Français", min_length=1, max_length=30)
    mode: str = Field(default="Présentiel", min_length=1, max_length=30)
    description: str | None = None
    est_active: bool = True


class FormationUpdate(CatalogueInput):
    code: str | None = Field(default=None, min_length=1, max_length=30)
    titre: str | None = Field(default=None, min_length=1, max_length=200)
    niveau: str | None = Field(default=None, min_length=1, max_length=50)
    duree_annees: int | None = Field(default=None, gt=0, le=32767)
    langue_enseignement: str | None = Field(default=None, min_length=1, max_length=30)
    mode: str | None = Field(default=None, min_length=1, max_length=30)
    description: str | None = None
    est_active: bool | None = None


class SpecialiteCreate(CatalogueInput):
    formation_id: UUID
    code: str = Field(min_length=1, max_length=30)
    nom: str = Field(min_length=1, max_length=200)
    description: str | None = None
    capacite_accueil: int | None = Field(default=None, ge=0)
    est_active: bool = True


class SpecialiteUpdate(CatalogueInput):
    formation_id: UUID | None = None
    code: str | None = Field(default=None, min_length=1, max_length=30)
    nom: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    capacite_accueil: int | None = Field(default=None, ge=0)
    est_active: bool | None = None


class ProgrammeEtudeCreate(CatalogueInput):
    specialite_id: UUID
    annee_universitaire: str = Field(min_length=4, max_length=9)
    niveau_annee: int = Field(gt=0, le=32767)
    semestre: str = Field(min_length=1, max_length=20)
    credits_ects: int | None = Field(default=None, ge=0, le=32767)
    volume_horaire_total: int | None = Field(default=None, ge=0)
    description: str | None = None


class ProgrammeEtudeUpdate(CatalogueInput):
    specialite_id: UUID | None = None
    annee_universitaire: str | None = Field(default=None, min_length=4, max_length=9)
    niveau_annee: int | None = Field(default=None, gt=0, le=32767)
    semestre: str | None = Field(default=None, min_length=1, max_length=20)
    credits_ects: int | None = Field(default=None, ge=0, le=32767)
    volume_horaire_total: int | None = Field(default=None, ge=0)
    description: str | None = None


class MatiereCreate(CatalogueInput):
    code: str = Field(min_length=1, max_length=30)
    nom: str = Field(min_length=1, max_length=200)
    description: str | None = None
    credits_ects: int | None = Field(default=None, ge=0, le=32767)
    volume_horaire: int | None = Field(default=None, ge=0)


class MatiereUpdate(CatalogueInput):
    code: str | None = Field(default=None, min_length=1, max_length=30)
    nom: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    credits_ects: int | None = Field(default=None, ge=0, le=32767)
    volume_horaire: int | None = Field(default=None, ge=0)


class ConditionAdmissionCreate(CatalogueInput):
    formation_id: UUID
    specialite_id: UUID | None = None
    titre: str = Field(min_length=1, max_length=200)
    diplome_requis: str = Field(min_length=1, max_length=150)
    moyenne_minimale: Decimal | None = Field(default=None, ge=0, max_digits=4, decimal_places=2)
    type_selection: str = Field(default="Dossier", min_length=1, max_length=50)
    pieces_a_fournir: list[Any] | dict[str, Any] | None = None
    description: str | None = None


class ConditionAdmissionUpdate(CatalogueInput):
    formation_id: UUID | None = None
    specialite_id: UUID | None = None
    titre: str | None = Field(default=None, min_length=1, max_length=200)
    diplome_requis: str | None = Field(default=None, min_length=1, max_length=150)
    moyenne_minimale: Decimal | None = Field(default=None, ge=0, max_digits=4, decimal_places=2)
    type_selection: str | None = Field(default=None, min_length=1, max_length=50)
    pieces_a_fournir: list[Any] | dict[str, Any] | None = None
    description: str | None = None


class ProgrammeMatiereCreate(CatalogueInput):
    coefficient: Decimal = Field(default=Decimal("1.00"), gt=0, max_digits=4, decimal_places=2)
    est_obligatoire: bool = True
    ordre: int | None = Field(default=None, ge=0, le=32767)


class ProgrammeMatiereUpdate(CatalogueInput):
    coefficient: Decimal | None = Field(default=None, gt=0, max_digits=4, decimal_places=2)
    est_obligatoire: bool | None = None
    ordre: int | None = Field(default=None, ge=0, le=32767)


UserRole = Literal["CANDIDAT", "RESPONSABLE", "ADMIN", "ENSEIGNANT"]
AdmissionStatus = Literal[
    "BROUILLON",
    "SOUMISE",
    "EN_ETUDE",
    "ENTRETIEN_PLANIFIE",
    "ACCEPTEE",
    "REFUSEE",
    "LISTE_ATTENTE",
]
Weekday = Literal["LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI", "DIMANCHE"]


class UtilisateurCreate(CatalogueInput):
    nom: str = Field(min_length=1, max_length=100)
    prenom: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    telephone: str | None = Field(default=None, max_length=30)
    role: UserRole = "CANDIDAT"
    est_actif: bool = True


class UtilisateurUpdate(CatalogueInput):
    nom: str | None = Field(default=None, min_length=1, max_length=100)
    prenom: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=3, max_length=255)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    telephone: str | None = Field(default=None, max_length=30)
    role: UserRole | None = None
    est_actif: bool | None = None


class AdmissionGestion(CatalogueModel):
    id: UUID
    candidat_id: UUID
    candidat_nom: str
    candidat_prenom: str
    candidat_email: str
    formation_id: UUID
    formation_titre: str
    specialite_id: UUID | None
    specialite_nom: str | None
    annee_universitaire: str
    statut: AdmissionStatus
    date_soumission: datetime | None
    commentaire_responsable: str | None


class AdmissionCreate(CatalogueInput):
    candidat_id: UUID
    formation_id: UUID
    specialite_id: UUID | None = None
    annee_universitaire: str = Field(min_length=4, max_length=9)
    statut: AdmissionStatus = "BROUILLON"
    date_soumission: datetime | None = None
    commentaire_responsable: str | None = None


class AdmissionUpdate(CatalogueInput):
    candidat_id: UUID | None = None
    formation_id: UUID | None = None
    specialite_id: UUID | None = None
    annee_universitaire: str | None = Field(default=None, min_length=4, max_length=9)
    statut: AdmissionStatus | None = None
    date_soumission: datetime | None = None
    commentaire_responsable: str | None = None


class GestionTarif(CatalogueModel):
    id: UUID
    formation_id: UUID
    formation_titre: str
    specialite_id: UUID | None
    specialite_nom: str | None
    annee_universitaire: str
    categorie_etudiant: str
    frais_inscription: Decimal
    montant_scolarite: Decimal
    devise: str
    modalites_paiement: str | None


class TarifCreate(CatalogueInput):
    formation_id: UUID
    specialite_id: UUID | None = None
    annee_universitaire: str = Field(min_length=4, max_length=9)
    categorie_etudiant: str = Field(default="National", min_length=1, max_length=50)
    frais_inscription: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    montant_scolarite: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    devise: str = Field(default="TND", min_length=1, max_length=10)
    modalites_paiement: str | None = None


class TarifUpdate(CatalogueInput):
    formation_id: UUID | None = None
    specialite_id: UUID | None = None
    annee_universitaire: str | None = Field(default=None, min_length=4, max_length=9)
    categorie_etudiant: str | None = Field(default=None, min_length=1, max_length=50)
    frais_inscription: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    montant_scolarite: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    devise: str | None = Field(default=None, min_length=1, max_length=10)
    modalites_paiement: str | None = None


class DepartementCreate(CatalogueInput):
    code: str = Field(min_length=1, max_length=30)
    nom: str = Field(min_length=1, max_length=150)
    description: str | None = None
    est_actif: bool = True


class DepartementGestion(CatalogueModel):
    id: UUID
    code: str
    nom: str
    description: str | None
    est_actif: bool


class DepartementUpdate(CatalogueInput):
    code: str | None = Field(default=None, min_length=1, max_length=30)
    nom: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    est_actif: bool | None = None


class InscriptionEtudiantCreate(CatalogueInput):
    utilisateur_id: UUID
    programme_id: UUID
    matricule: str = Field(min_length=1, max_length=50)
    date_inscription: date
    est_active: bool = True


class InscriptionEtudiantUpdate(CatalogueInput):
    programme_id: UUID | None = None
    matricule: str | None = Field(default=None, min_length=1, max_length=50)
    date_inscription: date | None = None
    est_active: bool | None = None


class InscriptionEtudiantGestion(CatalogueModel):
    id: UUID
    utilisateur_id: UUID
    programme_id: UUID
    matricule: str
    date_inscription: date
    est_active: bool
    etudiant_nom: str
    etudiant_prenom: str
    etudiant_email: str
    programme_titre: str
    annee_universitaire: str
    niveau_annee: int
    semestre: str


class CreneauEmploiCreate(CatalogueInput):
    programme_id: UUID
    matiere_id: UUID
    enseignant_id: UUID | None = None
    jour_semaine: Weekday
    heure_debut: time
    heure_fin: time
    salle: str = Field(min_length=1, max_length=100)


class CreneauEmploiUpdate(CatalogueInput):
    programme_id: UUID | None = None
    matiere_id: UUID | None = None
    enseignant_id: UUID | None = None
    jour_semaine: Weekday | None = None
    heure_debut: time | None = None
    heure_fin: time | None = None
    salle: str | None = Field(default=None, min_length=1, max_length=100)


class CreneauEmploiGestion(CatalogueModel):
    id: UUID
    programme_id: UUID
    matiere_id: UUID
    enseignant_id: UUID | None
    jour_semaine: Weekday
    heure_debut: time
    heure_fin: time
    salle: str
    formation_titre: str
    specialite_nom: str
    programme_titre: str
    annee_universitaire: str
    niveau_annee: int
    semestre: str
    matiere_code: str
    matiere_nom: str
    enseignant_nom: str | None


class NoteEtudiantCreate(CatalogueInput):
    inscription_id: UUID
    matiere_id: UUID
    evaluation: str = Field(min_length=1, max_length=120)
    note: Decimal = Field(ge=0, le=20, max_digits=4, decimal_places=2)
    date_evaluation: date
    commentaire: str | None = None


class NoteEtudiantUpdate(CatalogueInput):
    evaluation: str | None = Field(default=None, min_length=1, max_length=120)
    note: Decimal | None = Field(default=None, ge=0, le=20, max_digits=4, decimal_places=2)
    date_evaluation: date | None = None
    commentaire: str | None = None


class NoteEtudiantGestion(CatalogueModel):
    id: UUID
    inscription_id: UUID
    programme_id: UUID
    matiere_id: UUID
    evaluation: str
    note: Decimal
    date_evaluation: date
    commentaire: str | None
    matricule: str
    etudiant_nom: str
    etudiant_prenom: str
    matiere_code: str
    matiere_nom: str
    programme_titre: str
    annee_universitaire: str
    niveau_annee: int
    semestre: str
