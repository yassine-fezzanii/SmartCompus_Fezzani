from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.db.models.academic import JSON_TYPE


class Utilisateur(TimestampMixin, Base):
    """Unified user table for candidates, academic coordinators (responsables), and admins."""

    __tablename__ = "utilisateurs"
    __table_args__ = (
        CheckConstraint(
            "role IN ('CANDIDAT', 'RESPONSABLE', 'ADMIN', 'ENSEIGNANT')",
            name="check_role_valide",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    telephone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="CANDIDAT")
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships
    profil_academique: Mapped["ProfilAcademique | None"] = relationship(
        back_populates="utilisateur",
        uselist=False,
        cascade="all, delete-orphan",
    )
    candidatures: Mapped[list["DemandePreinscription"]] = relationship(
        back_populates="candidat",
        foreign_keys="DemandePreinscription.candidat_id",
        cascade="all, delete-orphan",
    )
    demandes_equivalences: Mapped[list["DemandeEquivalence"]] = relationship(
        back_populates="candidat",
        foreign_keys="DemandeEquivalence.candidat_id",
        cascade="all, delete-orphan",
    )
    rendez_vous_candidat: Mapped[list["RendezVous"]] = relationship(
        back_populates="candidat",
        foreign_keys="RendezVous.candidat_id",
    )
    rendez_vous_responsable: Mapped[list["RendezVous"]] = relationship(
        back_populates="responsable",
        foreign_keys="RendezVous.responsable_id",
    )
    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="utilisateur",
    )


class Visiteur(TimestampMixin, Base):
    """Anonymous visitors tracking (without account), linkable to a user upon registration."""

    __tablename__ = "visiteurs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    visitor_token: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid4,
        index=True,
    )
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    utilisateur_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dernier_acces: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
    )

    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="visiteur",
    )


class Conversation(TimestampMixin, Base):
    """Chat sessions matching session_id UUID, linked to either a visitor or an authenticated user."""

    __tablename__ = "conversations"
    __table_args__ = (
        CheckConstraint(
            "visiteur_id IS NOT NULL OR utilisateur_id IS NOT NULL",
            name="check_conversation_owner",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    visiteur_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("visiteurs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    utilisateur_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    titre: Mapped[str | None] = mapped_column(String(200), nullable=True)

    visiteur: Mapped["Visiteur | None"] = relationship(back_populates="conversations")
    utilisateur: Mapped["Utilisateur | None"] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(TimestampMixin, Base):
    """Conversation messages with support for text, voice transcription, and multilingual metadata."""

    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("sender IN ('USER', 'ASSISTANT', 'SYSTEM')", name="check_message_sender"),
        CheckConstraint("type_message IN ('TEXT', 'AUDIO')", name="check_message_type"),
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    conversation_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sender: Mapped[str] = mapped_column(String(20), nullable=False)
    type_message: Mapped[str] = mapped_column(String(20), nullable=False, default="TEXT")
    contenu: Mapped[str] = mapped_column(Text, nullable=False)
    audio_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    langue_detectee: Mapped[str | None] = mapped_column(String(10), nullable=True)  # ar, fr, en, ar-TN
    sources_json: Mapped[list[Any] | dict[str, Any] | None] = mapped_column(JSON_TYPE, nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class ProfilAcademique(TimestampMixin, Base):
    """Candidate's prior academic credentials, diplomas, and background."""

    __tablename__ = "profils_academiques"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    utilisateur_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    dernier_diplome: Mapped[str] = mapped_column(String(150), nullable=False)
    etablissement_origine: Mapped[str] = mapped_column(String(200), nullable=False)
    specialite_origine: Mapped[str] = mapped_column(String(150), nullable=False)
    annee_obtention: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    moyenne_generale: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    niveau_langue_francais: Mapped[str | None] = mapped_column(String(20), nullable=True)
    niveau_langue_anglais: Mapped[str | None] = mapped_column(String(20), nullable=True)

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="profil_academique")


class DemandePreinscription(TimestampMixin, Base):
    """Pre-registration / admission application submitted by a candidate."""

    __tablename__ = "demandes_preinscription"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('BROUILLON', 'SOUMISE', 'EN_ETUDE', 'ENTRETIEN_PLANIFIE', 'ACCEPTEE', 'REFUSEE', 'LISTE_ATTENTE')",
            name="check_statut_candidature",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    candidat_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    formation_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("formations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    specialite_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("specialites.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    annee_universitaire: Mapped[str] = mapped_column(String(9), nullable=False)
    statut: Mapped[str] = mapped_column(String(30), nullable=False, default="BROUILLON")
    date_soumission: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pieces_jointes_json: Mapped[list[Any] | dict[str, Any] | None] = mapped_column(JSON_TYPE, nullable=True)
    commentaire_responsable: Mapped[str | None] = mapped_column(Text, nullable=True)

    candidat: Mapped["Utilisateur"] = relationship(
        back_populates="candidatures",
        foreign_keys=[candidat_id],
    )
    equivalences: Mapped[list["DemandeEquivalence"]] = relationship(
        back_populates="candidature",
        cascade="all, delete-orphan",
    )
    rendez_vous: Mapped[list["RendezVous"]] = relationship(
        back_populates="candidature",
    )


class DemandeEquivalence(TimestampMixin, Base):
    """Subject equivalence or credit transfer request submitted alongside an application."""

    __tablename__ = "demandes_equivalences"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('EN_ATTENTE', 'APPROUVEE', 'REJETEE')",
            name="check_statut_equivalence",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    candidat_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    candidature_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("demandes_preinscription.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    matiere_cible_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("matieres.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    diplome_ou_matiere_origine: Mapped[str] = mapped_column(String(200), nullable=False)
    etablissement_origine: Mapped[str] = mapped_column(String(200), nullable=False)
    justificatif_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="EN_ATTENTE")
    decision_par_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="SET NULL"),
        nullable=True,
    )
    commentaire_decision: Mapped[str | None] = mapped_column(Text, nullable=True)

    candidat: Mapped["Utilisateur"] = relationship(
        back_populates="demandes_equivalences",
        foreign_keys=[candidat_id],
    )
    candidature: Mapped["DemandePreinscription"] = relationship(back_populates="equivalences")


class RendezVous(TimestampMixin, Base):
    """Scheduled appointment between a candidate and an academic coordinator."""

    __tablename__ = "rendez_vous"
    __table_args__ = (
        CheckConstraint("duree_minutes > 0", name="check_duree_positive"),
        CheckConstraint(
            "type_rdv IN ('ORIENTATION', 'ENTRETIEN_ADMISSION')",
            name="check_type_rdv",
        ),
        CheckConstraint(
            "statut IN ('PLANIFIE', 'CONFIRME', 'ANNULE', 'TERMINE')",
            name="check_statut_rdv",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    candidat_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    responsable_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    candidature_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("demandes_preinscription.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    date_heure: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    duree_minutes: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=30)
    type_rdv: Mapped[str] = mapped_column(String(30), nullable=False, default="ENTRETIEN_ADMISSION")
    lieu_ou_lien: Mapped[str | None] = mapped_column(String(300), nullable=True)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="PLANIFIE")
    notes_preparation: Mapped[str | None] = mapped_column(Text, nullable=True)

    candidat: Mapped["Utilisateur"] = relationship(
        back_populates="rendez_vous_candidat",
        foreign_keys=[candidat_id],
    )
    responsable: Mapped["Utilisateur"] = relationship(
        back_populates="rendez_vous_responsable",
        foreign_keys=[responsable_id],
    )
    candidature: Mapped["DemandePreinscription | None"] = relationship(back_populates="rendez_vous")
    entretien: Mapped["Entretien | None"] = relationship(
        back_populates="rendez_vous",
        uselist=False,
        cascade="all, delete-orphan",
    )


class Entretien(TimestampMixin, Base):
    """Interview evaluation results, rubric score, and final admissions committee recommendation."""

    __tablename__ = "entretiens"
    __table_args__ = (
        CheckConstraint("avis IN ('FAVORABLE', 'RESERVE', 'DEFAVORABLE')", name="check_avis_entretien"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    rendez_vous_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("rendez_vous.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    evaluateur_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    note_globale: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    grille_evaluation: Mapped[list[Any] | dict[str, Any] | None] = mapped_column(JSON_TYPE, nullable=True)
    avis: Mapped[str] = mapped_column(String(20), nullable=False)
    commentaires: Mapped[str | None] = mapped_column(Text, nullable=True)
    date_evaluation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
    )

    rendez_vous: Mapped["RendezVous"] = relationship(back_populates="entretien")
