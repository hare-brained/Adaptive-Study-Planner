from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT
        session_id,
        original_scheduled_date,
        scheduled_date,
        start_time,
        end_time,
        status
    FROM study_sessions
    WHERE session_id = 24
""")

session = cursor.fetchone()

print("\nRESCHEDULE VERIFICATION")
print("=" * 40)
print("Session ID:", session[0])
print("Original Date:", session[1])
print("New Date:", session[2])
print("New Time:", session[3], "-", session[4])
print("Current Status:", session[5])

connection.close()