from database.curriculum_difficulty import apply_curriculum_difficulty
from database.db import get_connection


connection = get_connection()

try:
    curriculum_topics, student_topics = apply_curriculum_difficulty(connection)
    connection.commit()
    print(
        f"Updated difficulty for {curriculum_topics} curriculum topics "
        f"and {student_topics} allocated student topics."
    )
except Exception:
    connection.rollback()
    raise
finally:
    connection.close()
