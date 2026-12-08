from database.db import get_connection

connection = get_connection()

cursor = connection.cursor()

cursor.execute("""
    SELECT
        COUNT(*),
        SUM(
            CASE
                WHEN LOWER(status) = 'completed' THEN 1
                ELSE 0
            END
        )
    FROM study_sessions
    WHERE student_id = ? AND topic_id = ?
""", (1, 1))

result = cursor.fetchone()

total_sessions = result[0]
completed_sessions = result[1] or 0

print("Total sessions:", total_sessions)
print("Completed sessions:", completed_sessions)

if total_sessions > 0:
    completion_rate = completed_sessions / total_sessions
    print("Completion rate:", completion_rate)
else:
    print("No study sessions found.")

connection.close()