import joblib

from database.db import get_connection
from ml_engine.feature_extraction import extract_features
from algorithms.prioritization import calculate_priority, get_priority_level


# 1. Load trained Logistic Regression model
model = joblib.load(
    "ml_engine/logistic_regression_model.pkl"
)


def predict_student_topic(student_id, topic_id):

    connection = get_connection()

    try:
        # 2. Extract features from database
        features, missing = extract_features(
            connection=connection,
            student_id=student_id,
            topic_id=topic_id
        )

        # 3. Check missing features
        if features is None:
            return {
                "success": False,
                "missing_features": missing
            }

        # 4. Predict learning risk
        prediction = model.predict(features)[0]

        probability = model.predict_proba(features)[0][1]

        # 5. Get difficulty and exam urgency
        difficulty = features.iloc[0]["topic_difficulty"]
        days_to_exam = features.iloc[0]["days_to_exam"]

        # 6. Calculate topic priority
        priority_score = calculate_priority(
            risk=probability,
            difficulty=difficulty,
            days_to_exam=days_to_exam
        )

        priority_level = get_priority_level(priority_score)

        # 7. Return prediction results
        return {
            "success": True,
            "prediction": int(prediction),
            "risk_probability": float(probability),
            "priority_score": float(priority_score),
            "priority_level": priority_level,
            "imputed_features": missing
        }

    finally:
        connection.close()


# 8. Test the prediction
if __name__ == "__main__":

    result = predict_student_topic(
        student_id=1,
        topic_id=1
    )

    print("\n========== STUDENT LEARNING RISK ==========\n")

    if not result["success"]:

        print("Prediction unavailable.")
        print("Missing features:")

        for feature in result["missing_features"]:
            print("-", feature)

    else:

        print("Prediction:", result["prediction"])

        print(
            "Learning Risk:",
            f"{result['risk_probability'] * 100:.2f}%"
        )

        print(
            "Priority Score:",
            f"{result['priority_score']:.4f}"
        )

        print("Priority Level:", result["priority_level"])