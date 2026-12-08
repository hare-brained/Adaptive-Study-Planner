from datetime import date, datetime, timedelta
from database.db import get_connection

def get_student_data(student_id):
    connection = get_connection()
    cursor = connection.cursor()

    # Get student preferences
    cursor.execute("""
        SELECT
            max_daily_minutes,
            preferred_session_minutes,
            break_minutes
        FROM student_study_preferences
        WHERE student_id = ?
    """, (student_id,))

    preferences = cursor.fetchone()

    # Get student's available days and times
    cursor.execute("""
        SELECT day_of_week, start_time, end_time
        FROM student_availability
        WHERE student_id = ?
    """, (student_id,))

    availability = cursor.fetchall()

    connection.close()

    return preferences, availability

def get_student_topics(student_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            t.topic_id,
            t.topic_name,
            t.difficulty,
            ct.estimated_duration_minutes,
            s.exam_date,
            COALESCE(p.priority_score, 0) AS priority_score,
            COALESCE(p.risk_probability, 0) AS risk_probability
        FROM topics t
        JOIN subjects s
            ON t.subject_id = s.subject_id
        LEFT JOIN curriculum_topics ct
            ON t.curriculum_topic_id = ct.curriculum_topic_id
        LEFT JOIN predictions p
            ON p.prediction_id = (
                SELECT MAX(p2.prediction_id)
                FROM predictions p2
                WHERE p2.student_id = ?
                  AND p2.topic_id = t.topic_id
            )
        WHERE s.student_id = ?
          AND NOT EXISTS (
              SELECT 1
              FROM study_sessions ss
              WHERE ss.student_id = ?
                AND ss.topic_id = t.topic_id
                AND ss.status = 'Completed'
          )
        ORDER BY priority_score DESC
    """, (student_id, student_id, student_id))

    topics = cursor.fetchall()

    connection.close()

    return topics

def calculate_topic_priority(topic):
    topic_id, name, difficulty, estimated_duration, exam_date, priority_score, risk_probability = topic

    # Use ML priority when available
    if priority_score and priority_score > 0:
        return priority_score

    # Fallback priority when ML prediction is unavailable
    difficulty_score = (difficulty - 1) / 4

    urgency_score = 0

    if exam_date:
        try:
            days_left = (datetime.strptime(
                str(exam_date), "%Y-%m-%d"
            ).date() - date.today()).days

            urgency_score = 1 - min(max(days_left, 0), 30) / 30
        except ValueError:
            urgency_score = 0

    return (
        0.60 * risk_probability
        + 0.20 * difficulty_score
        + 0.20 * urgency_score
    )

def find_next_available_slot(
    current_time,
    available_start,
    available_end,
    duration
):
    start = datetime.strptime(available_start, "%H:%M").time()
    end = datetime.strptime(available_end, "%H:%M").time()

    slot_start = datetime.combine(current_time.date(), start)
    slot_end = datetime.combine(current_time.date(), end)

    if current_time < slot_start:
        current_time = slot_start

    session_end = current_time + timedelta(minutes=duration)

    if session_end <= slot_end:
        return current_time, session_end

    return None, None

def get_existing_sessions(student_id, session_date):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT start_time, end_time
        FROM study_sessions
        WHERE student_id = ?
          AND scheduled_date = ?
          AND status IN ('Pending', 'In Progress')
          AND start_time IS NOT NULL
          AND end_time IS NOT NULL
    """, (student_id, session_date))

    sessions = cursor.fetchall()

    connection.close()

    return sessions

def find_free_slot(
    session_date,
    available_start,
    available_end,
    duration,
    existing_sessions,
    break_minutes
):
    day_start = datetime.strptime(
        f"{session_date} {available_start}",
        "%Y-%m-%d %H:%M"
    )

    day_end = datetime.strptime(
        f"{session_date} {available_end}",
        "%Y-%m-%d %H:%M"
    )

    current_time = day_start

    # Do not schedule sessions in the past
    now = datetime.now()

    if session_date == date.today() and current_time < now:
        current_time = now.replace(second=0, microsecond=0)

        # Round up to the next minute
        if current_time.second > 0:
            current_time += timedelta(minutes=1)

    if current_time >= day_end:
        return None, None

    existing_sessions = sorted(
        existing_sessions,
        key=lambda session: session[0]
    )

    for session in existing_sessions:

        if not session[0] or not session[1]:
            continue

        occupied_start = datetime.strptime(
            f"{session_date} {session[0]}",
            "%Y-%m-%d %H:%M"
        )

        occupied_end = datetime.strptime(
            f"{session_date} {session[1]}",
            "%Y-%m-%d %H:%M"
        )

        proposed_end = current_time + timedelta(minutes=duration)

        if proposed_end <= occupied_start:
            return current_time, proposed_end

        if current_time < occupied_end:
            current_time = occupied_end + timedelta(
                minutes=break_minutes
            )

    proposed_end = current_time + timedelta(minutes=duration)

    if proposed_end <= day_end:
        return current_time, proposed_end

    return None, None

    # Sort existing sessions by start time
    existing_sessions = sorted(
        existing_sessions,
        key=lambda session: session[0]
    )

    for session in existing_sessions:

        if not session[0] or not session[1]:
            continue

        occupied_start = datetime.strptime(
            f"{session_date} {session[0]}",
            "%Y-%m-%d %H:%M"
        )

        occupied_end = datetime.strptime(
            f"{session_date} {session[1]}",
            "%Y-%m-%d %H:%M"
        )

        proposed_end = current_time + timedelta(minutes=duration)

        # Check whether the session fits before this existing session
        if proposed_end <= occupied_start:
            return current_time, proposed_end

        # Move past the existing session and allow a break
        if current_time < occupied_end:
            current_time = occupied_end + timedelta(
                minutes=break_minutes
            )

    # Check the remaining time after the last existing session
    proposed_end = current_time + timedelta(minutes=duration)

    if proposed_end <= day_end:
        return current_time, proposed_end

    return None, None

def generate_weekly_timetable(student_id):

    preferences, availability = get_student_data(student_id)

    if not preferences:
        return False, "Study preferences not found."

    if not availability:
        return False, "Please configure your weekly availability."

    max_daily_minutes, preferred_minutes, break_minutes = preferences

    topics = get_student_topics(student_id)

    if not topics:
        return True, "No incomplete topics available for scheduling."

    # Sort topics by calculated priority
    topics = sorted(
        topics,
        key=calculate_topic_priority,
        reverse=True
    )

    availability_map = {
        day: (start, end)
        for day, start, end in availability
    }

    connection = get_connection()
    cursor = connection.cursor()

    scheduled_count = 0

    today = date.today()

    for day_offset in range(7):

        current_date = today + timedelta(days=day_offset)

        day_name = current_date.strftime("%A")

        if day_name not in availability_map:
            continue

        available_start, available_end = availability_map[day_name]

        existing_sessions = get_existing_sessions(
            student_id,
            current_date
        )

        # Calculate already scheduled study minutes
        cursor.execute("""
            SELECT COALESCE(SUM(duration_minutes), 0)
            FROM study_sessions
            WHERE student_id = ?
              AND scheduled_date = ?
              AND status IN ('Pending', 'In Progress')
        """, (student_id, current_date))

        used_minutes = cursor.fetchone()[0]

        remaining_minutes = max_daily_minutes - used_minutes

        while remaining_minutes >= 15:

            selected_topic = None

            for topic in topics:

                topic_id = topic[0]

                # Avoid scheduling the same topic twice
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM study_sessions
                    WHERE student_id = ?
                      AND topic_id = ?
                      AND status IN ('Pending', 'In Progress')
                """, (student_id, topic_id))

                if cursor.fetchone()[0] == 0:
                    selected_topic = topic
                    break

            if selected_topic is None:
                break

            topic_id = selected_topic[0]
            estimated_duration = selected_topic[3] or preferred_minutes

            session_duration = min(
                estimated_duration,
                preferred_minutes,
                remaining_minutes
            )

            session_duration = max(15, session_duration)

            if session_duration > remaining_minutes:
                break

            start, end = find_free_slot(
                current_date,
                available_start,
                available_end,
                session_duration,
                existing_sessions,
                break_minutes
            )

            if start is None:
                break

            cursor.execute("""
                INSERT INTO study_sessions (
                    student_id,
                    topic_id,
                    scheduled_date,
                    duration_minutes,
                    status,
                    start_time,
                    end_time
                )
                VALUES (?, ?, ?, ?, 'Pending', ?, ?)
            """, (
                student_id,
                topic_id,
                current_date,
                session_duration,
                start.strftime("%H:%M"),
                end.strftime("%H:%M")
            ))

            scheduled_count += 1
            remaining_minutes -= session_duration

            # Update occupied slots for the next session
            existing_sessions.append((
                start.strftime("%H:%M"),
                end.strftime("%H:%M")
            ))

            # Remove the scheduled topic
            topics.remove(selected_topic)

    connection.commit()
    connection.close()

    return True, f"{scheduled_count} study sessions generated successfully."

def reschedule_session(student_id, session_id):

    connection = get_connection()
    cursor = connection.cursor()

    # Get the session that needs rescheduling
    cursor.execute("""
        SELECT topic_id, scheduled_date, duration_minutes, status
        FROM study_sessions
        WHERE session_id = ?
          AND student_id = ?
    """, (session_id, student_id))

    session = cursor.fetchone()

    if not session:
        connection.close()
        return False, "Study session not found."

    topic_id, old_date, duration, status = session

    if status not in ("Skipped", "Missed"):
        connection.close()
        return False, "Only skipped or missed sessions can be rescheduled."

    # Get student preferences and availability
    preferences, availability = get_student_data(student_id)

    if not preferences or not availability:
        connection.close()
        return False, "Study preferences or availability not found."

    max_daily_minutes = preferences[0]
    break_minutes = preferences[2]

    duration = duration or preferences[1]

    availability_map = {
        day: (start, end)
        for day, start, end in availability
    }

    today = date.today()

    # Search for a free slot in the next 7 days
    for day_offset in range(7):

        current_date = today + timedelta(days=day_offset)

        day_name = current_date.strftime("%A")

        if day_name not in availability_map:
            continue

        available_start, available_end = availability_map[day_name]

        # Calculate already scheduled study time
        cursor.execute("""
            SELECT COALESCE(SUM(duration_minutes), 0)
            FROM study_sessions
            WHERE student_id = ?
              AND scheduled_date = ?
              AND status IN ('Pending', 'In Progress')
        """, (student_id, current_date.isoformat()))

        used_minutes = cursor.fetchone()[0]

        if used_minutes + duration > max_daily_minutes:
            continue

        # Find existing sessions
        existing_sessions = get_existing_sessions(
            student_id,
            current_date
        )

        # Find a suitable time
        start, end = find_free_slot(
            current_date,
            available_start,
            available_end,
            duration,
            existing_sessions,
            break_minutes
        )

        if start is None:
            continue

        # Update the skipped session
        cursor.execute("""
            UPDATE study_sessions
            SET original_scheduled_date =
                    COALESCE(original_scheduled_date, scheduled_date),
                scheduled_date = ?,
                start_time = ?,
                end_time = ?,
                status = 'Pending'
            WHERE session_id = ?
              AND student_id = ?
             AND status IN ('Skipped', 'Missed')
        """, (
            current_date.isoformat(),
            start.strftime("%H:%M"),
            end.strftime("%H:%M"),
            session_id,
            student_id
        ))

        connection.commit()
        connection.close()

        return True, "Study session rescheduled successfully."

    connection.close()

    return False, "No suitable available slot found in the next 7 days."


def detect_missed_sessions(student_id):

    connection = get_connection()
    cursor = connection.cursor()

    current_datetime = datetime.now()

    cursor.execute("""
        SELECT session_id, scheduled_date, start_time, end_time
        FROM study_sessions
        WHERE student_id = ?
          AND status = 'Pending'
          AND scheduled_date <= ?
          AND start_time IS NOT NULL
          AND end_time IS NOT NULL
    """, (student_id, current_datetime.date().isoformat()))

    sessions = cursor.fetchall()

    missed_count = 0

    for session in sessions:

        session_id, scheduled_date, start_time, end_time = session

        session_end = datetime.strptime(
            f"{scheduled_date} {end_time}",
            "%Y-%m-%d %H:%M"
        )

        # Mark as missed only after the scheduled end time
        if session_end < current_datetime:

            cursor.execute("""
                UPDATE study_sessions
                SET status = 'Missed'
                WHERE session_id = ?
                  AND student_id = ?
                  AND status = 'Pending'
            """, (session_id, student_id))

            missed_count += cursor.rowcount

    connection.commit()
    connection.close()

    return missed_count

def auto_reschedule_missed_sessions(student_id):

    connection = get_connection()
    cursor = connection.cursor()

    # Find all missed sessions
    cursor.execute("""
        SELECT session_id
        FROM study_sessions
        WHERE student_id = ?
          AND status = 'Missed'
        ORDER BY scheduled_date, start_time
    """, (student_id,))

    missed_sessions = cursor.fetchall()

    connection.close()

    rescheduled_count = 0
    failed_count = 0

    # Reschedule each missed session
    for session in missed_sessions:

        session_id = session[0]

        success, message = reschedule_session(
            student_id,
            session_id
        )

        if success:
            rescheduled_count += 1
        else:
            failed_count += 1

    return {
        "rescheduled": rescheduled_count,
        "failed": failed_count,
        "total": len(missed_sessions)
    }