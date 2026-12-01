"""add departments, student enrollments, grades, and timetable slots

Revision ID: 20261201_0004
Revises: 20261128_0003
Create Date: 2026-12-01 22:30:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261201_0004"
down_revision: str | Sequence[str] | None = "20261128_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "departements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("nom", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("est_actif", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_departements")),
        sa.UniqueConstraint("code", name=op.f("uq_departements_code")),
    )

    op.create_table(
        "inscriptions_etudiants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("utilisateur_id", sa.Uuid(), nullable=False),
        sa.Column("programme_id", sa.Uuid(), nullable=False),
        sa.Column("matricule", sa.String(length=50), nullable=False),
        sa.Column("date_inscription", sa.Date(), nullable=False),
        sa.Column("est_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["programme_id"],
            ["programmes_etudes.id"],
            name=op.f("fk_inscriptions_etudiants_programme_id_programmes_etudes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["utilisateur_id"],
            ["utilisateurs.id"],
            name=op.f("fk_inscriptions_etudiants_utilisateur_id_utilisateurs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inscriptions_etudiants")),
        sa.UniqueConstraint("id", "programme_id", name="uq_inscription_id_programme"),
        sa.UniqueConstraint("matricule", name=op.f("uq_inscriptions_etudiants_matricule")),
        sa.UniqueConstraint("utilisateur_id", name=op.f("uq_inscriptions_etudiants_utilisateur_id")),
    )
    op.create_index(
        op.f("ix_inscriptions_etudiants_programme_id"),
        "inscriptions_etudiants",
        ["programme_id"],
        unique=False,
    )

    op.create_table(
        "notes_etudiants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("inscription_id", sa.Uuid(), nullable=False),
        sa.Column("programme_id", sa.Uuid(), nullable=False),
        sa.Column("matiere_id", sa.Uuid(), nullable=False),
        sa.Column("evaluation", sa.String(length=120), nullable=False),
        sa.Column("note", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("date_evaluation", sa.Date(), nullable=False),
        sa.Column("commentaire", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("note >= 0 AND note <= 20", name=op.f("ck_notes_etudiants_note_sur_vingt")),
        sa.ForeignKeyConstraint(
            ["inscription_id", "programme_id"],
            ["inscriptions_etudiants.id", "inscriptions_etudiants.programme_id"],
            name=op.f("fk_notes_etudiants_inscription_id_inscriptions_etudiants"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["matiere_id"],
            ["matieres.id"],
            name=op.f("fk_notes_etudiants_matiere_id_matieres"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["programme_id"],
            ["programmes_etudes.id"],
            name=op.f("fk_notes_etudiants_programme_id_programmes_etudes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["programme_id", "matiere_id"],
            ["programme_matieres.programme_id", "programme_matieres.matiere_id"],
            name=op.f("fk_notes_etudiants_programme_id_programme_matieres"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notes_etudiants")),
        sa.UniqueConstraint(
            "inscription_id",
            "matiere_id",
            "evaluation",
            name="uq_note_evaluation_etudiant",
        ),
    )
    op.create_index(
        op.f("ix_notes_etudiants_inscription_id"),
        "notes_etudiants",
        ["inscription_id"],
        unique=False,
    )

    op.create_table(
        "creneaux_emploi",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("programme_id", sa.Uuid(), nullable=False),
        sa.Column("matiere_id", sa.Uuid(), nullable=False),
        sa.Column("enseignant_id", sa.Uuid(), nullable=True),
        sa.Column("jour_semaine", sa.String(length=10), nullable=False),
        sa.Column("heure_debut", sa.Time(), nullable=False),
        sa.Column("heure_fin", sa.Time(), nullable=False),
        sa.Column("salle", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "jour_semaine IN ('LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI', 'DIMANCHE')",
            name=op.f("ck_creneaux_emploi_jour_semaine_valide"),
        ),
        sa.CheckConstraint("heure_fin > heure_debut", name=op.f("ck_creneaux_emploi_heures_creneau_valides")),
        sa.ForeignKeyConstraint(
            ["enseignant_id"],
            ["utilisateurs.id"],
            name=op.f("fk_creneaux_emploi_enseignant_id_utilisateurs"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["matiere_id"],
            ["matieres.id"],
            name=op.f("fk_creneaux_emploi_matiere_id_matieres"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["programme_id"],
            ["programmes_etudes.id"],
            name=op.f("fk_creneaux_emploi_programme_id_programmes_etudes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["programme_id", "matiere_id"],
            ["programme_matieres.programme_id", "programme_matieres.matiere_id"],
            name=op.f("fk_creneaux_emploi_programme_id_programme_matieres"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_creneaux_emploi")),
        sa.UniqueConstraint(
            "programme_id",
            "matiere_id",
            "jour_semaine",
            "heure_debut",
            name="uq_creneau_matiere_debut",
        ),
    )
    op.create_index(
        op.f("ix_creneaux_emploi_enseignant_id"),
        "creneaux_emploi",
        ["enseignant_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_creneaux_emploi_enseignant_id"), table_name="creneaux_emploi")
    op.drop_table("creneaux_emploi")
    op.drop_index(op.f("ix_notes_etudiants_inscription_id"), table_name="notes_etudiants")
    op.drop_table("notes_etudiants")
    op.drop_index(op.f("ix_inscriptions_etudiants_programme_id"), table_name="inscriptions_etudiants")
    op.drop_table("inscriptions_etudiants")
    op.drop_table("departements")
