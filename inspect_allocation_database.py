from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

tables_to_check = [
    "students",
    "subjects",
    "topics",
    "curriculum_schemes",
    "departments",
    "curriculum_subjects",
    "curriculum_topics",
    "curriculum_subtopics"
]

try:
    print("\n========== DATABASE STRUCTURE INSPECTION ==========\n")

    for table in tables_to_check:

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name = ?
        """, (table,))

        if not cursor.fetchone():
            print(f"\n{table}: TABLE NOT FOUND")
            continue

        print(f"\n--- {table.upper()} ---")

        cursor.execute(f"PRAGMA table_info({table})")

        columns = cursor.fetchall()

        for column in columns:
            print(
                f"Column: {column[1]:<30} "
                f"Type: {column[2]:<15} "
                f"Not Null: {column[3]} "
                f"Primary Key: {column[5]}"
            )

    print("\n========== EXISTING RECORD COUNTS ==========\n")

    for table in tables_to_check:

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name = ?
        """, (table,))

        if cursor.fetchone():
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            print(f"{table:<25}: {cursor.fetchone()[0]}")

    print("\n========== STUDENT RECORDS ==========\n")

    cursor.execute("""
        SELECT student_id, name, branch, semester
        FROM students
        ORDER BY student_id
    """)

    for student in cursor.fetchall():
        print(student)

    print("\nDatabase inspection completed.")

finally:
    connection.close()