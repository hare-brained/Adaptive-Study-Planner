
import numpy as np
import pandas as pd

# 1. Make the results reproducible
np.random.seed(42)

# 2. Number of student-topic records
NUM_RECORDS = 5000

# 3. Generate student characteristics
student_ability = np.random.uniform(0.3, 0.95, NUM_RECORDS)
topic_difficulty = np.random.randint(1, 6, NUM_RECORDS)
study_completion_rate = np.random.uniform(0.2, 1.0, NUM_RECORDS)
days_to_exam = np.random.randint(1, 31, NUM_RECORDS)

# 4. Generate previous assessment information
average_previous_score = (
    25
    + 65 * student_ability
    - 3 * (topic_difficulty - 1)
    + 12 * study_completion_rate
    + np.random.normal(0, 7, NUM_RECORDS)
)

average_previous_score = np.clip(
    average_previous_score, 0, 100
)

latest_score = (
    average_previous_score
    + np.random.normal(0, 9, NUM_RECORDS)
)

latest_score = np.clip(latest_score, 0, 100)

score_trend = latest_score - average_previous_score

attempt_count = np.random.randint(1, 7, NUM_RECORDS)

quiz_accuracy = np.clip(
    (average_previous_score / 100)
    + np.random.normal(0, 0.06, NUM_RECORDS),
    0, 1
)

average_response_time = np.clip(
    55 - 0.25 * average_previous_score
    + 5 * (topic_difficulty - 1)
    + np.random.normal(0, 8, NUM_RECORDS),
    5, 120
)

# 5. Simulate the next assessment score
future_score = (
    0.45 * average_previous_score
    + 0.25 * latest_score
    + 12 * study_completion_rate
    - 2.5 * (topic_difficulty - 1)
    - 0.08 * average_response_time
    - 0.10 * (30 - days_to_exam)
    + 20
    + np.random.normal(0, 8, NUM_RECORDS)
)

future_score = np.clip(future_score, 0, 100)

# 6. Create the target label
# 1 = Needs additional attention
# 0 = Does not need additional attention

target = (future_score < 60).astype(int)

# 7. Create the dataset
data = pd.DataFrame({
    "average_previous_score": average_previous_score,
    "latest_score": latest_score,
    "score_trend": score_trend,
    "attempt_count": attempt_count,
    "quiz_accuracy": quiz_accuracy,
    "average_response_time": average_response_time,
    "study_completion_rate": study_completion_rate,
    "topic_difficulty": topic_difficulty,
    "days_to_exam": days_to_exam,
    "future_assessment_score": future_score,
    "target": target
})

# 8. Save the dataset
data.to_csv("data/student_learning_data.csv", index=False)

# 9. Display dataset information
print("Dataset generated successfully!")
print("Number of records:", len(data))

print("\nFirst five records:")
print(data.head())

print("\nTarget distribution:")
print(data["target"].value_counts())

print("\nDataset saved to data/student_learning_data.csv")
