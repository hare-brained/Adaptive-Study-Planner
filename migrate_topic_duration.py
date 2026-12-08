from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("PRAGMA table_info(curriculum_topics)")

existing_columns = [
    column[1] for column in cursor.fetchall()
]

if "estimated_duration_minutes" not in existing_columns:

    cursor.execute("""
        ALTER TABLE curriculum_topics
        ADD COLUMN estimated_duration_minutes INTEGER DEFAULT 60
    """)

    print("Added estimated_duration_minutes successfully!")

else:
    print("estimated_duration_minutes already exists.")

connection.commit()

cursor.execute("PRAGMA table_info(curriculum_topics)")

print("\nUPDATED CURRICULUM TOPICS TABLE")

for column in cursor.fetchall():
    print(column[1], "-", column[2])

connection.close()

print("\nMigration completed!")