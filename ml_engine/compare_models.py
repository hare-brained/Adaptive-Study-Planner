
import pandas as pd
import joblib

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score
)

# 1. Load test dataset
test_data = pd.read_csv("data/test_data.csv")

X_test = test_data.drop(columns=["target"])
y_test = test_data["target"]

# 2. Load all three trained models
models = {
    "Decision Tree": joblib.load(
        "ml_engine/decision_tree_model.pkl"
    ),
    "Random Forest": joblib.load(
        "ml_engine/random_forest_model.pkl"
    ),
    "Logistic Regression": joblib.load(
        "ml_engine/logistic_regression_model.pkl"
    )
}

# 3. Evaluate each model
results = []

for name, model in models.items():

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    results.append({
        "Model": name,
        "Accuracy": accuracy_score(y_test, predictions),
        "Precision": precision_score(
            y_test, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y_test, predictions, zero_division=0
        ),
        "F1 Score": f1_score(
            y_test, predictions, zero_division=0
        ),
        "ROC-AUC": roc_auc_score(y_test, probabilities)
    })

# 4. Display comparison
comparison = pd.DataFrame(results)

print("\nMODEL COMPARISON")
print(comparison.round(4).to_string(index=False))

# 5. Save comparison results
comparison.to_csv(
    "data/model_comparison.csv",
    index=False
)

print("\nComparison saved to data/model_comparison.csv")
