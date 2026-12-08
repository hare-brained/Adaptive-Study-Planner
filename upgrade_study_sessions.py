from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# Add session start time
try:
    cursor.execute("""
        ALTER TABLE study_sessions
        ADD COLUMN start_time TEXT
    """)
    print("Added start_time column.")

except Exception as error:
    print("start_time:", error)

# Add session end time
try:
    cursor.execute("""
        ALTER TABLE study_sessions
        ADD COLUMN end_time TEXT
    """)
    print("Added end_time column.")

except Exception as error:
    print("end_time:", error)

# Add original schedule date for rescheduling history
try:
    cursor.execute("""
        ALTER TABLE study_sessions
        ADD COLUMN original_scheduled_date DATE
    """)
    print("Added original_scheduled_date column.")

except Exception as error:
    print("original_scheduled_date:", error)

# Add session completion timestamp
try:
    cursor.execute("""
        ALTER TABLE study_sessions
        ADD COLUMN completed_at TIMESTAMP
    """)
    print("Added completed_at column.")

except Exception as error:
    print("completed_at:", error)

connection.commit()
connection.close()

print("Study session database upgrade completed.")