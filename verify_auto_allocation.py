from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

try:
    cursor.execute("""
        SELECT student_id, name, semester
        FROM students
        WHERE email = 'teststudent@example.com'
    """)

    student = cursor.fetchone()

    if not student:
        print("Test student not found.")
    else:
        student_id = student[0]

        print("\nStudent:", student)

        cursor.execute("""
            SELECT COUNT(*)
            FROM subjects
            WHERE student_id = ?
        """, (student_id,))

        print("Allocated subjects:", cursor.fetchone()[0])

        cursor.execute("""
            SELECT COUNT(*)
            FROM topics t
            JOIN subjects s
                ON t.subject_id = s.subject_id
            WHERE s.student_id = ?
        """, (student_id,))

        print("Allocated topics:", cursor.fetchone()[0])

        cursor.execute("""
            SELECT COUNT(*)
            FROM topics t
            JOIN subjects s
                ON t.subject_id = s.subject_id
            WHERE s.student_id = ?
            AND t.curriculum_topic_id IS NOT NULL
        """, (student_id,))

        print("Topics linked to curriculum:", cursor.fetchone()[0])

        print("\nAllocated subject details:")

        cursor.execute("""
            SELECT subject_name
            FROM subjects
            WHERE student_id = ?
            ORDER BY subject_name
        """, (student_id,))

        for row in cursor.fetchall():
            print("-", row[0])

finally:
    connection.close()