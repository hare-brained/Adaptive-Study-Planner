import sqlite3
from datetime import date, timedelta
from algorithms.timetable_generator import reschedule_session

connection = sqlite3.connect("study_planner.db")
cursor = connection.cursor()

student_id = 4

# Find an existing topic belonging to the student
cursor.execute("""
    SELECT t.topic_id
    FROM topics t
    JOIN subjects s ON t.subject_id = s.subject_id
    WHERE s.student_id = ?
    LIMIT 1
""", (student_id,))

topic = cursor.fetchone()

if not topic:
    print("No topic found for this student.")
    connection.close()
    exit()

topic_id = topic[0]

# Create a test missed session
yesterday = (date.today() - timedelta(days=1)).isoformat()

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
    VALUES (?, ?, ?, 15, 'Missed', '10:00', '10:15')
""", (student_id, topic_id, yesterday))

session_id = cursor.lastrowid

connection.commit()
connection.close()

print("Test session created:", session_id)

# Reschedule the test session
success, message = reschedule_session(student_id, session_id)

print("\nRESCHEDULING RESULT")
print("Success:", success)
print("Message:", message)

# Check history
connection = sqlite3.connect("study_planner.db")
cursor = connection.cursor()

cursor.execute("""
    SELECT
        session_id,
        original_date,
        original_start_time,
        original_end_time,
        new_date,
        new_start_time,
        new_end_time,
        reason,
        rescheduled_at
    FROM rescheduling_history
    WHERE session_id = ?
""", (session_id,))

history = cursor.fetchone()

print("\nRESCHEDULING HISTORY")
print("==============================")

if history:
    for column, value in zip(
        [
            "Session ID",
            "Original Date",
            "Original Start",
            "Original End",
            "New Date",
            "New Start",
            "New End",
            "Reason",
            "Rescheduled At"
        ],
        history
    ):
        print(f"{column}: {value}")
else:
    print("No history record found.")

connection.close()