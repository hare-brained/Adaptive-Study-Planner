import sqlite3

connection = sqlite3.connect("study_planner.db")
cursor = connection.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS rescheduling_history (
        history_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,

        original_date DATE,
        original_start_time TEXT,
        original_end_time TEXT,

        new_date DATE,
        new_start_time TEXT,
        new_end_time TEXT,

        reason TEXT NOT NULL,
        rescheduled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (session_id)
            REFERENCES study_sessions(session_id),

        FOREIGN KEY (student_id)
            REFERENCES students(student_id)
    )
""")

connection.commit()

print("Rescheduling history table created successfully!")

cursor.execute("PRAGMA table_info(rescheduling_history)")

print("\nTable columns:")
for column in cursor.fetchall():
    print(column[1])

connection.close()