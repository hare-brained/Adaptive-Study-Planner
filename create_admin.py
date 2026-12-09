import sqlite3
from getpass import getpass
from werkzeug.security import generate_password_hash
from database.db import DATABASE_PATH

print("\n===== ADMIN ACCOUNT SETUP =====\n")

name = input("Enter admin name: ").strip()
email = input("Enter admin email: ").strip().lower()
password = getpass("Create admin password: ")
confirm_password = getpass("Confirm admin password: ")

if not name or not email:
    print("Name and email are required.")

elif len(password) < 8:
    print("Password must contain at least 8 characters.")

elif password != confirm_password:
    print("Passwords do not match.")

else:
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO admins (name, email, password_hash)
            VALUES (?, ?, ?)
        """, (name, email, password_hash))

        connection.commit()

        print("\nSUCCESS: Admin account created!")

    except sqlite3.IntegrityError:
        print("\nAn admin account with this email already exists.")

    except Exception as error:
        connection.rollback()
        print("\nError:", error)

    finally:
        connection.close()