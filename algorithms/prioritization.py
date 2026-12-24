
import math


def calculate_priority(risk, difficulty, days_to_exam):

    # Normalize topic difficulty (1 to 5)
    normalized_difficulty = (difficulty - 1) / 4

    # Normalize exam urgency (0 to 1)
    try:
        days_to_exam = float(days_to_exam)
    except (TypeError, ValueError):
        days_to_exam = float("nan")

    urgency = (
        1 - min(max(days_to_exam, 0), 30) / 30
        if math.isfinite(days_to_exam)
        else 0
    )

    # Calculate final priority
    priority = (
        0.60 * risk
        + 0.20 * normalized_difficulty
        + 0.20 * urgency
    )

    return priority

def get_priority_level(priority):

    if priority >= 0.70:
        return "HIGH"

    elif priority >= 0.40:
        return "MEDIUM"

    else:
        return "LOW"

# Example demonstration
risk = 0.9955
difficulty = 5
days_to_exam = 3

priority = calculate_priority(
    risk,
    difficulty,
    days_to_exam
)

level = get_priority_level(priority)

print("TOPIC PRIORITIZATION")
print("--------------------")
print("ML Risk:", round(risk, 4))
print("Priority Score:", round(priority, 4))
print("Priority Level:", level)