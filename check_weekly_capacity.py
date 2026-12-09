from datetime import date, timedelta
from algorithms.timetable_generator import (
    get_student_data,
    get_existing_sessions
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

    print("\n", current_date, day_name)

    if day_name not in availability_map:
        print("Unavailable")
        continue

    start, end = availability_map[day_name]

    print("Available:", start, "-", end)

    sessions = get_existing_sessions(4, current_date)

    print("Existing sessions:", sessions)