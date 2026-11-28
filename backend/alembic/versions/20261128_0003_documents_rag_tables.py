"""create documents, document_versions, document_chunks, and vector treatments tables

Revision ID: 20261128_0003
Revises: 20261128_0002
Create Date: 2026-11-28 18:15:00
"""
from collections.abc import Sequence

import pgvector.sqlalchemy
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261128_0003"
down_revision: str | Sequence[str] | None = "20261128_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. documents
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("titre", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("type_document", sa.String(length=30), nullable=False),
        sa.Column("statut", sa.String(length=30), nullable=False),
        sa.Column("formation_id", sa.Uuid(), nullable=True),
        sa.Column("specialite_id", sa.Uuid(), nullable=True),
        sa.Column("cree_par_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "type_document IN ('BROCHURE', 'REGLEMENT', 'SYLLABUS', 'FAQ', 'GRILLE_TARIF', 'GUIDE_ADMISSION')",
            name=op.f("ck_documents_check_type_document_valide"),
        ),
        sa.CheckConstraint(
            "statut IN ('ACTIF', 'ARCHIVE', 'EN_TRAITEMENT', 'SUPPRIME')",
            name=op.f("ck_documents_check_statut_document_valide"),
        ),
        sa.ForeignKeyConstraint(["cree_par_id"], ["utilisateurs.id"], name=op.f("fk_documents_cree_par_id_utilisateurs"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["formation_id"], ["formations.id"], name=op.f("fk_documents_formation_id_formations"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["specialite_id"], ["specialites.id"], name=op.f("fk_documents_specialite_id_specialites"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_documents")),
    )
    op.create_index(op.f("ix_documents_cree_par_id"), "documents", ["cree_par_id"], unique=False)
    op.create_index(op.f("ix_documents_formation_id"), "documents", ["formation_id"], unique=False)
    op.create_index(op.f("ix_documents_specialite_id"), "documents", ["specialite_id"], unique=False)

    # 2. document_versions
    op.create_table(
        "document_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("numero_version", sa.Integer(), nullable=False),
        sa.Column("nom_fichier_original", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("taille_octets", sa.BigInteger(), nullable=False),
        sa.Column("hash_sha256", sa.String(length=64), nullable=False),
        sa.Column("est_courante", sa.Boolean(), nullable=False),
        sa.Column("uploade_par_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("numero_version > 0", name=op.f("ck_document_versions_check_numero_version_positive")),
        sa.CheckConstraint("taille_octets >= 0", name=op.f("ck_document_versions_check_taille_octets_positive")),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], name=op.f("fk_document_versions_document_id_documents"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploade_par_id"], ["utilisateurs.id"], name=op.f("fk_document_versions_uploade_par_id_utilisateurs"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_versions")),
        sa.UniqueConstraint("document_id", "numero_version", name="uq_document_numero_version"),
    )
    op.create_index(op.f("ix_document_versions_document_id"), "document_versions", ["document_id"], unique=False)
    op.create_index(op.f("ix_document_versions_hash_sha256"), "document_versions", ["hash_sha256"], unique=False)

    # 3. document_chunks (with Vector column and HNSW index)
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("contenu", sa.Text(), nullable=False),
        sa.Column("nb_tokens", sa.Integer(), nullable=True),
        sa.Column("metadata_json", sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"), nullable=True),
        sa.Column("embedding", pgvector.sqlalchemy.vector.VECTOR(dim=1536), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("chunk_index >= 0", name=op.f("ck_document_chunks_check_chunk_index_positive")),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], name=op.f("fk_document_chunks_document_id_documents"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["version_id"], ["document_versions.id"], name=op.f("fk_document_chunks_version_id_document_versions"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_chunks")),
        sa.UniqueConstraint("version_id", "chunk_index", name="uq_version_chunk_index"),
    )
    op.create_index(op.f("ix_document_chunks_document_id"), "document_chunks", ["document_id"], unique=False)
    op.create_index(op.f("ix_document_chunks_version_id"), "document_chunks", ["version_id"], unique=False)
    op.create_index("ix_document_chunks_document_version", "document_chunks", ["document_id", "version_id"], unique=False)

    # 4. traitements_vectorisation
    op.create_table(
        "traitements_vectorisation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=True),
        sa.Column("type_operation", sa.String(length=35), nullable=False),
        sa.Column("statut", sa.String(length=20), nullable=False),
        sa.Column("nb_chunks_traites", sa.Integer(), nullable=False),
        sa.Column("message_erreur", sa.Text(), nullable=True),
        sa.Column("tentatives", sa.Integer(), nullable=False),
        sa.Column("debut_traitement", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fin_traitement", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "type_operation IN ('INDEXATION_AJOUT', 'REINDEXATION_MODIFICATION', 'PURGE_SUPPRESSION')",
            name=op.f("ck_traitements_vectorisation_check_type_operation_valide"),
        ),
        sa.CheckConstraint(
            "statut IN ('EN_ATTENTE', 'EN_COURS', 'TERMINE', 'ECHEC')",
            name=op.f("ck_traitements_vectorisation_check_statut_traitement_valide"),
        ),
        sa.CheckConstraint("tentatives >= 0", name=op.f("ck_traitements_vectorisation_check_tentatives_positive")),
        sa.CheckConstraint("nb_chunks_traites >= 0", name=op.f("ck_traitements_vectorisation_check_chunks_traites_positive")),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], name=op.f("fk_traitements_vectorisation_document_id_documents"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["version_id"], ["document_versions.id"], name=op.f("fk_traitements_vectorisation_version_id_document_versions"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_traitements_vectorisation")),
    )
    op.create_index(op.f("ix_traitements_vectorisation_document_id"), "traitements_vectorisation", ["document_id"], unique=False)
    op.create_index(op.f("ix_traitements_vectorisation_version_id"), "traitements_vectorisation", ["version_id"], unique=False)
    op.create_index(op.f("ix_traitements_vectorisation_statut"), "traitements_vectorisation", ["statut"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_traitements_vectorisation_statut"), table_name="traitements_vectorisation")
    op.drop_index(op.f("ix_traitements_vectorisation_version_id"), table_name="traitements_vectorisation")
    op.drop_index(op.f("ix_traitements_vectorisation_document_id"), table_name="traitements_vectorisation")
    op.drop_table("traitements_vectorisation")
    op.drop_index("ix_document_chunks_document_version", table_name="document_chunks")
    op.drop_index(op.f("ix_document_chunks_version_id"), table_name="document_chunks")
    op.drop_index(op.f("ix_document_chunks_document_id"), table_name="document_chunks")
    op.drop_table("document_chunks")
    op.drop_index(op.f("ix_document_versions_hash_sha256"), table_name="document_versions")
    op.drop_index(op.f("ix_document_versions_document_id"), table_name="document_versions")
    op.drop_table("document_versions")
    op.drop_index(op.f("ix_documents_specialite_id"), table_name="documents")
    op.drop_index(op.f("ix_documents_formation_id"), table_name="documents")
    op.drop_index(op.f("ix_documents_cree_par_id"), table_name="documents")
    op.drop_table("documents")
