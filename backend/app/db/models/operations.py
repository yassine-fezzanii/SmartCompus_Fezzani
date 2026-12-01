from datetime import date, time
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Departement(TimestampMixin, Base):
    __tablename__ = "departements"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    nom: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class InscriptionEtudiant(TimestampMixin, Base):
    __tablename__ = "inscriptions_etudiants"
    __table_args__ = (
        UniqueConstraint("id", "programme_id", name="uq_inscription_id_programme"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    utilisateur_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    programme_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("programmes_etudes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    matricule: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    date_inscription: Mapped[date] = mapped_column(Date, nullable=False)
    est_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    utilisateur: Mapped["Utilisateur"] = relationship()
    programme: Mapped["ProgrammeEtude"] = relationship()
    notes: Mapped[list["NoteEtudiant"]] = relationship(
        back_populates="inscription",
        cascade="all, delete-orphan",
    )


class NoteEtudiant(TimestampMixin, Base):
    __tablename__ = "notes_etudiants"
    __table_args__ = (
        CheckConstraint("note >= 0 AND note <= 20", name="note_sur_vingt"),
        UniqueConstraint(
            "inscription_id",
            "matiere_id",
            "evaluation",
            name="uq_note_evaluation_etudiant",
        ),
        ForeignKeyConstraint(
            ["inscription_id", "programme_id"],
            ["inscriptions_etudiants.id", "inscriptions_etudiants.programme_id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["programme_id", "matiere_id"],
            ["programme_matieres.programme_id", "programme_matieres.matiere_id"],
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    inscription_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    programme_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("programmes_etudes.id", ondelete="CASCADE"),
        nullable=False,
    )
    matiere_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("matieres.id", ondelete="RESTRICT"),
        nullable=False,
    )
    evaluation: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    date_evaluation: Mapped[date] = mapped_column(Date, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(Text, nullable=True)

    inscription: Mapped[InscriptionEtudiant] = relationship(back_populates="notes")
    matiere: Mapped["Matiere"] = relationship()


class CreneauEmploi(TimestampMixin, Base):
    __tablename__ = "creneaux_emploi"
    __table_args__ = (
        CheckConstraint(
            "jour_semaine IN ('LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI', 'DIMANCHE')",
            name="jour_semaine_valide",
        ),
        CheckConstraint("heure_fin > heure_debut", name="heures_creneau_valides"),
        UniqueConstraint(
            "programme_id",
            "matiere_id",
            "jour_semaine",
            "heure_debut",
            name="uq_creneau_matiere_debut",
        ),
        ForeignKeyConstraint(
            ["programme_id", "matiere_id"],
            ["programme_matieres.programme_id", "programme_matieres.matiere_id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    programme_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("programmes_etudes.id", ondelete="CASCADE"),
        nullable=False,
    )
    matiere_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("matieres.id", ondelete="RESTRICT"),
        nullable=False,
    )
    enseignant_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    jour_semaine: Mapped[str] = mapped_column(String(10), nullable=False)
    heure_debut: Mapped[time] = mapped_column(Time, nullable=False)
    heure_fin: Mapped[time] = mapped_column(Time, nullable=False)
    salle: Mapped[str] = mapped_column(String(100), nullable=False)

    programme: Mapped["ProgrammeEtude"] = relationship()
    matiere: Mapped["Matiere"] = relationship()
    enseignant: Mapped["Utilisateur | None"] = relationship()
