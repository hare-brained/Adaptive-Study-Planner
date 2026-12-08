from database.db import get_connection
from datetime import date, timedelta

student_id = 4

connection = get_connection()
cursor = connection.cursor()

# Select an existing topic belonging to student 4
cursor.execute("""
    SELECT topic_id
    FROM topics
    WHERE subject_id IN (
        SELECT subject_id
        FROM subjects
        WHERE student_id = ?
    )
    LIMIT 1
""", (student_id,))

result = cursor.fetchone()

if not result:
    print("No topic found for this student.")
else:
    topic_id = result[0]

    yesterday = date.today() - timedelta(days=1)

    cursor.execute("""
        INSERT INTO study_sessions (
            student_id,
            topic_id,
            scheduled_date,
            duration_minutes,
            start_time,
            end_time,
            status
        )
        VALUES (?, ?, ?, 30, '10:00', '10:30', 'Pending')
    """, (
        student_id,
        topic_id,
        yesterday.isoformat()
    ))

    connection.commit()

    print("Test missed session created!")
    print("Session ID:", cursor.lastrowid)

connection.close()