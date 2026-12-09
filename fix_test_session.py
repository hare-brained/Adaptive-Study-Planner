from database.db import get_connection

connection = get_connection()

connection.execute("""
    UPDATE study_sessions
    SET duration_minutes = 45,
        status = 'Missed',
        scheduled_date = '2026-12-08',
        start_time = '10:00',
        end_time = '10:45'
    WHERE session_id = 44
      AND student_id = 4
""")

connection.commit()

print("Test session corrected.")

print(connection.execute("""
    SELECT session_id, duration_minutes, status
    FROM study_sessions
    WHERE session_id = 44
""").fetchone())

connection.close()