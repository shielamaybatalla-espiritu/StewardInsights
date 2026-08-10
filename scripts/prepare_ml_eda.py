from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# =========================================================
# Steward Insights
# Target Definition + Essential EDA
# =========================================================

DATA_DIR = Path("data")
ML_DIR = DATA_DIR / "ml"

OUTPUT_DIR = Path("outputs") / "eda"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = ML_DIR / "ML_HistoricalSnapshots.csv"
OUTPUT_FILE = ML_DIR / "ML_HistoricalSnapshots_Labeled.csv"


# =========================================================
# Load Data
# =========================================================

df = pd.read_csv(INPUT_FILE)

print("Historical ML dataset loaded.")
print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns):,}")


# =========================================================
# Target Definition
#
# Approved Financial Health thresholds:
#
# On Track:
#   95% <= Year-End Utilization <= 102%
#
# Needs Review:
#   90% <= Utilization < 95%
#   OR
#   102% < Utilization <= 105%
#
# High Financial Risk:
#   Utilization < 90%
#   OR
#   Utilization > 105%
# =========================================================

def classify_financial_health(utilization):

    if pd.isna(utilization):
        return np.nan

    if 0.95 <= utilization <= 1.02:
        return "On Track"

    if (
        (0.90 <= utilization < 0.95)
        or
        (1.02 < utilization <= 1.05)
    ):
        return "Needs Review"

    return "High Financial Risk"


df["FinancialHealth"] = (
    df["YearEndUtilization"]
    .apply(classify_financial_health)
)


# =========================================================
# Basic QA
# =========================================================

print("\n========================================")
print("DATA QUALITY")
print("========================================")

print(f"Duplicate SnapshotKey values: {df['SnapshotKey'].duplicated().sum():,}")

missing = df.isna().sum()
missing = missing[missing > 0]

print("\nMissing values:")
if len(missing) == 0:
    print("None")
else:
    print(missing.sort_values(ascending=False))


# =========================================================
# Target Distribution
# =========================================================

class_order = [
    "On Track",
    "Needs Review",
    "High Financial Risk"
]

snapshot_distribution = (
    df["FinancialHealth"]
    .value_counts()
    .reindex(class_order)
    .fillna(0)
    .astype(int)
)

snapshot_pct = (
    df["FinancialHealth"]
    .value_counts(normalize=True)
    .reindex(class_order)
    .fillna(0)
    * 100
)


print("\n========================================")
print("FINANCIAL HEALTH TARGET")
print("========================================")

for label in class_order:
    print(
        f"{label}: "
        f"{snapshot_distribution[label]:,} "
        f"({snapshot_pct[label]:.1f}%)"
    )


# =========================================================
# Unique Project-Year Distribution
#
# This avoids counting the same year-end outcome once
# for every observation period.
# =========================================================

project_year = (
    df[
        [
            "ProjectNumber",
            "FiscalYearNum",
            "YearEndUtilization",
            "FinancialHealth"
        ]
    ]
    .drop_duplicates(
        subset=[
            "ProjectNumber",
            "FiscalYearNum"
        ]
    )
)

project_year_distribution = (
    project_year["FinancialHealth"]
    .value_counts()
    .reindex(class_order)
    .fillna(0)
    .astype(int)
)

project_year_pct = (
    project_year["FinancialHealth"]
    .value_counts(normalize=True)
    .reindex(class_order)
    .fillna(0)
    * 100
)

print("\nUnique Project-Year outcomes:")

for label in class_order:
    print(
        f"{label}: "
        f"{project_year_distribution[label]:,} "
        f"({project_year_pct[label]:.1f}%)"
    )


# =========================================================
# Numeric Feature Summary
# =========================================================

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
    "YearEndUtilization"
]

numeric_features = [
    column
    for column in numeric_features
    if column in df.columns
]

summary = (
    df[numeric_features]
    .describe()
    .transpose()
)

summary.to_csv(
    OUTPUT_DIR / "numeric_feature_summary.csv"
)


# =========================================================
# Correlation Matrix
# =========================================================

correlation = (
    df[numeric_features]
    .corr()
)

correlation.to_csv(
    OUTPUT_DIR / "correlation_matrix.csv"
)

target_correlations = (
    correlation["YearEndUtilization"]
    .drop("YearEndUtilization")
    .abs()
    .sort_values(ascending=False)
)

print("\n========================================")
print("TOP CORRELATIONS WITH YEAR-END UTILIZATION")
print("========================================")

print(
    target_correlations
    .head(10)
    .round(3)
)


# =========================================================
# Financial Health by Observation Period
# =========================================================

period_health = (
    pd.crosstab(
        df["ObservationPeriod"],
        df["FinancialHealth"],
        normalize="index"
    )
    * 100
)

period_health = (
    period_health
    .reindex(columns=class_order)
    .fillna(0)
)

period_health.to_csv(
    OUTPUT_DIR / "financial_health_by_period.csv"
)


# =========================================================
# Financial Health by Context
# =========================================================

if "ContextName" in df.columns:

    context_health = (
        pd.crosstab(
            df["ContextName"],
            df["FinancialHealth"],
            normalize="index"
        )
        * 100
    )

    context_health = (
        context_health
        .reindex(columns=class_order)
        .fillna(0)
    )

    context_health.to_csv(
        OUTPUT_DIR / "financial_health_by_context.csv"
    )


# =========================================================
# Financial Health by Funding Type
# =========================================================

if "FundingType" in df.columns:

    funding_health = (
        pd.crosstab(
            df["FundingType"],
            df["FinancialHealth"],
            normalize="index"
        )
        * 100
    )

    funding_health = (
        funding_health
        .reindex(columns=class_order)
        .fillna(0)
    )

    funding_health.to_csv(
        OUTPUT_DIR / "financial_health_by_funding.csv"
    )


# =========================================================
# Visual 1
# Year-End Utilization Distribution
# =========================================================

plt.figure(figsize=(9, 5))

plt.hist(
    project_year["YearEndUtilization"],
    bins=25,
    edgecolor="black"
)

plt.axvline(
    0.90,
    linestyle="--",
    label="90%"
)

plt.axvline(
    0.95,
    linestyle="--",
    label="95%"
)

plt.axvline(
    1.02,
    linestyle="--",
    label="102%"
)

plt.axvline(
    1.05,
    linestyle="--",
    label="105%"
)

plt.title(
    "Historical Year-End Budget Utilization"
)

plt.xlabel(
    "Year-End Utilization"
)

plt.ylabel(
    "Project-Year Count"
)

plt.legend()

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR
    / "year_end_utilization_distribution.png",
    dpi=150
)

plt.close()


# =========================================================
# Visual 2
# Financial Health Distribution
# =========================================================

plt.figure(figsize=(8, 5))

project_year_distribution.plot(
    kind="bar"
)

plt.title(
    "Financial Health Class Distribution"
)

plt.xlabel(
    "Financial Health"
)

plt.ylabel(
    "Project-Year Count"
)

plt.xticks(
    rotation=0
)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR
    / "financial_health_distribution.png",
    dpi=150
)

plt.close()


# =========================================================
# Visual 3
# Budget Utilization at Observation Period vs Year-End
# =========================================================

plt.figure(figsize=(8, 6))

plt.scatter(
    df["BudgetUtilization"],
    df["YearEndUtilization"],
    alpha=0.25
)

plt.title(
    "Current Budget Utilization vs Year-End Utilization"
)

plt.xlabel(
    "Budget Utilization at Observation Period"
)

plt.ylabel(
    "Year-End Utilization"
)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR
    / "current_vs_year_end_utilization.png",
    dpi=150
)

plt.close()


# =========================================================
# Save Labeled Dataset
# =========================================================

df.to_csv(
    OUTPUT_FILE,
    index=False
)


# =========================================================
# Final Output
# =========================================================

print("\n========================================")
print("EDA COMPLETE")
print("========================================")

print(
    f"Historical labeled snapshots: "
    f"{len(df):,}"
)

print(
    f"Unique Project-Year outcomes: "
    f"{len(project_year):,}"
)

print(
    f"\nSaved labeled dataset:\n"
    f"{OUTPUT_FILE}"
)

print(
    f"\nEDA outputs saved to:\n"
    f"{OUTPUT_DIR}"
)