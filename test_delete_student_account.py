import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import app as application


class DeleteStudentAccountTests(unittest.TestCase):
    def setUp(self):
        self.database_file = tempfile.NamedTemporaryFile(delete=False)
        self.database_file.close()
        self.database_path = self.database_file.name
        self.create_database()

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

    def tearDown(self):
        os.unlink(self.database_path)

    def get_connection(self):
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def query_scalar(self, query):
        connection = self.get_connection()
        try:
            return connection.execute(query).fetchone()[0]
        finally:
            connection.close()

    def create_database(self):
        connection = sqlite3.connect(self.database_path)
        connection.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE students (
                student_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL
            );
            CREATE TABLE subjects (
                subject_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                subject_name TEXT NOT NULL
            );
            CREATE TABLE topics (
                topic_id INTEGER PRIMARY KEY,
                subject_id INTEGER NOT NULL REFERENCES subjects(subject_id),
                topic_name TEXT NOT NULL
            );
            CREATE TABLE assessments (
                assessment_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                topic_id INTEGER NOT NULL REFERENCES topics(topic_id)
            );
            CREATE TABLE predictions (
                prediction_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                topic_id INTEGER NOT NULL REFERENCES topics(topic_id)
            );
            CREATE TABLE study_sessions (
                session_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                topic_id INTEGER NOT NULL REFERENCES topics(topic_id)
            );
            CREATE TABLE quiz_questions (
                question_id INTEGER PRIMARY KEY,
                topic_id INTEGER NOT NULL REFERENCES topics(topic_id)
            );
            CREATE TABLE quiz_attempts (
                quiz_attempt_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                topic_id INTEGER NOT NULL REFERENCES topics(topic_id)
            );
            CREATE TABLE quiz_responses (
                response_id INTEGER PRIMARY KEY,
                quiz_attempt_id INTEGER NOT NULL
                    REFERENCES quiz_attempts(quiz_attempt_id),
                question_id INTEGER NOT NULL REFERENCES quiz_questions(question_id)
            );
            CREATE TABLE practice_problems (
                problem_id INTEGER PRIMARY KEY,
                problem_text TEXT NOT NULL
            );
            CREATE TABLE practice_attempts (
                practice_attempt_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                problem_id INTEGER NOT NULL REFERENCES practice_problems(problem_id)
            );
            CREATE TABLE rescheduling_history (
                history_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                session_id INTEGER NOT NULL REFERENCES study_sessions(session_id)
            );
            CREATE TABLE student_availability (
                availability_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id)
            );
            CREATE TABLE student_study_preferences (
                preference_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id)
            );
            CREATE TABLE password_reset_tokens (
                token_hash TEXT PRIMARY KEY,
                account_role TEXT NOT NULL,
                account_id INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                used_at INTEGER
            );

            INSERT INTO students VALUES (1, 'Student One', 'one@example.test');
            INSERT INTO students VALUES (2, 'Student Two', 'two@example.test');
            INSERT INTO password_reset_tokens
                VALUES ('student-one-token', 'student', 1, 100, 200, NULL);
            INSERT INTO password_reset_tokens
                VALUES ('student-two-token', 'student', 2, 100, 200, NULL);
            INSERT INTO subjects VALUES (11, 1, 'Subject One');
            INSERT INTO subjects VALUES (22, 2, 'Subject Two');
            INSERT INTO topics VALUES (111, 11, 'Topic One');
            INSERT INTO topics VALUES (222, 22, 'Topic Two');
            INSERT INTO assessments VALUES (1, 1, 111);
            INSERT INTO assessments VALUES (2, 2, 222);
            INSERT INTO predictions VALUES (1, 1, 111);
            INSERT INTO predictions VALUES (2, 2, 222);
            INSERT INTO study_sessions VALUES (1, 1, 111);
            INSERT INTO study_sessions VALUES (2, 2, 222);
            INSERT INTO quiz_questions VALUES (1, 111);
            INSERT INTO quiz_questions VALUES (2, 222);
            INSERT INTO quiz_attempts VALUES (1, 1, 111);
            INSERT INTO quiz_attempts VALUES (2, 2, 222);
            INSERT INTO quiz_responses VALUES (1, 1, 1);
            INSERT INTO quiz_responses VALUES (2, 2, 2);
            INSERT INTO practice_problems VALUES (1, 'Shared practice resource');
            INSERT INTO practice_attempts VALUES (1, 1, 1);
            INSERT INTO practice_attempts VALUES (2, 2, 1);
            INSERT INTO rescheduling_history VALUES (1, 1, 1);
            INSERT INTO rescheduling_history VALUES (2, 2, 2);
            INSERT INTO student_availability VALUES (1, 1);
            INSERT INTO student_availability VALUES (2, 2);
            INSERT INTO student_study_preferences VALUES (1, 1);
            INSERT INTO student_study_preferences VALUES (2, 2);
        """)
        connection.commit()
        connection.close()

    def sign_in_as(self, student_id):
        with self.client.session_transaction() as browser_session:
            browser_session["role"] = "student"
            browser_session["student_id"] = student_id

    def test_confirmation_page_does_not_delete_account(self):
        self.sign_in_as(1)

        response = self.client.get("/student/1/delete-account")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Yes, permanently delete my account", response.data)
        self.assertEqual(
            self.query_scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = 1"
            ),
            1
        )

    def test_student_cannot_delete_another_account(self):
        self.sign_in_as(1)

        response = self.client.get("/student/2/delete-account")

        self.assertEqual(response.status_code, 403)

    def test_post_requires_explicit_confirmation(self):
        self.sign_in_as(1)

        response = self.client.post("/student/1/delete-account")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            self.query_scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = 1"
            ),
            1
        )

    def test_confirmed_deletion_removes_only_student_data(self):
        self.sign_in_as(1)

        response = self.client.post(
            "/student/1/delete-account",
            data={"confirm_delete": "yes"}
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/login"))
        login_response = self.client.get(response.location)
        self.assertEqual(login_response.status_code, 200)
        self.assertIn(
            b"Your account and personal study data have been deleted.",
            login_response.data
        )
        self.assertEqual(
            self.query_scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = 1"
            ),
            0
        )
        self.assertEqual(
            self.query_scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = 2"
            ),
            1
        )
        self.assertEqual(
            self.query_scalar("SELECT COUNT(*) FROM practice_problems"),
            1
        )
        for table in (
            "subjects",
            "topics",
            "assessments",
            "predictions",
            "study_sessions",
            "quiz_questions",
            "quiz_attempts",
            "quiz_responses",
            "practice_attempts",
            "rescheduling_history",
            "student_availability",
            "student_study_preferences",
            "password_reset_tokens"
        ):
            self.assertEqual(
                self.query_scalar(f"SELECT COUNT(*) FROM {table}"),
                1,
                table
            )

        with self.client.session_transaction() as browser_session:
            self.assertNotIn("student_id", browser_session)

    def test_failed_deletion_rolls_back_all_changes(self):
        connection = self.get_connection()
        connection.execute("""
            CREATE TRIGGER prevent_subject_deletion
            BEFORE DELETE ON subjects
            BEGIN
                SELECT RAISE(ABORT, 'Deletion blocked for test');
            END
        """)
        connection.commit()
        connection.close()

        self.sign_in_as(1)

        with self.assertRaises(sqlite3.IntegrityError):
            self.client.post(
                "/student/1/delete-account",
                data={"confirm_delete": "yes"}
            )

        self.assertEqual(
            self.query_scalar(
                "SELECT COUNT(*) FROM students WHERE student_id = 1"
            ),
            1
        )
        self.assertEqual(
            self.query_scalar("SELECT COUNT(*) FROM assessments"),
            2
        )
        self.assertEqual(
            self.query_scalar("SELECT COUNT(*) FROM password_reset_tokens"),
            2
        )


if __name__ == "__main__":
    unittest.main()
