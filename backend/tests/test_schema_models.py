import unittest

from app.db import Base


class SchemaTests(unittest.TestCase):
    def test_all_business_tables_registered_on_metadata(self) -> None:
        expected_tables = {
            # Tâche 1 (SA-12)
            "formations",
            "specialites",
            "programmes_etudes",
            "matieres",
            "programme_matieres",
            "conditions_admission",
            "prerequis",
            "tarifs",
            # Tâche 2 (SA-13)
            "utilisateurs",
            "visiteurs",
            "conversations",
            "messages",
            "profils_academiques",
            "demandes_preinscription",
            "demandes_equivalences",
            "rendez_vous",
            "entretiens",
            # Tâche 3 (SA-14)
            "documents",
            "document_versions",
            "document_chunks",
            "traitements_vectorisation",
            "departements",
            "inscriptions_etudiants",
            "notes_etudiants",
            "creneaux_emploi",
        }
        self.assertTrue(expected_tables.issubset(set(Base.metadata.tables.keys())))

    def test_academic_operations_are_linked_to_existing_records(self) -> None:
        tables = Base.metadata.tables
        self.assertEqual(
            {fk.column.table.name for fk in tables["inscriptions_etudiants"].foreign_keys},
            {"utilisateurs", "programmes_etudes"},
        )
        self.assertEqual(
            {fk.column.table.name for fk in tables["notes_etudiants"].foreign_keys},
            {"inscriptions_etudiants", "programmes_etudes", "programme_matieres", "matieres"},
        )
        self.assertEqual(
            {fk.column.table.name for fk in tables["creneaux_emploi"].foreign_keys},
            {"utilisateurs", "programmes_etudes", "programme_matieres", "matieres"},
        )

    def test_sa13_foreign_keys_and_relationships(self) -> None:
        tables = Base.metadata.tables

        conv_fks = {fk.column.table.name for fk in tables["conversations"].foreign_keys}
        self.assertEqual(conv_fks, {"visiteurs", "utilisateurs"})

        candidature_fks = {fk.column.table.name for fk in tables["demandes_preinscription"].foreign_keys}
        self.assertEqual(candidature_fks, {"utilisateurs", "formations", "specialites"})

    def test_sa14_rag_document_relationships(self) -> None:
        tables = Base.metadata.tables

        # Documents FKs
        doc_fks = {fk.column.table.name for fk in tables["documents"].foreign_keys}
        self.assertEqual(doc_fks, {"utilisateurs", "formations", "specialites"})

        # Document versions FKs
        version_fks = {fk.column.table.name for fk in tables["document_versions"].foreign_keys}
        self.assertEqual(version_fks, {"documents", "utilisateurs"})

        # Document chunks FKs
        chunk_fks = {fk.column.table.name for fk in tables["document_chunks"].foreign_keys}
        self.assertEqual(chunk_fks, {"documents", "document_versions"})

        # Traitements FKs
        traitement_fks = {fk.column.table.name for fk in tables["traitements_vectorisation"].foreign_keys}
        self.assertEqual(traitement_fks, {"documents", "document_versions"})


if __name__ == "__main__":
    unittest.main()
