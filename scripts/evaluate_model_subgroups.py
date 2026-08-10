from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    mean_absolute_error,
    mean_squared_error,
)


# =========================================================
# Steward Insights
# Model Evaluation by Business Subgroup
# =========================================================

PREDICTIONS_FILE = Path(
    "outputs/ml/fy2025_regression_predictions.csv"
)

HISTORICAL_FILE = Path(
    "data/ml/ML_HistoricalSnapshots_Labeled.csv"
)

OUTPUT_FILE = Path(
    "outputs/ml/subgroup_model_evaluation.csv"
)

MIN_GROUP_SIZE = 10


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


# =========================================================
# Load
# =========================================================

pred = pd.read_csv(PREDICTIONS_FILE)

historical = pd.read_csv(HISTORICAL_FILE)

source = historical[
    (historical["FiscalYearNum"] == 2025)
    & (historical["PeriodNum"] == 10)
][
    [
        "ProjectNumber",
        "RegionName",
        "ContextName",
        "FundingType",
        "ProgramName",
        "SectorName",
    ]
].drop_duplicates(
    subset=["ProjectNumber"]
)


# Add Region if it was not included in prediction output
pred = pred.drop(
    columns=["RegionName"],
    errors="ignore"
)

df = pred.merge(
    source,
    on="ProjectNumber",
    how="left",
    suffixes=("", "_Source")
)


# Resolve duplicate metadata columns if present
for column in [
    "ContextName",
    "FundingType",
    "ProgramName",
    "SectorName",
]:

    source_column = f"{column}_Source"

    if source_column in df.columns:

        if column not in df.columns:
            df[column] = df[source_column]

        else:
            df[column] = (
                df[column]
                .fillna(df[source_column])
            )

        df = df.drop(
            columns=[source_column]
        )


# =========================================================
# Error Measures
# =========================================================

df["AI_Error"] = (
    df["AI_PredictedUtilization"]
    - df["YearEndUtilization"]
)

df["NO_Error"] = (
    df["NOForecastUtilization"]
    - df["YearEndUtilization"]
)

df["AI_AbsoluteError"] = (
    df["AI_Error"].abs()
)

df["NO_AbsoluteError"] = (
    df["NO_Error"].abs()
)


df["AI_FinancialHealth"] = (
    df["AI_PredictedUtilization"]
    .apply(classify_financial_health)
)


# =========================================================
# Overall Performance
# =========================================================

overall_ai_mae = mean_absolute_error(
    df["YearEndUtilization"],
    df["AI_PredictedUtilization"]
)

overall_no_mae = mean_absolute_error(
    df["YearEndUtilization"],
    df["NOForecastUtilization"]
)

overall_ai_rmse = np.sqrt(
    mean_squared_error(
        df["YearEndUtilization"],
        df["AI_PredictedUtilization"]
    )
)

overall_risk_accuracy = accuracy_score(
    df["FinancialHealth"],
    df["AI_FinancialHealth"]
)


print("\n========================================")
print("OVERALL FY2025 P10 EVALUATION")
print("========================================")

print(
    f"AI MAE:                "
    f"{overall_ai_mae:.4f} "
    f"({overall_ai_mae * 100:.2f} pp)"
)

print(
    f"NO Forecast MAE:       "
    f"{overall_no_mae:.4f} "
    f"({overall_no_mae * 100:.2f} pp)"
)

print(
    f"AI RMSE:               "
    f"{overall_ai_rmse:.4f} "
    f"({overall_ai_rmse * 100:.2f} pp)"
)

print(
    "MAE improvement vs NO: "
    f"{(1 - overall_ai_mae / overall_no_mae):.1%}"
)

print(
    f"Risk classification accuracy: "
    f"{overall_risk_accuracy:.1%}"
)


# =========================================================
# Subgroup Evaluation
# =========================================================

group_dimensions = [
    "ContextName",
    "FundingType",
    "RegionName",
    "ProgramName",
]

results = []


for dimension in group_dimensions:

    for group_name, group in df.groupby(
        dimension,
        dropna=False
    ):

        if len(group) < MIN_GROUP_SIZE:
            continue

        ai_mae = mean_absolute_error(
            group["YearEndUtilization"],
            group["AI_PredictedUtilization"]
        )

        no_mae = mean_absolute_error(
            group["YearEndUtilization"],
            group["NOForecastUtilization"]
        )

        ai_rmse = np.sqrt(
            mean_squared_error(
                group["YearEndUtilization"],
                group["AI_PredictedUtilization"]
            )
        )

        signed_error = (
            group["AI_Error"].mean()
        )

        risk_accuracy = accuracy_score(
            group["FinancialHealth"],
            group["AI_FinancialHealth"]
        )

        improvement = (
            1 - ai_mae / no_mae
            if no_mae != 0
            else np.nan
        )

        results.append(
            {
                "Dimension": dimension,
                "Group": group_name,
                "N": len(group),
                "AI_MAE": ai_mae,
                "AI_MAE_PP": ai_mae * 100,
                "AI_RMSE": ai_rmse,
                "AI_RMSE_PP": ai_rmse * 100,
                "AI_MeanSignedError":
                    signed_error,
                "AI_MeanSignedError_PP":
                    signed_error * 100,
                "NO_MAE": no_mae,
                "NO_MAE_PP": no_mae * 100,
                "MAE_Improvement_vs_NO":
                    improvement,
                "RiskAccuracy":
                    risk_accuracy,
            }
        )


results_df = pd.DataFrame(results)

results_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# =========================================================
# Print Key Dimensions
# =========================================================

for dimension in [
    "ContextName",
    "FundingType",
    "RegionName",
]:

    subset = results_df[
        results_df["Dimension"]
        == dimension
    ].sort_values(
        "AI_MAE"
    )

    print("\n========================================")
    print(dimension.upper())
    print("========================================")

    print(
        subset[
            [
                "Group",
                "N",
                "AI_MAE_PP",
                "NO_MAE_PP",
                "MAE_Improvement_vs_NO",
                "AI_MeanSignedError_PP",
                "RiskAccuracy",
            ]
        ].to_string(
            index=False,
            formatters={
                "AI_MAE_PP":
                    "{:.2f}".format,

                "NO_MAE_PP":
                    "{:.2f}".format,

                "MAE_Improvement_vs_NO":
                    "{:.1%}".format,

                "AI_MeanSignedError_PP":
                    "{:+.2f}".format,

                "RiskAccuracy":
                    "{:.1%}".format,
            }
        )
    )


print("\n========================================")
print("SUBGROUP EVALUATION COMPLETE")
print("========================================")

print(
    f"Saved to:\n{OUTPUT_FILE}"
)