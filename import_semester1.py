from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

try:
    # Get scheme ID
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

    # Correct the previously stored course code, if necessary
    cursor.execute("""
        UPDATE curriculum_subjects
        SET subject_code = 'HUN101'
        WHERE scheme_id = ?
          AND department_id = ?
          AND semester = 1
          AND subject_code = 'HUT101'
    """, (scheme_id, department_id))

    # Verified CSE Semester 1 course selection
    subjects = [
        ("A", "MAT101", "Linear Algebra and Calculus", "BSC", 4),
        ("B", "PHT100", "Engineering Physics A", "BSC", 4),
        ("C", "EST100", "Engineering Mechanics", "ESC", 3),
        ("D", "EST120", "Basics of Civil and Mechanical Engineering", "ESC", 4),
        ("E", "HUN101", "Life Skills", "MNC", 0),
        ("S", "PHL120", "Engineering Physics Lab", "BSC", 1),
        ("T", "ESL120", "Civil and Mechanical Workshop", "ESC", 1)
    ]

    for slot, code, name, category, credits in subjects:

        cursor.execute("""
            INSERT INTO curriculum_subjects
            (
                scheme_id,
                department_id,
                semester,
                slot_code,
                subject_code,
                subject_name,
                course_category,
                credits,
                is_elective
            )
            VALUES (?, ?, 1, ?, ?, ?, ?, ?, 0)

            ON CONFLICT (
                scheme_id,
                department_id,
                semester,
                subject_code
            )
            DO UPDATE SET
                slot_code = excluded.slot_code,
                subject_name = excluded.subject_name,
                course_category = excluded.course_category,
                credits = excluded.credits
        """, (
            scheme_id,
            department_id,
            slot,
            code,
            name,
            category,
            credits
        ))

    connection.commit()

    print("\nSemester 1 curriculum updated successfully!\n")
    print("COURSE DETAILS")
    print("-" * 85)

    cursor.execute("""
        SELECT slot_code, subject_code, subject_name,
               course_category, credits
        FROM curriculum_subjects
        WHERE scheme_id = ?
          AND department_id = ?
          AND semester = 1
        ORDER BY slot_code
    """, (scheme_id, department_id))

    for row in cursor.fetchall():
        print(row)

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()