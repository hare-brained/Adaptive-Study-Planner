from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# Get an existing topic belonging to student 4
cursor.execute("""
    SELECT t.topic_id
    FROM topics t
    JOIN subjects s ON t.subject_id = s.subject_id
    WHERE s.student_id = 4
    LIMIT 1
""")

result = cursor.fetchone()

if result:
    topic_id = result[0]

    cursor.execute("""
        INSERT INTO study_sessions (
            student_id,
            topic_id,
            scheduled_date,
            duration_minutes,
            status,
            start_time,
            end_time
        )
        VALUES (4, ?, '2026-12-08', 45, 'Missed',
                '10:00', '10:45')
    """, (topic_id,))

    connection.commit()
    print("Test missed session created!")
    print("Session ID:", cursor.lastrowid)
else:
    print("No topic found for student 4.")

connection.close()