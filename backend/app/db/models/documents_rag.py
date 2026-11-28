from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.db.models.academic import JSON_TYPE

# Default embedding dimension for multilingual cross-lingual models (e.g. bge-m3 / text-embedding-3-small)
EMBEDDING_DIM = 1536


class Document(TimestampMixin, Base):
    """Institutional document managed by an academic coordinator (brochure, syllabus, rules, FAQ)."""

    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint(
            "type_document IN ('BROCHURE', 'REGLEMENT', 'SYLLABUS', 'FAQ', 'GRILLE_TARIF', 'GUIDE_ADMISSION')",
            name="check_type_document_valide",
        ),
        CheckConstraint(
            "statut IN ('ACTIF', 'ARCHIVE', 'EN_TRAITEMENT', 'SUPPRIME')",
            name="check_statut_document_valide",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    type_document: Mapped[str] = mapped_column(String(30), nullable=False)
    statut: Mapped[str] = mapped_column(String(30), nullable=False, default="EN_TRAITEMENT")

    # Optional foreign key linking document to a specific program or specialty from SA-12
    formation_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("formations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    specialite_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("specialites.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Creator (coordinator / admin)
    cree_par_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Relationships
    versions: Mapped[list["DocumentVersion"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentVersion.numero_version.desc()",
    )
    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )
    traitements: Mapped[list["TraitementVectorisation"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="TraitementVectorisation.created_at.desc()",
    )


class DocumentVersion(TimestampMixin, Base):
    """Specific physical file upload version of a document (v1, v2, etc.)."""

    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint("document_id", "numero_version", name="uq_document_numero_version"),
        CheckConstraint("numero_version > 0", name="check_numero_version_positive"),
        CheckConstraint("taille_octets >= 0", name="check_taille_octets_positive"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    numero_version: Mapped[int] = mapped_column(Integer, nullable=False)
    nom_fichier_original: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    taille_octets: Mapped[int] = mapped_column(BigInteger, nullable=False)
    hash_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    est_courante: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    uploade_par_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("utilisateurs.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Relationships
    document: Mapped["Document"] = relationship(back_populates="versions")
    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="version",
        cascade="all, delete-orphan",
    )
    traitements: Mapped[list["TraitementVectorisation"]] = relationship(
        back_populates="version",
        cascade="all, delete-orphan",
    )


class DocumentChunk(TimestampMixin, Base):
    """Text chunk extracted from a document version, paired with its vector embedding for RAG."""

    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint("version_id", "chunk_index", name="uq_version_chunk_index"),
        CheckConstraint("chunk_index >= 0", name="check_chunk_index_positive"),
        Index("ix_document_chunks_document_version", "document_id", "version_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("document_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    contenu: Mapped[str] = mapped_column(Text, nullable=False)
    nb_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[list[Any] | dict[str, Any] | None] = mapped_column(JSON_TYPE, nullable=True)

    # Vector column via pgvector. Dimensions can be adapted (1536 by default)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)

    # Relationships
    document: Mapped["Document"] = relationship(back_populates="chunks")
    version: Mapped["DocumentVersion"] = relationship(back_populates="chunks")


class TraitementVectorisation(TimestampMixin, Base):
    """Job audit log tracking background RAG ingestion, chunking, and vector index sync."""

    __tablename__ = "traitements_vectorisation"
    __table_args__ = (
        CheckConstraint(
            "type_operation IN ('INDEXATION_AJOUT', 'REINDEXATION_MODIFICATION', 'PURGE_SUPPRESSION')",
            name="check_type_operation_valide",
        ),
        CheckConstraint(
            "statut IN ('EN_ATTENTE', 'EN_COURS', 'TERMINE', 'ECHEC')",
            name="check_statut_traitement_valide",
        ),
        CheckConstraint("tentatives >= 0", name="check_tentatives_positive"),
        CheckConstraint("nb_chunks_traites >= 0", name="check_chunks_traites_positive"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("document_versions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    type_operation: Mapped[str] = mapped_column(String(35), nullable=False)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="EN_ATTENTE", index=True)
    nb_chunks_traites: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    message_erreur: Mapped[str | None] = mapped_column(Text, nullable=True)
    tentatives: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    debut_traitement: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fin_traitement: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    document: Mapped["Document"] = relationship(back_populates="traitements")
    version: Mapped["DocumentVersion | None"] = relationship(back_populates="traitements")
