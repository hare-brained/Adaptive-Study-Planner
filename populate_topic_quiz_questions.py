from database.db import get_connection
from database.quiz_question_bank import seed_quiz_questions_for_topic


connection = get_connection()

try:
    cursor = connection.cursor()
    cursor.execute("""
        SELECT t.topic_id, t.topic_name, t.curriculum_topic_id, s.subject_name
        FROM topics t
        JOIN subjects s ON s.subject_id = t.subject_id
        ORDER BY t.topic_id
    """)
    topics = cursor.fetchall()

    inserted = sum(
        seed_quiz_questions_for_topic(
            connection,
            topic_id,
            curriculum_topic_id,
            topic_name,
            subject_name
        )
        for topic_id, topic_name, curriculum_topic_id, subject_name in topics
    )

    cursor.execute("""
        SELECT t.topic_id, COUNT(q.question_id)
        FROM topics t
        LEFT JOIN quiz_questions q ON q.topic_id = t.topic_id
        GROUP BY t.topic_id
        HAVING COUNT(q.question_id) < 3
    """)
    topics_below_minimum = cursor.fetchall()
    if topics_below_minimum:
        raise RuntimeError(
            "Some topics still have fewer than three quiz questions: "
            + ", ".join(str(row[0]) for row in topics_below_minimum)
        )

    connection.commit()
    print(
        f"Added {inserted} questions across {len(topics)} topics; "
        "every topic now has at least three."
    )
except Exception:
    connection.rollback()
    raise
finally:
    connection.close()
