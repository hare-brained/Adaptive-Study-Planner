from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT
        s.student_id,
        s.name,
        s.email,
        s.branch,
        s.semester,
        cs.scheme_name,
        d.department_name
    FROM students s
    LEFT JOIN curriculum_schemes cs
        ON s.scheme_id = cs.scheme_id
    LEFT JOIN departments d
        ON s.department_id = d.department_id
    ORDER BY s.student_id
""")

students = cursor.fetchall()

print("\nSTUDENT REGISTRATION VERIFICATION")
print("=" * 70)

for student in students:
    print("\nStudent ID:", student[0])
    print("Name:", student[1])
    print("Email:", student[2])
    print("Branch:", student[3])
    print("Semester:", student[4])
    print("Scheme:", student[5])
    print("Department:", student[6])

connection.close()