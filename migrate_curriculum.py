from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# Check existing columns
cursor.execute("PRAGMA table_info(curriculum_subjects)")

existing_columns = [
    column[1] for column in cursor.fetchall()
]

new_columns = {
    "course_category": "TEXT DEFAULT 'Program Core'",
    "credits": "REAL DEFAULT 0",
    "is_elective": "INTEGER DEFAULT 0 CHECK(is_elective IN (0, 1))",
    "elective_group": "TEXT"
}

for column_name, column_definition in new_columns.items():

    if column_name not in existing_columns:

        cursor.execute(
            f"""
            ALTER TABLE curriculum_subjects
            ADD COLUMN {column_name} {column_definition}
            """
        )

        print(f"Added column: {column_name}")

    else:
        print(f"Already exists: {column_name}")

connection.commit()
connection.close()

print("\nCurriculum migration completed!")