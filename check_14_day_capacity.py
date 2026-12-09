from datetime import date, timedelta

from algorithms.timetable_generator import (
    get_student_data,
    get_existing_sessions,
    find_free_slot
)

student_id = 4

preferences, availability = get_student_data(student_id)

max_daily, preferred, break_minutes = preferences

availability_map = {
    day: (start, end)
    for day, start, end in availability
}

today = date.today()

for offset in range(14):

    current_date = today + timedelta(days=offset)
    day_name = current_date.strftime("%A")

    if day_name not in availability_map:
        continue

    start, end = availability_map[day_name]

    sessions = get_existing_sessions(
        student_id,
        current_date
    )

    print("\nDate:", current_date, day_name)

    print("Existing sessions:", sessions)

    for duration in [45, 30, 15]:

        result = find_free_slot(
            current_date,
            start,
            end,
            duration,
            sessions,
            break_minutes
        )

        print(duration, "minutes:", result)