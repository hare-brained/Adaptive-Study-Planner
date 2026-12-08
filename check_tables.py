from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("PRAGMA table_info(curriculum_subjects)")

print("\nCURRICULUM SUBJECTS COLUMNS")
print("---------------------------")

for column in cursor.fetchall():
    print(f"{column[1]} - {column[2]}")

connection.close()