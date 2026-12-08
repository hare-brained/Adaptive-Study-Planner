from database.db import get_connection
from datetime import datetime, date


def get_engagement_data(student_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            status,
            scheduled_date,
            completed_at
        FROM study_sessions
        WHERE student_id = ?
        ORDER BY scheduled_date
    """, (student_id,))

    sessions = cursor.fetchall()

    connection.close()

    return sessions


def analyze_engagement(student_id):

    sessions = get_engagement_data(student_id)

    total_sessions = len(sessions)

    completed = sum(1 for s in sessions if s[0] == "Completed")
    skipped = sum(1 for s in sessions if s[0] == "Skipped")
    missed = sum(1 for s in sessions if s[0] == "Missed")
    pending = sum(
        1 for s in sessions
        if s[0] in ("Pending", "In Progress")
    )

    # Calculate resolved sessions
    resolved = completed + skipped + missed

    completion_rate = (
        (completed / resolved) * 100 if resolved > 0 else 0
    )

    missed_rate = (
        (missed / resolved) * 100 if resolved > 0 else 0
    )

    # Find latest completed activity
    completed_dates = [
        s[2] for s in sessions
        if s[0] == "Completed" and s[2]
    ]

    if completed_dates:

        latest_activity = max(
            datetime.fromisoformat(value)
            for value in completed_dates
        )

        days_since_activity = (
            date.today() - latest_activity.date()
        ).days

    else:
        days_since_activity = None

    # Calculate consecutive missed sessions
    resolved_sessions = sorted(
        [
            s for s in sessions
            if s[0] in ("Completed", "Skipped", "Missed")
        ],
        key=lambda s: (s[1] or "", s[2] or ""),
        reverse=True
    )

    consecutive_missed = 0

    for session in resolved_sessions:

        if session[0] == "Missed":
            consecutive_missed += 1
        else:
            break

    # Determine engagement level
    if resolved < 5:

        engagement_level = "Insufficient Data"

    elif (
        consecutive_missed >= 3
        or (
            days_since_activity is not None
            and days_since_activity >= 7
        )
        or missed_rate >= 50
    ):

        engagement_level = "Low Engagement"

    elif (
        consecutive_missed >= 1
        or (
            days_since_activity is not None
            and days_since_activity >= 3
        )
        or missed_rate >= 25
    ):

        engagement_level = "Moderate Engagement"

    else:

        engagement_level = "Highly Engaged"

    # Return engagement analysis
    return {
        "total_sessions": total_sessions,
        "completed": completed,
        "skipped": skipped,
        "missed": missed,
        "pending": pending,
        "completion_rate": round(completion_rate, 2),
        "missed_rate": round(missed_rate, 2),
        "days_since_activity": days_since_activity,
        "consecutive_missed": consecutive_missed,
        "engagement_level": engagement_level
    }