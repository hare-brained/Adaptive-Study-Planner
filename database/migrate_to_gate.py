"""Back up the active SQLite DB and remove legacy preparation records."""

import os
import sqlite3
from pathlib import Path

from database.db import BASE_DIR, DATABASE_PATH
from database.gate_curriculum import initialize_gate_curriculum


BACKUP_PATH = os.path.join(
    BASE_DIR,
    "database",
    "study_planner_pre_gate_backup.db"
)


def migrate_to_gate(database_path=DATABASE_PATH, backup_path=BACKUP_PATH):
    if not os.path.isfile(database_path):
        raise FileNotFoundError("The active study planner database was not found.")
    if os.path.exists(backup_path):
        raise FileExistsError(
            "Refusing to overwrite the pre-GATE backup: {}".format(backup_path)
        )

    Path(backup_path).parent.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(database_path)
    backup = sqlite3.connect(backup_path)
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()

    connection = sqlite3.connect(database_path)
    try:
        connection.execute("PRAGMA foreign_keys = OFF")
        cursor = connection.cursor()
        initialize_gate_curriculum(connection)

        cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        tables = {row[0] for row in cursor.fetchall()}

        # Clear dependent work and student allocations before removing the old
        # central curriculum. Account credentials and admin records are kept.
        deletions = (
            ("quiz_responses", "DELETE FROM quiz_responses"),
            ("quiz_attempts", "DELETE FROM quiz_attempts"),
            ("quiz_questions", "DELETE FROM quiz_questions"),
            ("assessments", "DELETE FROM assessments"),
            ("predictions", "DELETE FROM predictions"),
            ("practice_attempts", "DELETE FROM practice_attempts"),
            ("rescheduling_history", "DELETE FROM rescheduling_history"),
            ("study_sessions", "DELETE FROM study_sessions"),
            ("practice_problems", "DELETE FROM practice_problems"),
            ("learning_materials", "DELETE FROM learning_materials"),
            ("topics", "DELETE FROM topics"),
            ("subjects", "DELETE FROM subjects"),
            ("student_preferred_days", "DELETE FROM student_preferred_days"),
            ("student_availability", "DELETE FROM student_availability"),
            ("student_study_preferences", "DELETE FROM student_study_preferences"),
            ("student_gate_profiles", "DELETE FROM student_gate_profiles"),
            ("password_reset_tokens", "DELETE FROM password_reset_tokens"),
        )
        for table, statement in deletions:
            if table in tables:
                cursor.execute(statement)

        cursor.execute("""
            DELETE FROM curriculum_subtopics
            WHERE curriculum_topic_id IN (
                SELECT ct.curriculum_topic_id
                FROM curriculum_topics ct
                JOIN curriculum_subjects cs
                  ON cs.curriculum_subject_id = ct.curriculum_subject_id
                WHERE cs.scheme_id NOT IN (
                    SELECT curriculum_scheme_id FROM gate_papers
                )
            )
        """)
        cursor.execute("""
            DELETE FROM curriculum_topics
            WHERE curriculum_subject_id IN (
                SELECT curriculum_subject_id
                FROM curriculum_subjects
                WHERE scheme_id NOT IN (
                    SELECT curriculum_scheme_id FROM gate_papers
                )
            )
        """)
        cursor.execute("""
            DELETE FROM curriculum_subjects
            WHERE scheme_id NOT IN (
                SELECT curriculum_scheme_id FROM gate_papers
            )
        """)
        cursor.execute("""
            DELETE FROM curriculum_schemes
            WHERE scheme_id NOT IN (
                SELECT curriculum_scheme_id FROM gate_papers
            )
        """)
        cursor.execute("""
            DELETE FROM departments
            WHERE department_code != 'GATE'
        """)
        student_columns = {
            row[1] for row in cursor.execute("PRAGMA table_info(students)")
        }
        legacy_columns = [
            column for column in (
                "branch", "semester", "scheme_id", "department_id"
            )
            if column in student_columns
        ]
        if legacy_columns:
            cursor.execute(
                "UPDATE students SET " + ", ".join(
                    "{} = NULL".format(column) for column in legacy_columns
                )
            )
        connection.commit()
        result = initialize_gate_curriculum(connection)
        return {
            "backup_path": backup_path,
            "preserved_students": cursor.execute(
                "SELECT COUNT(*) FROM students"
            ).fetchone()[0],
            "preserved_admins": cursor.execute(
                "SELECT COUNT(*) FROM admins"
            ).fetchone()[0] if "admins" in tables else 0,
            "papers": result["papers"],
            "subjects": cursor.execute(
                "SELECT COUNT(*) FROM curriculum_subjects"
            ).fetchone()[0],
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    print(migrate_to_gate())
