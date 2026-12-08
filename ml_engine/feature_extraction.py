import pandas as pd
from datetime import date, datetime


FEATURE_COLUMNS = [
    "average_previous_score",
    "latest_score",
    "score_trend",
    "attempt_count",
    "quiz_accuracy",
    "average_response_time",
    "study_completion_rate",
    "topic_difficulty",
    "days_to_exam"
]


def extract_features(connection, student_id, topic_id,
                     quiz_accuracy=None, days_to_exam=None):

    cursor = connection.cursor()

    # =====================================
    # 1. ASSESSMENT HISTORY
    # =====================================

    cursor.execute("""
        SELECT score, total_marks, response_time
        FROM assessments
        WHERE student_id = ? AND topic_id = ?
        ORDER BY assessment_date ASC, assessment_id ASC
    """, (student_id, topic_id))

    assessments = cursor.fetchall()

    if not assessments:
        return None, ["No assessment history available"]

    scores = []

    response_times = []

    for row in assessments:

        if row[1] is None or row[1] <= 0:
            continue

        scores.append((row[0] / row[1]) * 100)

        if row[2] is not None:
            response_times.append(row[2])

    if not scores:
        return None, ["No valid assessment scores available"]

    average_previous_score = sum(scores) / len(scores)

    latest_score = scores[-1]

    score_trend = (
        scores[-1] - scores[-2]
        if len(scores) >= 2 else 0
    )

    attempt_count = len(scores)

    average_response_time = (
        sum(response_times) / len(response_times)
        if response_times else None
    )

    # =====================================
    # 2. TOPIC DIFFICULTY
    # =====================================

    cursor.execute("""
        SELECT difficulty
        FROM topics
        WHERE topic_id = ?
    """, (topic_id,))

    topic = cursor.fetchone()

    if topic is None:
        return None, ["Topic not found"]

    topic_difficulty = topic[0]

    # =====================================
    # 3. AUTOMATIC QUIZ ACCURACY
    # =====================================

    cursor.execute("""
        SELECT AVG(accuracy)
        FROM quiz_attempts
        WHERE student_id = ? AND topic_id = ?
    """, (student_id, topic_id))

    quiz_data = cursor.fetchone()

    quiz_accuracy = (
        quiz_data[0]
        if quiz_data and quiz_data[0] is not None
        else None
    )

      # =====================================
    # 4. CALCULATE STUDY COMPLETION RATE
    # =====================================

    cursor.execute("""
        SELECT
            COUNT(*),
            SUM(
                CASE
                    WHEN LOWER(status) = 'completed' THEN 1
                    ELSE 0
                END
            )
        FROM study_sessions
        WHERE student_id = ? AND topic_id = ?
    """, (student_id, topic_id))

    session_data = cursor.fetchone()

    total_sessions = session_data[0] or 0
    completed_sessions = session_data[1] or 0

    if total_sessions > 0:
        study_completion_rate = completed_sessions / total_sessions
    else:
        study_completion_rate = None

    # =====================================
    # 5. AUTOMATIC DAYS TO EXAM
    # =====================================

    cursor.execute("""
        SELECT s.exam_date
        FROM subjects s
        JOIN topics t ON t.subject_id = s.subject_id
        WHERE t.topic_id = ?
    """, (topic_id,))

    exam_data = cursor.fetchone()

    days_to_exam = None

    if exam_data and exam_data[0]:

        exam_date = datetime.strptime(
            exam_data[0],
            "%Y-%m-%d"
        ).date()

        days_to_exam = (exam_date - date.today()).days

        days_to_exam = max(0, days_to_exam)

    # =====================================
    # 6. BUILD FEATURE DICTIONARY
    # =====================================

    features = {
        "average_previous_score": average_previous_score,
        "latest_score": latest_score,
        "score_trend": score_trend,
        "attempt_count": attempt_count,
        "quiz_accuracy": quiz_accuracy,
        "average_response_time": average_response_time,
        "study_completion_rate": study_completion_rate,
        "topic_difficulty": topic_difficulty,
        "days_to_exam": days_to_exam
    }

    # =====================================
    # 7. CHECK MISSING FEATURES
    # =====================================

    missing_features = [
        name
        for name, value in features.items()
        if value is None
    ]

    if missing_features:
        return features, missing_features

    # =====================================
    # 8. CREATE MODEL INPUT
    # =====================================

    input_data = pd.DataFrame(
        [features],
        columns=FEATURE_COLUMNS
    )

    return input_data, []