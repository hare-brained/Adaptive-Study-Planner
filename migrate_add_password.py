import sqlite3
from database.db import DATABASE_PATH

connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

try:
    cursor.execute("PRAGMA table_info(students)")
    columns = [column[1] for column in cursor.fetchall()]

    if "password_hash" not in columns:
        cursor.execute("""
            ALTER TABLE students
            ADD COLUMN password_hash TEXT
        """)

        connection.commit()
        print("SUCCESS: password_hash column added.")

    else:
        print("INFO: password_hash column already exists.")

except Exception as error:
    connection.rollback()
    print("Migration failed:", error)

finally:
    connection.close()