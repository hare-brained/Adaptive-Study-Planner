from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

try:
    # Get KTU 2019 Scheme ID
    cursor.execute("""
        SELECT scheme_id
        FROM curriculum_schemes
        WHERE scheme_name = 'KTU 2019 Scheme'
    """)
    scheme = cursor.fetchone()

    # Get CSE department ID
    cursor.execute("""
        SELECT department_id
        FROM departments
        WHERE department_code = 'CSE'
    """)
    department = cursor.fetchone()

    if not scheme or not department:
        raise Exception("Scheme or department not found.")

    scheme_id = scheme[0]
    department_id = department[0]

    # Update existing students
    existing_students = [
        (1, "aneesh"),
        (2, "abhinand")
    ]

    for student_id, expected_name in existing_students:

        cursor.execute("""
            SELECT name
            FROM students
            WHERE student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if not student or student[0].strip().lower() != expected_name:
            raise Exception(
                f"Student verification failed for ID {student_id}"
            )

        cursor.execute("""
            UPDATE students
            SET scheme_id = ?,
                department_id = ?,
                branch = 'CSE'
            WHERE student_id = ?
        """, (scheme_id, department_id, student_id))

        print(f"Updated student: {expected_name}")

    connection.commit()

    print("\nExisting student records updated successfully!")

except Exception as error:
    connection.rollback()
    print("Update failed:", error)

finally:
    connection.close()