from database.db import get_connection

student_id = 4

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT
        ss.session_id,
        ss.scheduled_date,
        ss.start_time,
        ss.end_time,
        ss.duration_minutes,
        ss.status,
        t.topic_name
    FROM study_sessions ss
    JOIN topics t ON ss.topic_id = t.topic_id
    WHERE ss.student_id = ?
    ORDER BY ss.scheduled_date, ss.start_time
""", (student_id,))

sessions = cursor.fetchall()

print("\nGENERATED STUDY TIMETABLE")
print("=" * 80)

for session in sessions:
    print(
        f"Date: {session[1]} | "
        f"Time: {session[2]} - {session[3]} | "
        f"Duration: {session[4]} min | "
        f"Status: {session[5]} | "
        f"Topic: {session[6]}"
    )

print("\nTOTAL SESSIONS:", len(sessions))

connection.close()