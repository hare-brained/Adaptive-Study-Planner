from database.db import get_connection
from ml_engine.feature_extraction import extract_features

connection = get_connection()

features, missing = extract_features(
    connection=connection,
    student_id=1,
    topic_id=1,
    quiz_accuracy=0.6667,
    days_to_exam=12
)

print("\n========== PERFORMANCE ANALYSIS ==========\n")

if features is not None:
   for name, value in features.iloc[0].items():
    print(f"{name}: {value}")

print("\n========== MISSING FEATURES ==========\n")

if missing:
    for feature in missing:
        print("-", feature)
else:
    print("All features are available.")

connection.close()