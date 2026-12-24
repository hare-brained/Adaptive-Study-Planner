import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import app as application
from database.gate_curriculum import initialize_gate_curriculum


class AdminDeleteStudentTests(unittest.TestCase):
    def setUp(self):
        database_file = tempfile.NamedTemporaryFile(delete=False)
        database_file.close()
        self.database_path = database_file.name
        self._create_database()

        self.client = application.app.test_client()
        original_testing = application.app.config.get("TESTING", False)
        application.app.config["TESTING"] = True
        self.addCleanup(
            application.app.config.__setitem__,
            "TESTING",
            original_testing
        )
        self.connection_patch = patch(
            "app.get_connection",
            side_effect=self.get_connection
        )
        self.connection_patch.start()
        self.addCleanup(self.connection_patch.stop)
        self.addCleanup(self._remove_database)

    def _remove_database(self):
        if os.path.exists(self.database_path):
            os.unlink(self.database_path)

    def get_connection(self):
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _create_database(self):
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        schema_path = Path(__file__).parent / "database" / "schema.sql"
        connection.executescript(schema_path.read_text(encoding="utf-8"))
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO admins (name, email, password_hash)
            VALUES ('Admin', 'admin@example.test', ?)
        """, (generate_password_hash("AdminPass123"),))
        paper_id = cursor.execute(
            "SELECT paper_id FROM gate_papers WHERE paper_code = 'CS'"
        ).fetchone()[0]
        cursor.execute("""
            SELECT cs.curriculum_subject_id, ct.curriculum_topic_id
            FROM curriculum_subjects cs
            JOIN curriculum_topics ct
              ON ct.curriculum_subject_id = cs.curriculum_subject_id
            JOIN gate_papers gp ON gp.curriculum_scheme_id = cs.scheme_id
            WHERE gp.paper_id = ?
            ORDER BY cs.curriculum_subject_id, ct.curriculum_topic_id
            LIMIT 1
        """, (paper_id,))
        curriculum_subject_id, curriculum_topic_id = cursor.fetchone()
        cursor.execute("""
            INSERT INTO practice_problems (
                curriculum_topic_id, title, problem_text, expected_answer
            )
            VALUES (?, 'Shared problem', 'Shared prompt', 'answer')
        """, (curriculum_topic_id,))
        self.problem_id = cursor.lastrowid
        cursor.execute("""
            INSERT INTO learning_materials (
                curriculum_topic_id, title, material_type
            )
            VALUES (?, 'Shared material', 'NOTES')
        """, (curriculum_topic_id,))
        self.material_id = cursor.lastrowid

        self.student_ids = []
        for index in (1, 2):
            email = "student{}@example.test".format(index)
            cursor.execute("""
                INSERT INTO students (name, email, password_hash)
                VALUES (?, ?, ?)
            """, (
                "Student {}".format(index),
                email,
                generate_password_hash("StudentPass123")
            ))
            student_id = cursor.lastrowid
            self.student_ids.append(student_id)
            cursor.execute("""
                INSERT INTO student_gate_profiles (
                    student_id, paper_id, target_exam_year, daily_study_hours,
                    preferred_study_time, preparation_level
                )
                VALUES (?, ?, 2027, 3, 'Evening', 'Intermediate')
            """, (student_id, paper_id))
            cursor.execute("""
                INSERT INTO student_preferred_days (student_id, day_of_week)
                VALUES (?, 'Monday')
            """, (student_id,))
            cursor.execute("""
                INSERT INTO student_study_preferences (student_id)
                VALUES (?)
            """, (student_id,))
            cursor.execute("""
                INSERT INTO student_availability (
                    student_id, day_of_week, start_time, end_time
                )
                VALUES (?, 'Monday', '17:00', '21:00')
            """, (student_id,))
            cursor.execute("""
                INSERT INTO subjects (
                    student_id, subject_name, curriculum_subject_id
                )
                VALUES (?, 'Computer Science', ?)
            """, (student_id, curriculum_subject_id))
            subject_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO topics (
                    subject_id, topic_name, curriculum_topic_id
                )
                VALUES (?, 'Student Topic', ?)
            """, (subject_id, curriculum_topic_id))
            topic_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO quiz_questions (
                    topic_id, question_text, option_a, option_b, option_c,
                    option_d, correct_option
                )
                VALUES (?, 'Question', 'A', 'B', 'C', 'D', 'A')
            """, (topic_id,))
            question_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO quiz_attempts (
                    student_id, topic_id, total_questions, correct_answers,
                    accuracy
                )
                VALUES (?, ?, 1, 1, 1)
            """, (student_id, topic_id))
            attempt_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO quiz_responses (
                    quiz_attempt_id, question_id, selected_option, is_correct
                )
                VALUES (?, ?, 'A', 1)
            """, (attempt_id, question_id))
            cursor.execute("""
                INSERT INTO assessments (student_id, topic_id, score, total_marks)
                VALUES (?, ?, 1, 1)
            """, (student_id, topic_id))
            cursor.execute("""
                INSERT INTO predictions (
                    student_id, topic_id, risk_probability, priority_score
                )
                VALUES (?, ?, 0.1, 0.2)
            """, (student_id, topic_id))
            cursor.execute("""
                INSERT INTO study_sessions (
                    student_id, topic_id, scheduled_date, status
                )
                VALUES (?, ?, '2027-01-01', 'Completed')
            """, (student_id, topic_id))
            session_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO rescheduling_history (
                    session_id, student_id, reason
                )
                VALUES (?, ?, 'Test')
            """, (session_id, student_id))
            cursor.execute("""
                INSERT INTO practice_attempts (
                    student_id, problem_id, submitted_answer, is_correct
                )
                VALUES (?, ?, 'answer', 1)
            """, (student_id, self.problem_id))
            cursor.execute("""
                INSERT INTO password_reset_tokens (
                    token_hash, account_role, account_id, created_at, expires_at
                )
                VALUES (?, 'student', ?, 100, 200)
            """, ("student-token-{}".format(index), student_id))

        connection.commit()
        connection.close()

    def sign_in_as_admin(self):
        with self.client.session_transaction() as browser_session:
            browser_session["role"] = "admin"
            browser_session["admin_id"] = 1

    def sign_in_as_student(self, student_id):
        with self.client.session_transaction() as browser_session:
            browser_session["role"] = "student"
            browser_session["student_id"] = student_id

    def csrf_token(self):
        response = self.client.get("/students")
        self.assertEqual(response.status_code, 200)
        match = re.search(
            br'name="csrf_token" value="([^"]+)"',
            response.data
        )
        self.assertIsNotNone(match)
        return match.group(1).decode("ascii")

    def scalar(self, query, parameters=()):
        connection = self.get_connection()
        try:
            return connection.execute(query, parameters).fetchone()[0]
        finally:
            connection.close()

    def test_admin_can_view_students_and_modal_confirmation_details(self):
        self.sign_in_as_admin()
        dashboard = self.client.get("/admin/dashboard")
        response = self.client.get("/students")

        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b"Delete Student", dashboard.data)
        self.assertEqual(response.status_code, 200)
        for text in (
            b"Search students",
            b"Registered",
            b"Delete",
            b"Are you sure you want to permanently delete this student and all associated data? This action cannot be undone.",
            b"Student Name:",
            b"Student Email:",
            b"Selected GATE Paper:",
            b"Cancel",
            b"Permanently Delete",
            b"Student 1",
            b"student1@example.test",
            b"CS",
            b'id="delete-modal" class="modal-backdrop" hidden',
            b'id="cancel-delete" class="cancel-delete" type="button"',
        ):
            self.assertIn(text, response.data)

    def test_cancel_or_missing_confirmation_does_not_delete(self):
        self.sign_in_as_admin()
        token = self.csrf_token()
        response = self.client.post(
            "/admin/students/{}/delete".format(self.student_ids[0]),
            data={"csrf_token": token}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            self.scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = ?",
                (self.student_ids[0],)
            ),
            1
        )

    def test_admin_deletion_removes_only_student_owned_records(self):
        self.sign_in_as_admin()
        token = self.csrf_token()
        target_id, other_id = self.student_ids
        response = self.client.post(
            "/admin/students/{}/delete".format(target_id),
            data={"csrf_token": token, "confirm_delete": "yes"},
            follow_redirects=True
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Student and associated personal data deleted.", response.data)
        self.assertIn(b"Total Registered Students", response.data)
        self.assertIn(b">1<", response.data)
        self.assertNotIn(b"student1@example.test", response.data)
        self.assertIn(b"student2@example.test", response.data)

        for table in (
            "student_gate_profiles",
            "student_preferred_days",
            "student_study_preferences",
            "student_availability",
            "subjects",
            "topics",
            "quiz_questions",
            "quiz_attempts",
            "quiz_responses",
            "assessments",
            "predictions",
            "study_sessions",
            "rescheduling_history",
            "practice_attempts",
        ):
            if table in ("topics", "quiz_questions", "quiz_responses"):
                record_count = self._student_topic_record_count(table, target_id)
            else:
                record_count = self.scalar(
                    "SELECT COUNT(*) FROM {} WHERE student_id = ?".format(table),
                    (target_id,)
                )
            self.assertEqual(
                record_count,
                0,
                table
            )
            if table in ("topics", "quiz_questions", "quiz_responses"):
                other_record_count = self._student_topic_record_count(
                    table,
                    other_id
                )
            else:
                other_record_count = self.scalar(
                    "SELECT COUNT(*) FROM {} WHERE student_id = ?".format(table),
                    (other_id,)
                )
            self.assertEqual(other_record_count, 1, table)

        self.assertEqual(
            self.scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = ?",
                (target_id,)
            ),
            0
        )
        self.assertEqual(
            self.scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = ?",
                (other_id,)
            ),
            1
        )
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM admins"), 1)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM curriculum_topics"), 72)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM quiz_questions"), 1)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM learning_materials"), 1)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM practice_problems"), 1)
        self.assertEqual(
            self.scalar("SELECT COUNT(*) FROM password_reset_tokens"),
            1
        )

    def _student_topic_record_count(self, table, student_id):
        connection = self.get_connection()
        try:
            if table == "topics":
                query = """
                    SELECT COUNT(*) FROM topics t
                    JOIN subjects s ON s.subject_id = t.subject_id
                    WHERE s.student_id = ?
                """
            elif table == "quiz_questions":
                query = """
                    SELECT COUNT(*) FROM quiz_questions q
                    JOIN topics t ON t.topic_id = q.topic_id
                    JOIN subjects s ON s.subject_id = t.subject_id
                    WHERE s.student_id = ?
                """
            else:
                query = """
                    SELECT COUNT(*) FROM quiz_responses qr
                    JOIN quiz_attempts qa
                      ON qa.quiz_attempt_id = qr.quiz_attempt_id
                    WHERE qa.student_id = ?
                """
            return connection.execute(query, (student_id,)).fetchone()[0]
        finally:
            connection.close()

    def test_deleted_student_cannot_log_in_and_admin_account_remains(self):
        self.sign_in_as_admin()
        token = self.csrf_token()
        target_id = self.student_ids[0]
        self.client.post(
            "/admin/students/{}/delete".format(target_id),
            data={"csrf_token": token, "confirm_delete": "yes"}
        )
        response = self.client.post(
            "/login",
            data={
                "email": "student1@example.test",
                "password": "StudentPass123"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid email address or password.", response.data)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM admins"), 1)
        with self.client.session_transaction() as browser_session:
            self.assertNotIn("student_id", browser_session)

    def test_students_cannot_access_admin_delete_endpoint(self):
        self.sign_in_as_student(self.student_ids[1])
        response = self.client.post(
            "/admin/students/{}/delete".format(self.student_ids[0]),
            data={"confirm_delete": "yes", "csrf_token": "not-a-token"}
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/login"))
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM students"), 2)

    def test_invalid_csrf_token_is_rejected(self):
        self.sign_in_as_admin()
        response = self.client.post(
            "/admin/students/{}/delete".format(self.student_ids[0]),
            data={"confirm_delete": "yes", "csrf_token": "invalid"}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM students"), 2)

    def test_database_failure_rolls_back_every_deletion(self):
        connection = self.get_connection()
        connection.execute("""
            CREATE TRIGGER prevent_student_topic_deletion
            BEFORE DELETE ON topics
            BEGIN
                SELECT RAISE(ABORT, 'Deletion blocked for test');
            END
        """)
        connection.commit()
        connection.close()

        self.sign_in_as_admin()
        token = self.csrf_token()
        response = self.client.post(
            "/admin/students/{}/delete".format(self.student_ids[0]),
            data={"csrf_token": token, "confirm_delete": "yes"},
            follow_redirects=True
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Student could not be deleted. No changes were saved.", response.data)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM students"), 2)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM assessments"), 2)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM password_reset_tokens"), 2)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM quiz_responses"), 2)


if __name__ == "__main__":
    unittest.main()
