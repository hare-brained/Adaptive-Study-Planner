from datetime import date
from algorithms.timetable_generator import (
    get_student_data,
    get_existing_sessions,
    find_free_slot
)

preferences, availability = get_student_data(4)

print("Today:", date.today())
print("\nAvailability:")

today_name = date.today().strftime("%A")

for day, start, end in availability:

    if day == today_name:

        print("Available:", start, "-", end)

        sessions = get_existing_sessions(4, date.today())

        print("\nExisting sessions:")
        print(sessions)

        result = find_free_slot(
            date.today(),
            start,
            end,
            30,
            sessions,
            preferences[2]
        )

        print("\nAvailable 30-minute slot:", result)
