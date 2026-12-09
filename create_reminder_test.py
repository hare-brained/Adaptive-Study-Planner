from datetime import datetime, timedelta
from database.db import get_connection

student_id = 4

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT t.topic_id, t.topic_name
    FROM topics t
    JOIN subjects s ON t.subject_id = s.subject_id
    WHERE s.student_id = ?
    LIMIT 1
""", (student_id,))

topic = cursor.fetchone()

if topic:
    topic_id, topic_name = topic

    start = datetime.now() + timedelta(minutes=7)
    start = start.replace(second=0, microsecond=0)
    end = start + timedelta(minutes=30)

    cursor.execute("""
        INSERT INTO study_sessions (
            student_id, topic_id, scheduled_date,
            start_time, end_time, duration_minutes, status
        )
        VALUES (?, ?, ?, ?, ?, ?, 'Pending')
    """, (
        student_id,
        topic_id,
        start.strftime("%Y-%m-%d"),
        start.strftime("%H:%M"),
        end.strftime("%H:%M"),
        30
    ))

    connection.commit()

    print("Temporary session created!")
    print("Topic:", topic_name)
    print("Start:", start.strftime("%Y-%m-%d %H:%M"))
else:
    print("No topic found.")

connection.close()