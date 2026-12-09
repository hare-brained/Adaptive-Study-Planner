from algorithms.timetable_generator import get_student_topics
from database.db import get_connection

connection = get_connection()
topics = get_student_topics(4)

print("Incomplete topics:", len(topics))
print("\nTOPIC ALLOCATION DETAILS\n")

for topic in topics[:15]:

    topic_id = topic[0]
    topic_name = topic[1]
    estimated = topic[3] or 45

    cursor = connection.cursor()

    cursor.execute("""
        SELECT COALESCE(SUM(duration_minutes), 0)
        FROM study_sessions
        WHERE student_id = ?
          AND topic_id = ?
          AND status IN ('Pending', 'In Progress', 'Completed')
    """, (4, topic_id))

    allocated = cursor.fetchone()[0]

    remaining = max(0, estimated - allocated)

    print("Topic:", topic_name)
    print("Estimated:", estimated)
    print("Allocated:", allocated)
    print("Remaining:", remaining)
    print("-" * 40)

connection.close()