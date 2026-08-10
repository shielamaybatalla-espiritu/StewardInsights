from pathlib import Path

import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)


# =========================================================
# Steward Insights
# Evaluate Risk Classification from Regression Predictions
# =========================================================

INPUT_FILE = Path(
    "outputs/ml/fy2025_regression_predictions.csv"
)


# =========================================================
# Load Predictions
# =========================================================

df = pd.read_csv(INPUT_FILE)


# =========================================================
# Financial Health Business Rules
# =========================================================

def classify_financial_health(utilization):

    if 0.95 <= utilization <= 1.02:
        return "On Track"

    if (
        0.90 <= utilization < 0.95
        or
        1.02 < utilization <= 1.05
    ):
        return "Needs Review"

    return "High Financial Risk"


df["AI_FinancialHealth"] = (
    df["AI_PredictedUtilization"]
    .apply(classify_financial_health)
)


# =========================================================
# Evaluation
# =========================================================

actual = df["FinancialHealth"]
predicted = df["AI_FinancialHealth"]

accuracy = accuracy_score(
    actual,
    predicted
)

macro_f1 = f1_score(
    actual,
    predicted,
    average="macro"
)

weighted_f1 = f1_score(
    actual,
    predicted,
    average="weighted"
)


print("\n========================================")
print("REGRESSION-DERIVED RISK PERFORMANCE")
print("========================================")

print(f"Accuracy:    {accuracy:.3f}")
print(f"Macro F1:    {macro_f1:.3f}")
print(f"Weighted F1: {weighted_f1:.3f}")


class_order = [
    "On Track",
    "Needs Review",
    "High Financial Risk",
]


print("\nClassification Report:")

print(
    classification_report(
        actual,
        predicted,
        labels=class_order,
        zero_division=0
    )
)


print("\nConfusion Matrix:")

matrix = confusion_matrix(
    actual,
    predicted,
    labels=class_order
)

matrix_df = pd.DataFrame(
    matrix,
    index=class_order,
    columns=class_order
)

print(matrix_df)


# =========================================================
# Save
# =========================================================

OUTPUT_FILE = Path(
    "outputs/ml/fy2025_regression_risk_predictions.csv"
)

df.to_csv(
    OUTPUT_FILE,
    index=False
)

print(
    f"\nSaved to: {OUTPUT_FILE}"
)