from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# Student study preferences
cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_study_preferences (
        preference_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL UNIQUE,
        max_daily_minutes INTEGER DEFAULT 180,
        preferred_session_minutes INTEGER DEFAULT 45,
        break_minutes INTEGER DEFAULT 10,
        reminder_enabled INTEGER DEFAULT 1,
        reminder_minutes_before INTEGER DEFAULT 15,
        FOREIGN KEY (student_id)
            REFERENCES students(student_id)
    )
""")

# Weekly availability
cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_availability (
        availability_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        day_of_week TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        FOREIGN KEY (student_id)
            REFERENCES students(student_id),
        UNIQUE (student_id, day_of_week)
    )
""")

connection.commit()
connection.close()

print("Study preference tables created successfully!")