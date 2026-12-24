import sqlite3
import unittest
from pathlib import Path

import joblib

from database.gate_curriculum import initialize_gate_curriculum
from ml_engine.feature_extraction import extract_features


class GateLearningGapFeatureTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        schema_path = Path(__file__).parent / "database" / "schema.sql"
        self.connection.executescript(schema_path.read_text(encoding="utf-8"))
        initialize_gate_curriculum(self.connection)
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO students (name, email, password_hash) VALUES (?, ?, ?)",
            ("Test Student", "features@example.invalid", "not-used")
        )
        self.student_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO subjects (student_id, subject_name) VALUES (?, ?)",
            (self.student_id, "Operating Systems")
        )
        subject_id = cursor.lastrowid
        cursor.execute("""
            INSERT INTO topics (subject_id, topic_name, difficulty)
            VALUES (?, ?, ?)
        """, (subject_id, "Virtual Memory", 5))
        self.topic_id = cursor.lastrowid
        cursor.execute("""
            INSERT INTO assessments (student_id, topic_id, score, total_marks)
            VALUES (?, ?, ?, ?)
        """, (self.student_id, self.topic_id, 3, 5))
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_optional_features_are_imputed_by_the_logistic_pipeline(self):
        features, missing = extract_features(
            self.connection,
            self.student_id,
            self.topic_id
        )
        self.assertIsNotNone(features)
        self.assertIn("days_to_exam", missing)
        self.assertIn("average_response_time", missing)
        self.assertIn("quiz_accuracy", missing)
        self.assertIn("study_completion_rate", missing)

        model = joblib.load(
            Path(__file__).parent / "ml_engine" / "logistic_regression_model.pkl"
        )
        probability = model.predict_proba(features)[0][1]
        self.assertTrue(0 <= probability <= 1)


if __name__ == "__main__":
    unittest.main()
