from database.db import get_connection

connection = get_connection()

try:
    cursor = connection.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS quiz_questions (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL
                CHECK(correct_option IN ('A', 'B', 'C', 'D')),
            explanation TEXT,
            FOREIGN KEY (topic_id) REFERENCES topics(topic_id)
        );

        CREATE TABLE IF NOT EXISTS quiz_attempts (
            quiz_attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            topic_id INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            correct_answers INTEGER NOT NULL,
            accuracy REAL NOT NULL,
            attempt_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(student_id),
            FOREIGN KEY (topic_id) REFERENCES topics(topic_id)
        );

        CREATE TABLE IF NOT EXISTS quiz_responses (
            response_id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            selected_option TEXT NOT NULL,
            is_correct INTEGER NOT NULL,
            FOREIGN KEY (quiz_attempt_id)
                REFERENCES quiz_attempts(quiz_attempt_id),
            FOREIGN KEY (question_id)
                REFERENCES quiz_questions(question_id)
        );
    """)

    connection.commit()

    print("Quiz database tables created successfully!")

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name LIKE 'quiz_%'
    """)

    print("\nCreated tables:")

    for table in cursor.fetchall():
        print(table[0])

finally:
    connection.close()