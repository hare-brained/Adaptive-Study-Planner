from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT
        a.session_id,
        a.scheduled_date,
        a.start_time,
        a.end_time,
        b.session_id,
        b.start_time,
        b.end_time
    FROM study_sessions a
    JOIN study_sessions b
        ON a.student_id = b.student_id
        AND a.scheduled_date = b.scheduled_date
        AND a.session_id < b.session_id
    WHERE a.student_id = 4
      AND a.status IN ('Pending', 'In Progress')
      AND b.status IN ('Pending', 'In Progress')
      AND a.start_time < b.end_time
      AND b.start_time < a.end_time
""")

overlaps = cursor.fetchall()

print("\nOVERLAPPING SESSIONS")
print("=" * 40)

if overlaps:
    for item in overlaps:
        print(item)
else:
    print("No overlapping sessions found.")

connection.close()