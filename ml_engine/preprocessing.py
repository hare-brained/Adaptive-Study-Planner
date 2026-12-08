
import pandas as pd

from sklearn.model_selection import train_test_split

# 1. Load the dataset
data = pd.read_csv("data/student_learning_data.csv")

print("Dataset loaded successfully!")
print("Dataset shape:", data.shape)

# 2. Define input features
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

# 3. Separate X and y
X = data[FEATURES]
y = data["target"]

print("\nInput feature shape:", X.shape)
print("Target shape:", y.shape)

# 4. Divide into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# 5. Display split information
print("\nTraining records:", len(X_train))
print("Testing records:", len(X_test))

print("\nTraining target distribution:")
print(y_train.value_counts(normalize=True))

print("\nTesting target distribution:")
print(y_test.value_counts(normalize=True))

# 6. Save the prepared datasets
train_data = X_train.copy()
train_data["target"] = y_train

test_data = X_test.copy()
test_data["target"] = y_test

train_data.to_csv("data/train_data.csv", index=False)
test_data.to_csv("data/test_data.csv", index=False)

print("\nPreprocessing completed successfully!")
