from pathlib import Path
import json

import joblib
import pandas as pd


# =========================================================
# Steward Insights
# Score Current FY2026 P10 Projects
# =========================================================

INPUT_FILE = Path(
    "data/ml/ML_CurrentSnapshot.csv"
)

MODEL_FILE = Path(
    "models/best_regression_final.joblib"
)

METADATA_FILE = Path(
    "models/regression_model_metadata.json"
)

OUTPUT_FILE = Path(
    "data/ml/FY2026_P10_AI_Predictions.csv"
)

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)


# =========================================================
# Load
# =========================================================

df = pd.read_csv(INPUT_FILE)

model = joblib.load(
    MODEL_FILE
)

with open(
    METADATA_FILE,
    "r"
) as f:
    metadata = json.load(f)

feature_columns = metadata[
    "feature_columns"
]


print("Current FY snapshot loaded.")
print(f"Projects: {len(df):,}")


# =========================================================
# Predict Year-End Utilization
# =========================================================

X = df[
    feature_columns
]

df[
    "AI_PredictedUtilization"
] = model.predict(X)


# =========================================================
# Convert Utilization to Predicted Year-End Spend
# =========================================================

df[
    "AI_PredictedYearEndSpend"
] = (
    df["AI_PredictedUtilization"]
    * df["EffectiveBudget"]
)


# =========================================================
# Existing National Office Forecast Utilization
# =========================================================

df[
    "NOForecastUtilization"
] = (
    df["NOForecast"]
    / df["EffectiveBudget"]
)


# =========================================================
# AI vs NO Forecast
#
# Positive:
# AI predicts higher year-end expenditure than NO Forecast
#
# Negative:
# AI predicts lower year-end expenditure than NO Forecast
# =========================================================

df[
    "AI_vs_NO_Forecast"
] = (
    df["AI_PredictedYearEndSpend"]
    - df["NOForecast"]
)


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


df[
    "AI_FinancialHealth"
] = (
    df["AI_PredictedUtilization"]
    .apply(classify_financial_health)
)


# =========================================================
# Save
# =========================================================

df.to_csv(
    OUTPUT_FILE,
    index=False
)


# =========================================================
# Summary
# =========================================================

print("\n========================================")
print("FY2026 P10 AI SCORING COMPLETE")
print("========================================")

print(
    f"Projects scored: "
    f"{len(df):,}"
)

print(
    "\nAI Financial Health:"
)

print(
    df["AI_FinancialHealth"]
    .value_counts()
)

print(
    "\nAverage AI predicted utilization:"
)

print(
    f"{df['AI_PredictedUtilization'].mean():.2%}"
)

print(
    "\nAverage NO Forecast utilization:"
)

print(
    f"{df['NOForecastUtilization'].mean():.2%}"
)

print(
    f"\nSaved to:\n{OUTPUT_FILE}"
)