from algorithms.timetable_generator import detect_missed_sessions
from database.db import get_connection

student_id = 4

print("\nMISSED SESSION DETECTION TEST")
print("=" * 40)

# Run detection
missed_count = detect_missed_sessions(student_id)

print("Newly detected missed sessions:", missed_count)

# Display current session statuses
connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT
        session_id,
        scheduled_date,
        start_time,
        end_time,
        status
    FROM study_sessions
    WHERE student_id = ?
    ORDER BY scheduled_date, start_time
""", (student_id,))

for session in cursor.fetchall():
    print(session)

connection.close()