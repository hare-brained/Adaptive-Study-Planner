from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS curriculum_subtopics (
        subtopic_id INTEGER PRIMARY KEY AUTOINCREMENT,

        curriculum_topic_id INTEGER NOT NULL,

        subtopic_name TEXT NOT NULL,

        difficulty INTEGER DEFAULT 3
            CHECK(difficulty BETWEEN 1 AND 5),

        estimated_duration_minutes INTEGER DEFAULT 30,

        FOREIGN KEY (curriculum_topic_id)
            REFERENCES curriculum_topics(curriculum_topic_id)
    )
""")

connection.commit()
connection.close()

print("Curriculum subtopics table created successfully!")