from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
""")

tables = cursor.fetchall()

print("\nDATABASE TABLES:\n")

for table in tables:
    print(f"\n--- {table[0]} ---")

    cursor.execute(f"PRAGMA table_info({table[0]})")

    columns = cursor.fetchall()

    for column in columns:
        print(column[1], "-", column[2])

    print("\n\nVERIFYING STUDY SESSION COLUMNS:")

cursor.execute("PRAGMA table_info(study_sessions)")

for column in cursor.fetchall():
    print(column[1])
connection.close()