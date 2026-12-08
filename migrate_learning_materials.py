from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

try:
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_materials (

            material_id INTEGER PRIMARY KEY AUTOINCREMENT,

            curriculum_topic_id INTEGER NOT NULL,

            title TEXT NOT NULL,

            material_type TEXT NOT NULL
                CHECK(material_type IN (
                    'PDF',
                    'PPT',
                    'VIDEO',
                    'NOTES',
                    'QUESTION',
                    'PRACTICE',
                    'REFERENCE',
                    'OTHER'
                )),

            description TEXT,

            file_path TEXT,

            external_url TEXT,

            content_text TEXT,

            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (curriculum_topic_id)
                REFERENCES curriculum_topics(curriculum_topic_id)
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_learning_materials_topic
        ON learning_materials(curriculum_topic_id)
    """)

    connection.commit()

    print("Learning materials table created successfully!")

    cursor.execute("PRAGMA table_info(learning_materials)")

    print("\nTable structure:")

    for column in cursor.fetchall():
        print(column[1], "-", column[2])

except Exception as error:
    connection.rollback()
    print("Migration failed:", error)

finally:
    connection.close()