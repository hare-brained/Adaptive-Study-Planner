from algorithms.timetable_generator import (
    detect_missed_sessions,
    auto_reschedule_missed_sessions
)

student_id = 4

print("\nAUTOMATIC RESCHEDULING TEST")
print("=" * 45)

# Step 1: Detect overdue sessions
missed = detect_missed_sessions(student_id)

print("Newly detected missed sessions:", missed)

# Step 2: Automatically reschedule missed sessions
result = auto_reschedule_missed_sessions(student_id)

print("\nRESCHEDULING RESULTS")
print("Total missed:", result["total"])
print("Successfully rescheduled:", result["rescheduled"])
print("Failed:", result["failed"])