from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# Insert KTU scheme
cursor.execute("""
    INSERT OR IGNORE INTO curriculum_schemes
    (scheme_name, description)
    VALUES (?, ?)
""", (
    "KTU 2019 Scheme",
    "APJ Abdul Kalam Technological University 2019 B.Tech Scheme"
))

# Insert CSE department
cursor.execute("""
    INSERT OR IGNORE INTO departments
    (department_name, department_code)
    VALUES (?, ?)
""", (
    "Computer Science and Engineering",
    "CSE"
))

connection.commit()

print("Curriculum records inserted successfully!")

# Display inserted records
print("\nSCHEMES:")
for row in cursor.execute("SELECT * FROM curriculum_schemes"):
    print(row)

print("\nDEPARTMENTS:")
for row in cursor.execute("SELECT * FROM departments"):
    print(row)

connection.close()