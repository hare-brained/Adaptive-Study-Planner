from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("PRAGMA table_info(curriculum_subjects)")

existing_columns = [
    column[1] for column in cursor.fetchall()
]

if "slot_code" not in existing_columns:

    cursor.execute("""
        ALTER TABLE curriculum_subjects
        ADD COLUMN slot_code TEXT
    """)

    print("Added slot_code column successfully!")

else:
    print("slot_code column already exists.")

connection.commit()

# Verify
cursor.execute("PRAGMA table_info(curriculum_subjects)")

print("\nUPDATED TABLE STRUCTURE")

for column in cursor.fetchall():
    print(column[1], "-", column[2])

connection.close()

print("\nMigration completed!")