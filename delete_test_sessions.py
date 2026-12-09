import sqlite3

connection = sqlite3.connect("study_planner.db")
cursor = connection.cursor()

cursor.execute("""
    DELETE FROM study_sessions
    WHERE session_id BETWEEN 31 AND 34
    AND status = 'Pending'
""")

deleted = cursor.rowcount

connection.commit()
connection.close()

print("Test sessions removed:", deleted)