"""create users, admissions, conversations, and interview tables

Revision ID: 20261128_0002
Revises: 20261127_0001
Create Date: 2026-11-28 16:35:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261128_0002"
down_revision: str | Sequence[str] | None = "20261127_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. utilisateurs
    op.create_table(
        "utilisateurs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("nom", sa.String(length=100), nullable=False),
        sa.Column("prenom", sa.String(length=100), nullable=False),
        sa.Column("telephone", sa.String(length=30), nullable=True),
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("est_actif", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("role IN ('CANDIDAT', 'RESPONSABLE', 'ADMIN', 'ENSEIGNANT')", name=op.f("ck_utilisateurs_check_role_valide")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_utilisateurs")),
    )
    op.create_index(op.f("ix_utilisateurs_email"), "utilisateurs", ["email"], unique=True)

    # 2. visiteurs
    op.create_table(
        "visiteurs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("visitor_token", sa.Uuid(), nullable=False),
        sa.Column("ip_hash", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("utilisateur_id", sa.Uuid(), nullable=True),
        sa.Column("dernier_acces", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_visiteurs_utilisateur_id_utilisateurs"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_visiteurs")),
    )
    op.create_index(op.f("ix_visiteurs_utilisateur_id"), "visiteurs", ["utilisateur_id"], unique=False)
    op.create_index(op.f("ix_visiteurs_visitor_token"), "visiteurs", ["visitor_token"], unique=True)

    # 3. conversations
    op.create_table(
        "conversations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("visiteur_id", sa.Uuid(), nullable=True),
        sa.Column("utilisateur_id", sa.Uuid(), nullable=True),
        sa.Column("titre", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("visiteur_id IS NOT NULL OR utilisateur_id IS NOT NULL", name=op.f("ck_conversations_check_conversation_owner")),
        sa.ForeignKeyConstraint(["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_conversations_utilisateur_id_utilisateurs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["visiteur_id"], ["visiteurs.id"], name=op.f("fk_conversations_visiteur_id_visiteurs"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_conversations")),
    )
    op.create_index(op.f("ix_conversations_utilisateur_id"), "conversations", ["utilisateur_id"], unique=False)
    op.create_index(op.f("ix_conversations_visiteur_id"), "conversations", ["visiteur_id"], unique=False)

    # 4. messages
    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("sender", sa.String(length=20), nullable=False),
        sa.Column("type_message", sa.String(length=20), nullable=False),
        sa.Column("contenu", sa.Text(), nullable=False),
        sa.Column("audio_url", sa.String(length=500), nullable=True),
        sa.Column("langue_detectee", sa.String(length=10), nullable=True),
        sa.Column("sources_json", sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("sender IN ('USER', 'ASSISTANT', 'SYSTEM')", name=op.f("ck_messages_check_message_sender")),
        sa.CheckConstraint("type_message IN ('TEXT', 'AUDIO')", name=op.f("ck_messages_check_message_type")),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], name=op.f("fk_messages_conversation_id_conversations"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_messages")),
    )
    op.create_index(op.f("ix_messages_conversation_id"), "messages", ["conversation_id"], unique=False)
    op.create_index("ix_messages_conversation_created", "messages", ["conversation_id", "created_at"], unique=False)

    # 5. profils_academiques
    op.create_table(
        "profils_academiques",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("utilisateur_id", sa.Uuid(), nullable=False),
        sa.Column("dernier_diplome", sa.String(length=150), nullable=False),
        sa.Column("etablissement_origine", sa.String(length=200), nullable=False),
        sa.Column("specialite_origine", sa.String(length=150), nullable=False),
        sa.Column("annee_obtention", sa.SmallInteger(), nullable=False),
        sa.Column("moyenne_generale", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("niveau_langue_francais", sa.String(length=20), nullable=True),
        sa.Column("niveau_langue_anglais", sa.String(length=20), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_profils_academiques_utilisateur_id_utilisateurs"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_profils_academiques")),
        sa.UniqueConstraint("utilisateur_id", name=op.f("uq_profils_academiques_utilisateur_id")),
    )

    # 6. demandes_preinscription
    op.create_table(
        "demandes_preinscription",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("candidat_id", sa.Uuid(), nullable=False),
        sa.Column("formation_id", sa.Uuid(), nullable=False),
        sa.Column("specialite_id", sa.Uuid(), nullable=True),
        sa.Column("annee_universitaire", sa.String(length=9), nullable=False),
        sa.Column("statut", sa.String(length=30), nullable=False),
        sa.Column("date_soumission", sa.DateTime(timezone=True), nullable=True),
        sa.Column("pieces_jointes_json", sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"), nullable=True),
        sa.Column("commentaire_responsable", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "statut IN ('BROUILLON', 'SOUMISE', 'EN_ETUDE', 'ENTRETIEN_PLANIFIE', 'ACCEPTEE', 'REFUSEE', 'LISTE_ATTENTE')",
            name=op.f("ck_demandes_preinscription_check_statut_candidature"),
        ),
        sa.ForeignKeyConstraint(["candidat_id"], ["utilisateurs.id"], name=op.f("fk_demandes_preinscription_candidat_id_utilisateurs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["formation_id"], ["formations.id"], name=op.f("fk_demandes_preinscription_formation_id_formations"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["specialite_id"], ["specialites.id"], name=op.f("fk_demandes_preinscription_specialite_id_specialites"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_demandes_preinscription")),
    )
    op.create_index(op.f("ix_demandes_preinscription_candidat_id"), "demandes_preinscription", ["candidat_id"], unique=False)
    op.create_index(op.f("ix_demandes_preinscription_formation_id"), "demandes_preinscription", ["formation_id"], unique=False)
    op.create_index(op.f("ix_demandes_preinscription_specialite_id"), "demandes_preinscription", ["specialite_id"], unique=False)

    # 7. demandes_equivalences
    op.create_table(
        "demandes_equivalences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("candidat_id", sa.Uuid(), nullable=False),
        sa.Column("candidature_id", sa.Uuid(), nullable=False),
        sa.Column("matiere_cible_id", sa.Uuid(), nullable=False),
        sa.Column("diplome_ou_matiere_origine", sa.String(length=200), nullable=False),
        sa.Column("etablissement_origine", sa.String(length=200), nullable=False),
        sa.Column("justificatif_url", sa.String(length=500), nullable=True),
        sa.Column("statut", sa.String(length=20), nullable=False),
        sa.Column("decision_par_id", sa.Uuid(), nullable=True),
        sa.Column("commentaire_decision", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("statut IN ('EN_ATTENTE', 'APPROUVEE', 'REJETEE')", name=op.f("ck_demandes_equivalences_check_statut_equivalence")),
        sa.ForeignKeyConstraint(["candidat_id"], ["utilisateurs.id"], name=op.f("fk_demandes_equivalences_candidat_id_utilisateurs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["candidature_id"], ["demandes_preinscription.id"], name=op.f("fk_demandes_equivalences_candidature_id_demandes_preinscription"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["decision_par_id"], ["utilisateurs.id"], name=op.f("fk_demandes_equivalences_decision_par_id_utilisateurs"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["matiere_cible_id"], ["matieres.id"], name=op.f("fk_demandes_equivalences_matiere_cible_id_matieres"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_demandes_equivalences")),
    )
    op.create_index(op.f("ix_demandes_equivalences_candidat_id"), "demandes_equivalences", ["candidat_id"], unique=False)
    op.create_index(op.f("ix_demandes_equivalences_candidature_id"), "demandes_equivalences", ["candidature_id"], unique=False)
    op.create_index(op.f("ix_demandes_equivalences_matiere_cible_id"), "demandes_equivalences", ["matiere_cible_id"], unique=False)

    # 8. rendez_vous
    op.create_table(
        "rendez_vous",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("candidat_id", sa.Uuid(), nullable=False),
        sa.Column("responsable_id", sa.Uuid(), nullable=False),
        sa.Column("candidature_id", sa.Uuid(), nullable=True),
        sa.Column("date_heure", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duree_minutes", sa.SmallInteger(), nullable=False),
        sa.Column("type_rdv", sa.String(length=30), nullable=False),
        sa.Column("lieu_ou_lien", sa.String(length=300), nullable=True),
        sa.Column("statut", sa.String(length=20), nullable=False),
        sa.Column("notes_preparation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("duree_minutes > 0", name=op.f("ck_rendez_vous_check_duree_positive")),
        sa.CheckConstraint("statut IN ('PLANIFIE', 'CONFIRME', 'ANNULE', 'TERMINE')", name=op.f("ck_rendez_vous_check_statut_rdv")),
        sa.CheckConstraint("type_rdv IN ('ORIENTATION', 'ENTRETIEN_ADMISSION')", name=op.f("ck_rendez_vous_check_type_rdv")),
        sa.ForeignKeyConstraint(["candidat_id"], ["utilisateurs.id"], name=op.f("fk_rendez_vous_candidat_id_utilisateurs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["candidature_id"], ["demandes_preinscription.id"], name=op.f("fk_rendez_vous_candidature_id_demandes_preinscription"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["responsable_id"], ["utilisateurs.id"], name=op.f("fk_rendez_vous_responsable_id_utilisateurs"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rendez_vous")),
    )
    op.create_index(op.f("ix_rendez_vous_candidat_id"), "rendez_vous", ["candidat_id"], unique=False)
    op.create_index(op.f("ix_rendez_vous_candidature_id"), "rendez_vous", ["candidature_id"], unique=False)
    op.create_index(op.f("ix_rendez_vous_date_heure"), "rendez_vous", ["date_heure"], unique=False)
    op.create_index(op.f("ix_rendez_vous_responsable_id"), "rendez_vous", ["responsable_id"], unique=False)

    # 9. entretiens
    op.create_table(
        "entretiens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("rendez_vous_id", sa.Uuid(), nullable=False),
        sa.Column("evaluateur_id", sa.Uuid(), nullable=False),
        sa.Column("note_globale", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("grille_evaluation", sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"), nullable=True),
        sa.Column("avis", sa.String(length=20), nullable=False),
        sa.Column("commentaires", sa.Text(), nullable=True),
        sa.Column("date_evaluation", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("avis IN ('FAVORABLE', 'RESERVE', 'DEFAVORABLE')", name=op.f("ck_entretiens_check_avis_entretien")),
        sa.ForeignKeyConstraint(["evaluateur_id"], ["utilisateurs.id"], name=op.f("fk_entretiens_evaluateur_id_utilisateurs"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["rendez_vous_id"], ["rendez_vous.id"], name=op.f("fk_entretiens_rendez_vous_id_rendez_vous"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entretiens")),
        sa.UniqueConstraint("rendez_vous_id", name=op.f("uq_entretiens_rendez_vous_id")),
    )
    op.create_index(op.f("ix_entretiens_evaluateur_id"), "entretiens", ["evaluateur_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_entretiens_evaluateur_id"), table_name="entretiens")
    op.drop_table("entretiens")
    op.drop_index(op.f("ix_rendez_vous_responsable_id"), table_name="rendez_vous")
    op.drop_index(op.f("ix_rendez_vous_date_heure"), table_name="rendez_vous")
    op.drop_index(op.f("ix_rendez_vous_candidature_id"), table_name="rendez_vous")
    op.drop_index(op.f("ix_rendez_vous_candidat_id"), table_name="rendez_vous")
    op.drop_table("rendez_vous")
    op.drop_index(op.f("ix_demandes_equivalences_matiere_cible_id"), table_name="demandes_equivalences")
    op.drop_index(op.f("ix_demandes_equivalences_candidature_id"), table_name="demandes_equivalences")
    op.drop_index(op.f("ix_demandes_equivalences_candidat_id"), table_name="demandes_equivalences")
    op.drop_table("demandes_equivalences")
    op.drop_index(op.f("ix_demandes_preinscription_specialite_id"), table_name="demandes_preinscription")
    op.drop_index(op.f("ix_demandes_preinscription_formation_id"), table_name="demandes_preinscription")
    op.drop_index(op.f("ix_demandes_preinscription_candidat_id"), table_name="demandes_preinscription")
    op.drop_table("demandes_preinscription")
    op.drop_table("profils_academiques")
    op.drop_index("ix_messages_conversation_created", table_name="messages")
    op.drop_index(op.f("ix_messages_conversation_id"), table_name="messages")
    op.drop_table("messages")
    op.drop_index(op.f("ix_conversations_visiteur_id"), table_name="conversations")
    op.drop_index(op.f("ix_conversations_utilisateur_id"), table_name="conversations")
    op.drop_table("conversations")
    op.drop_index(op.f("ix_visiteurs_visitor_token"), table_name="visiteurs")
    op.drop_index(op.f("ix_visiteurs_utilisateur_id"), table_name="visiteurs")
    op.drop_table("visiteurs")
    op.drop_index(op.f("ix_utilisateurs_email"), table_name="utilisateurs")
    op.drop_table("utilisateurs")
