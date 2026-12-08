from database.db import get_connection

connection = get_connection()

try:
    cursor = connection.cursor()

    cursor.execute("PRAGMA table_info(subjects)")
    columns = [column[1] for column in cursor.fetchall()]

    if "exam_date" not in columns:
        cursor.execute("""
            ALTER TABLE subjects
            ADD COLUMN exam_date DATE
        """)

        connection.commit()
        print("Exam date column added successfully!")

    else:
        print("Exam date column already exists.")

finally:
    connection.close()