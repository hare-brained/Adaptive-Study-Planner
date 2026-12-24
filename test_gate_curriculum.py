import sqlite3
import unittest
from pathlib import Path

from database.gate_curriculum import GATE_PAPERS, initialize_gate_curriculum


class GateCurriculumTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        schema_path = Path(__file__).parent / "database" / "schema.sql"
        self.connection.executescript(schema_path.read_text(encoding="utf-8"))
        initialize_gate_curriculum(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_paper_catalog_and_cs_curriculum_are_paper_specific(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM gate_papers")
        self.assertEqual(cursor.fetchone()[0], len(GATE_PAPERS))

        cursor.execute("""
            SELECT COUNT(*)
            FROM curriculum_subjects cs
            JOIN gate_papers gp
              ON gp.curriculum_scheme_id = cs.scheme_id
            WHERE gp.paper_code = 'CS'
        """)
        self.assertEqual(cursor.fetchone()[0], 11)

        cursor.execute("""
            SELECT COUNT(*)
            FROM curriculum_subjects cs
            JOIN gate_papers gp
              ON gp.curriculum_scheme_id = cs.scheme_id
            WHERE gp.paper_code = 'DA'
        """)
        self.assertEqual(cursor.fetchone()[0], 0)

        cursor.execute("""
            SELECT COUNT(*)
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
              ON cs.curriculum_subject_id = ct.curriculum_subject_id
            JOIN gate_papers gp
              ON gp.curriculum_scheme_id = cs.scheme_id
            WHERE gp.paper_code = 'CS'
        """)
        self.assertGreaterEqual(cursor.fetchone()[0], 50)

    def test_seed_is_idempotent(self):
        cursor = self.connection.cursor()
        before = cursor.execute("""
            SELECT COUNT(*)
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
              ON cs.curriculum_subject_id = ct.curriculum_subject_id
            JOIN gate_papers gp
              ON gp.curriculum_scheme_id = cs.scheme_id
            WHERE gp.paper_code = 'CS'
        """).fetchone()[0]

        initialize_gate_curriculum(self.connection)
        after = cursor.execute("""
            SELECT COUNT(*)
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
              ON cs.curriculum_subject_id = ct.curriculum_subject_id
            JOIN gate_papers gp
              ON gp.curriculum_scheme_id = cs.scheme_id
            WHERE gp.paper_code = 'CS'
        """).fetchone()[0]
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
