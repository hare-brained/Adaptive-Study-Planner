from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT
        h.history_id,
        h.session_id,
        h.original_date,
        h.new_date,
        h.reason
    FROM rescheduling_history h
    WHERE h.student_id = 4
    ORDER BY h.history_id DESC
    LIMIT 10
""")

print("Recent rescheduling records:")
for row in cursor.fetchall():
    print(row)

connection.close()