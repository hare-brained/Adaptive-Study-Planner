from database.db import get_connection

connection = get_connection()

rows = connection.execute("""
    SELECT session_id, topic_id, scheduled_date,
           start_time, end_time, duration_minutes, status
    FROM study_sessions
    WHERE student_id = 4
      AND status IN ('Missed', 'Skipped')
    ORDER BY session_id DESC
""").fetchall()

print("Missed/Skipped sessions:")
for row in rows:
    print(row)

connection.close()