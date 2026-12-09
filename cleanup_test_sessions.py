from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

test_ids = (47, 48, 49)

try:
    # Delete associated rescheduling history
    cursor.execute("""
        DELETE FROM rescheduling_history
        WHERE session_id IN (?, ?, ?)
    """, test_ids)

    history_deleted = cursor.rowcount

    # Delete test study sessions
    cursor.execute("""
        DELETE FROM study_sessions
        WHERE session_id IN (?, ?, ?)
          AND student_id = 4
    """, test_ids)

    sessions_deleted = cursor.rowcount

    connection.commit()

    print("Cleanup successful!")
    print("History records deleted:", history_deleted)
    print("Test sessions deleted:", sessions_deleted)

except Exception as error:
    connection.rollback()
    print("Cleanup failed:", error)

finally:
    connection.close()