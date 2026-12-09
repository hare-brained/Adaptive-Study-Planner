from database.db import get_connection

connection = get_connection()

cursor = connection.cursor()

cursor.execute("""
    SELECT session_id, student_id, topic_id,
           scheduled_date, duration_minutes, status
    FROM study_sessions
    WHERE session_id = 44
""")

print("Session details:")
print(cursor.fetchone())

connection.close()