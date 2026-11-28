import unittest

from app.db import Base


class SchemaTests(unittest.TestCase):
    def test_all_17_business_tables_registered_on_metadata(self) -> None:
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
        }
        self.assertTrue(expected_tables.issubset(set(Base.metadata.tables.keys())))

    def test_sa13_foreign_keys_and_relationships(self) -> None:
        tables = Base.metadata.tables

        # Test conversations FKs
        conv_fks = {fk.column.table.name for fk in tables["conversations"].foreign_keys}
        self.assertEqual(conv_fks, {"visiteurs", "utilisateurs"})

        # Test messages FKs
        msg_fks = {fk.column.table.name for fk in tables["messages"].foreign_keys}
        self.assertEqual(msg_fks, {"conversations"})

        # Test admissions FKs (link with SA-12 formations and specialites)
        candidature_fks = {fk.column.table.name for fk in tables["demandes_preinscription"].foreign_keys}
        self.assertEqual(candidature_fks, {"utilisateurs", "formations", "specialites"})

        # Test equivalences FKs (link with SA-12 matieres)
        equiv_fks = {fk.column.table.name for fk in tables["demandes_equivalences"].foreign_keys}
        self.assertEqual(equiv_fks, {"utilisateurs", "demandes_preinscription", "matieres"})

        # Test entretiens FKs (link with rendez-vous and evaluateur user)
        entretien_fks = {fk.column.table.name for fk in tables["entretiens"].foreign_keys}
        self.assertEqual(entretien_fks, {"rendez_vous", "utilisateurs"})


if __name__ == "__main__":
    unittest.main()
