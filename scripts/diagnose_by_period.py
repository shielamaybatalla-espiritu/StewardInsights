from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import accuracy_score, f1_score


# =========================================================
# Steward Insights
# Model Performance by Observation Period
# =========================================================

DATA_FILE = Path("data/ml/ML_HistoricalSnapshots_Labeled.csv")
MODEL_FILE = Path("models/best_model_evaluation.joblib")


df = pd.read_csv(DATA_FILE)
model = joblib.load(MODEL_FILE)


# FY2025 is the untouched evaluation year
test_df = df[
    df["FiscalYearNum"] == 2025
].copy()


numeric_features = [
    "EffectiveBudget",
    "ActualSpendYTD",
    "BudgetUtilization",
    "RemainingBudget",
    "NOForecast",
    "ForecastVariance",
    "ForecastVariancePct",
    "BudgetRevisionPct",
    "PeriodSpend",
    "PriorPeriodSpend",
    "AvgMonthlySpend",
    "SpendChangePct",
    "ForecastConsumptionPct",
    "MonthsElapsed",
    "MonthsRemaining",
    "BurnRateIndex",
    "ProjectAgeYears",
    "ProjectDuration",
    "ProjectProgressPct",
]

categorical_features = [
    "RegionName",
    "ContextName",
    "FundingType",
    "ProgramName",
    "SectorName",
]

feature_columns = (
    [c for c in numeric_features if c in df.columns]
    +
    [c for c in categorical_features if c in df.columns]
)


results = []

for period in sorted(test_df["PeriodNum"].unique()):

    period_df = test_df[
        test_df["PeriodNum"] == period
    ].copy()

    X = period_df[feature_columns]
    y = period_df["FinancialHealth"]

    predictions = model.predict(X)

    results.append(
        {
            "Period": f"P{int(period):02d}",
            "Projects": len(period_df),
            "Accuracy": accuracy_score(
                y,
                predictions
            ),
            "MacroF1": f1_score(
                y,
                predictions,
                average="macro"
            ),
        }
    )


results_df = pd.DataFrame(results)

print("\n========================================")
print("MODEL PERFORMANCE BY PERIOD")
print("========================================")

print(
    results_df.to_string(
        index=False,
        formatters={
            "Accuracy": "{:.3f}".format,
            "MacroF1": "{:.3f}".format,
        }
    )
)