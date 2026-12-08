from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# Get existing student table columns
cursor.execute("PRAGMA table_info(students)")

existing_columns = [
    column[1] for column in cursor.fetchall()
]

# Add scheme_id
if "scheme_id" not in existing_columns:
    cursor.execute("""
        ALTER TABLE students
        ADD COLUMN scheme_id INTEGER
        REFERENCES curriculum_schemes(scheme_id)
    """)
    print("Added scheme_id successfully!")
else:
    print("scheme_id already exists.")

# Add department_id
if "department_id" not in existing_columns:
    cursor.execute("""
        ALTER TABLE students
        ADD COLUMN department_id INTEGER
        REFERENCES departments(department_id)
    """)
    print("Added department_id successfully!")
else:
    print("department_id already exists.")

connection.commit()

# Verify updated structure
cursor.execute("PRAGMA table_info(students)")

print("\nUPDATED STUDENTS TABLE")

for column in cursor.fetchall():
    print(column[1], "-", column[2])

connection.close()

print("\nStudent migration completed!")