from datetime import date, timedelta, datetime
from algorithms.timetable_generator import (
    get_student_data,
    get_existing_sessions,
    find_free_slot
)

preferences, availability = get_student_data(4)

availability_map = {
    day: (start, end)
    for day, start, end in availability
}

today = date.today()

for offset in range(7):

    current_date = today + timedelta(days=offset)
    day_name = current_date.strftime("%A")

    if day_name not in availability_map:
        continue

    start, end = availability_map[day_name]

    sessions = get_existing_sessions(4, current_date)

    print("\n", day_name, current_date)

    for duration in [45, 30, 15]:

        result = find_free_slot(
            current_date,
            start,
            end,
            duration,
            sessions,
            preferences[2]
        )

        print(duration, "minutes:", result)