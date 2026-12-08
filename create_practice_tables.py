from database.db import get_connection


def create_practice_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS practice_problems (
            problem_id INTEGER PRIMARY KEY AUTOINCREMENT,
            curriculum_topic_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            problem_text TEXT NOT NULL,
            answer_type TEXT NOT NULL DEFAULT 'TEXT'
                CHECK(answer_type IN ('TEXT', 'NUMERIC')),
            expected_answer TEXT NOT NULL,
            tolerance REAL DEFAULT 0,
            solution TEXT,
            explanation TEXT,
            difficulty INTEGER DEFAULT 3
                CHECK(difficulty BETWEEN 1 AND 5),
            marks REAL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (curriculum_topic_id)
                REFERENCES curriculum_topics(curriculum_topic_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS practice_attempts (
            attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            problem_id INTEGER NOT NULL,
            submitted_answer TEXT NOT NULL,
            is_correct INTEGER NOT NULL
                CHECK(is_correct IN (0, 1)),
            marks_obtained REAL DEFAULT 0,
            attempt_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (student_id)
                REFERENCES students(student_id),

            FOREIGN KEY (problem_id)
                REFERENCES practice_problems(problem_id)
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_practice_topic
        ON practice_problems(curriculum_topic_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_practice_student
        ON practice_attempts(student_id)
    """)

    connection.commit()
    connection.close()

    print("Practice problem tables created successfully!")


if __name__ == "__main__":
    create_practice_tables()