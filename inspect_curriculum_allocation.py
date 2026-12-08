from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

try:
    print("\n========== EXISTING STUDENT SUBJECTS ==========\n")

    cursor.execute("""
        SELECT
            s.student_id,
            s.name,
            sub.subject_id,
            sub.subject_name,
            COUNT(t.topic_id) AS topic_count
        FROM students s
        LEFT JOIN subjects sub
            ON s.student_id = sub.student_id
        LEFT JOIN topics t
            ON sub.subject_id = t.subject_id
        GROUP BY
            s.student_id,
            s.name,
            sub.subject_id,
            sub.subject_name
        ORDER BY s.student_id
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n========== CURRICULUM SUBJECTS ==========\n")

    cursor.execute("""
        SELECT
            cs.curriculum_subject_id,
            cs.subject_code,
            cs.subject_name,
            cs.semester,
            cs.credits,
            cs.is_elective,
            cs.elective_group
        FROM curriculum_subjects cs
        JOIN curriculum_schemes sch
            ON cs.scheme_id = sch.scheme_id
        JOIN departments d
            ON cs.department_id = d.department_id
        ORDER BY cs.semester, cs.subject_code
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n========== STUDENT ACADEMIC DETAILS ==========\n")

    cursor.execute("""
        SELECT
            s.student_id,
            s.name,
            s.semester,
            sch.scheme_name,
            d.department_name
        FROM students s
        LEFT JOIN curriculum_schemes sch
            ON s.scheme_id = sch.scheme_id
        LEFT JOIN departments d
            ON s.department_id = d.department_id
        ORDER BY s.student_id
    """)

    for row in cursor.fetchall():
        print(row)

    print("\nInspection completed successfully.")

finally:
    connection.close()