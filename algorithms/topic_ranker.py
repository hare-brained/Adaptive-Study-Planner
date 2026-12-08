
import joblib
import pandas as pd

from algorithms.prioritization import (
    calculate_priority,
    get_priority_level
)

# 1. Load the trained ML model
model = joblib.load(
    "ml_engine/logistic_regression_model.pkl"
)

# 2. Define the input feature order
FEATURES = [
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

# 3. Sample topic information
topics = [
    {
        "name": "Memory Management",
        "average_previous_score": 45,
        "latest_score": 40,
        "score_trend": -5,
        "attempt_count": 3,
        "quiz_accuracy": 0.45,
        "average_response_time": 55,
        "study_completion_rate": 0.35,
        "topic_difficulty": 5,
        "days_to_exam": 3
    },
    {
        "name": "Routing",
        "average_previous_score": 75,
        "latest_score": 70,
        "score_trend": -5,
        "attempt_count": 4,
        "quiz_accuracy": 0.75,
        "average_response_time": 30,
        "study_completion_rate": 0.80,
        "topic_difficulty": 3,
        "days_to_exam": 7
    },
    {
        "name": "Normalization",
        "average_previous_score": 60,
        "latest_score": 55,
        "score_trend": -5,
        "attempt_count": 2,
        "quiz_accuracy": 0.60,
        "average_response_time": 40,
        "study_completion_rate": 0.65,
        "topic_difficulty": 4,
        "days_to_exam": 2
    }
]

# 4. Predict and calculate priority for each topic
results = []

for topic in topics:

    # Prepare topic features
    input_data = pd.DataFrame(
        [{feature: topic[feature] for feature in FEATURES}],
        columns=FEATURES
    )

    # Predict probability of needing attention
    risk = model.predict_proba(input_data)[0][1]

    # Calculate priority
    priority = calculate_priority(
        risk,
        topic["topic_difficulty"],
        topic["days_to_exam"]
    )

    level = get_priority_level(priority)

    results.append({
        "Topic": topic["name"],
        "ML Risk": risk,
        "Priority Score": priority,
        "Priority Level": level
    })

# 5. Sort by priority
results.sort(
    key=lambda item: item["Priority Score"],
    reverse=True
)

# 6. Display ranked topics
print("\nADAPTIVE STUDY PRIORITY")
print("=" * 65)

for index, item in enumerate(results, start=1):

    print(f"\nRank: {index}")
    print("Topic:", item["Topic"])
    print("ML Risk:", round(item["ML Risk"], 4))
    print("Priority:", round(item["Priority Score"], 4))
    print("Level:", item["Priority Level"])

print("\nTopic ranking completed!")
