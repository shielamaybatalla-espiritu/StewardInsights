from pathlib import Path
import numpy as np
import pandas as pd


# =========================================================
# Steward Insights
# Build ML Snapshot Dataset
# =========================================================

DATA_DIR = Path("data")
OUTPUT_DIR = DATA_DIR / "ml"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PBAS_FILE = DATA_DIR / "Fact_PBAS.csv"
SPENDING_FILE = DATA_DIR / "Fact_ProjectSpending.csv"
PORTFOLIO_FILE = DATA_DIR / "ProjectPortfolio.csv"


# =========================================================
# Helpers
# =========================================================

def parse_fiscal_year(value):
    text = str(value).strip().upper()
    if text.startswith("FY"):
        text = text[2:]
    return int(text)


def parse_period(value):
    text = str(value).strip().upper()
    if text.startswith("P"):
        text = text[1:]
    return int(text)


def safe_divide(numerator, denominator):
    numerator = pd.to_numeric(numerator, errors="coerce")
    denominator = pd.to_numeric(denominator, errors="coerce")

    return np.where(
        denominator != 0,
        numerator / denominator,
        np.nan
    )


# =========================================================
# Load Data
# =========================================================

pbas = pd.read_csv(PBAS_FILE)
spending = pd.read_csv(SPENDING_FILE)
portfolio = pd.read_csv(PORTFOLIO_FILE)

print("Files loaded successfully.")
print(f"PBAS rows: {len(pbas):,}")
print(f"Spending rows: {len(spending):,}")
print(f"Portfolio rows: {len(portfolio):,}")


# =========================================================
# Detect Actual Spending Field
# =========================================================

if "Cost" in spending.columns:
    cost_column = "Cost"
elif "ActualCost" in spending.columns:
    cost_column = "ActualCost"
else:
    raise ValueError(
        "Fact_ProjectSpending must contain either 'Cost' or 'ActualCost'."
    )


# =========================================================
# Standardize Fiscal Year and Period
# =========================================================

pbas["FiscalYearNum"] = pbas["FiscalYear"].apply(parse_fiscal_year)
pbas["PeriodNum"] = pbas["Period"].apply(parse_period)

spending["FiscalYearNum"] = spending["FiscalYear"].apply(parse_fiscal_year)
spending["PeriodNum"] = spending["Period"].apply(parse_period)


# =========================================================
# Portfolio Attributes
# =========================================================

portfolio["ProjectStartFY"] = pd.to_numeric(
    portfolio["ProjectStartFY"],
    errors="coerce"
)

portfolio["ProjectEndFY"] = pd.to_numeric(
    portfolio["ProjectEndFY"],
    errors="coerce"
)

if "ProjectDuration" not in portfolio.columns:
    portfolio["ProjectDuration"] = (
        portfolio["ProjectEndFY"]
        - portfolio["ProjectStartFY"]
        + 1
    )

portfolio_fields = [
    "ProjectNumber",
    "ProjectStartFY",
    "ProjectEndFY",
    "ProjectDuration"
]

portfolio_ml = portfolio[portfolio_fields].copy()


# =========================================================
# Monthly Actual Spending
# =========================================================

monthly_spending = (
    spending
    .groupby(
        [
            "ProjectNumber",
            "FiscalYearNum",
            "PeriodNum"
        ],
        as_index=False
    )[cost_column]
    .sum()
    .rename(columns={cost_column: "PeriodSpend"})
)

monthly_spending = monthly_spending.sort_values(
    [
        "ProjectNumber",
        "FiscalYearNum",
        "PeriodNum"
    ]
)

monthly_spending["ActualSpendYTD"] = (
    monthly_spending
    .groupby(
        [
            "ProjectNumber",
            "FiscalYearNum"
        ]
    )["PeriodSpend"]
    .cumsum()
)

monthly_spending["PriorPeriodSpend"] = (
    monthly_spending
    .groupby(
        [
            "ProjectNumber",
            "FiscalYearNum"
        ]
    )["PeriodSpend"]
    .shift(1)
)


# =========================================================
# Determine Reporting Position
# =========================================================

CURRENT_FISCAL_YEAR = spending["FiscalYearNum"].max()

CURRENT_PERIOD = (
    spending.loc[
        spending["FiscalYearNum"] == CURRENT_FISCAL_YEAR,
        "PeriodNum"
    ]
    .max()
)

print(
    f"\nCurrent reporting position: "
    f"FY{CURRENT_FISCAL_YEAR} P{CURRENT_PERIOD:02d}"
)


# =========================================================
# Historical Year-End Outcomes
#
# TARGET-ONLY INFORMATION
# Never use these fields as model predictors.
# =========================================================

historical_spending = monthly_spending[
    monthly_spending["FiscalYearNum"] < CURRENT_FISCAL_YEAR
].copy()

year_end_actual = (
    historical_spending
    .groupby(
        [
            "ProjectNumber",
            "FiscalYearNum"
        ],
        as_index=False
    )["PeriodSpend"]
    .sum()
    .rename(columns={"PeriodSpend": "YearEndActual"})
)


# Final budget = effective annual budget at P12
year_end_budget = (
    pbas[
        (pbas["FiscalYearNum"] < CURRENT_FISCAL_YEAR)
        & (pbas["PeriodNum"] == 12)
    ][
        [
            "ProjectNumber",
            "FiscalYearNum",
            "RevisedBudget"
        ]
    ]
    .rename(columns={"RevisedBudget": "YearEndBudget"})
)


year_end_target = year_end_actual.merge(
    year_end_budget,
    on=[
        "ProjectNumber",
        "FiscalYearNum"
    ],
    how="inner"
)

year_end_target["YearEndUtilization"] = safe_divide(
    year_end_target["YearEndActual"],
    year_end_target["YearEndBudget"]
)


# =========================================================
# Feature Engineering Function
# =========================================================

def add_snapshot_features(df):

    result = df.copy()

    # Annual budget effective at observation period
    result["EffectiveBudget"] = result["RevisedBudget"]

    # YTD budget utilization
    result["BudgetUtilization"] = safe_divide(
        result["ActualSpendYTD"],
        result["EffectiveBudget"]
    )

    # Remaining annual budget
    result["RemainingBudget"] = (
        result["EffectiveBudget"]
        - result["ActualSpendYTD"]
    )

    # National Office forecast variance
    # Positive = favorable
    # Negative = projected overspend
    result["ForecastVariance"] = (
        result["EffectiveBudget"]
        - result["NOForecast"]
    )

    result["ForecastVariancePct"] = safe_divide(
        result["ForecastVariance"],
        result["EffectiveBudget"]
    )

    # Change from original approved budget
    result["BudgetRevisionPct"] = safe_divide(
        result["EffectiveBudget"]
        - result["ApprovedBudget"],
        result["ApprovedBudget"]
    )

    # Average monthly spending through observation period
    result["AvgMonthlySpend"] = safe_divide(
        result["ActualSpendYTD"],
        result["PeriodNum"]
    )

    # Month-over-month spending change
    result["SpendChangePct"] = safe_divide(
        result["PeriodSpend"]
        - result["PriorPeriodSpend"],
        result["PriorPeriodSpend"]
    )

    # How much of the NO year-end forecast
    # has already been consumed
    result["ForecastConsumptionPct"] = safe_divide(
        result["ActualSpendYTD"],
        result["NOForecast"]
    )

    # Timing
    result["MonthsElapsed"] = result["PeriodNum"]
    result["MonthsRemaining"] = 12 - result["PeriodNum"]

    # Expected linear utilization at this point in year
    result["ExpectedUtilization"] = (
        result["PeriodNum"] / 12
    )

    # Spending pace relative to linear fiscal-year pace
    # 1.0 = exactly on linear pace
    result["BurnRateIndex"] = safe_divide(
        result["BudgetUtilization"],
        result["ExpectedUtilization"]
    )

    # Project age
    result["ProjectAgeYears"] = (
        result["FiscalYearNum"]
        - result["ProjectStartFY"]
        + 1
    )

    result["ProjectProgressPct"] = safe_divide(
        result["ProjectAgeYears"],
        result["ProjectDuration"]
    )

    # Friendly labels
    result["ObservationPeriod"] = (
        "P"
        + result["PeriodNum"]
        .astype(int)
        .astype(str)
        .str.zfill(2)
    )

    result["FiscalYearLabel"] = (
        "FY"
        + result["FiscalYearNum"]
        .astype(int)
        .astype(str)
    )

    result["ProjectYearKey"] = (
        result["ProjectNumber"].astype(str)
        + "-"
        + result["FiscalYearLabel"]
    )

    result["SnapshotKey"] = (
        result["ProjectYearKey"]
        + "-"
        + result["ObservationPeriod"]
    )

    return result


# =========================================================
# Build Historical Observation Snapshots
#
# P02-P10 only:
# - P01 has no prior period for trend features
# - P11/P12 are unnecessary for our current early-warning use case
# =========================================================

historical_pbas = pbas[
    (pbas["FiscalYearNum"] < CURRENT_FISCAL_YEAR)
    & (pbas["PeriodNum"].between(2, 10))
].copy()

historical_snapshots = historical_pbas.merge(
    monthly_spending[
        [
            "ProjectNumber",
            "FiscalYearNum",
            "PeriodNum",
            "PeriodSpend",
            "ActualSpendYTD",
            "PriorPeriodSpend"
        ]
    ],
    on=[
        "ProjectNumber",
        "FiscalYearNum",
        "PeriodNum"
    ],
    how="inner"
)

historical_snapshots = historical_snapshots.merge(
    portfolio_ml,
    on="ProjectNumber",
    how="left"
)

historical_snapshots = historical_snapshots.merge(
    year_end_target,
    on=[
        "ProjectNumber",
        "FiscalYearNum"
    ],
    how="left"
)

historical_snapshots = add_snapshot_features(
    historical_snapshots
)


# =========================================================
# Build Current FY Snapshot for Future Scoring
# =========================================================

current_pbas = pbas[
    (pbas["FiscalYearNum"] == CURRENT_FISCAL_YEAR)
    & (pbas["PeriodNum"] == CURRENT_PERIOD)
].copy()

current_snapshot = current_pbas.merge(
    monthly_spending[
        [
            "ProjectNumber",
            "FiscalYearNum",
            "PeriodNum",
            "PeriodSpend",
            "ActualSpendYTD",
            "PriorPeriodSpend"
        ]
    ],
    on=[
        "ProjectNumber",
        "FiscalYearNum",
        "PeriodNum"
    ],
    how="inner"
)

current_snapshot = current_snapshot.merge(
    portfolio_ml,
    on="ProjectNumber",
    how="left"
)

current_snapshot = add_snapshot_features(
    current_snapshot
)


# =========================================================
# Validation
# =========================================================

historical_duplicate_count = (
    historical_snapshots["SnapshotKey"]
    .duplicated()
    .sum()
)

current_duplicate_count = (
    current_snapshot["SnapshotKey"]
    .duplicated()
    .sum()
)

if historical_duplicate_count > 0:
    raise ValueError(
        "Duplicate historical SnapshotKey values detected."
    )

if current_duplicate_count > 0:
    raise ValueError(
        "Duplicate current SnapshotKey values detected."
    )


# =========================================================
# Save Outputs
# =========================================================

historical_output = (
    OUTPUT_DIR
    / "ML_HistoricalSnapshots.csv"
)

current_output = (
    OUTPUT_DIR
    / "ML_CurrentSnapshot.csv"
)

historical_snapshots.to_csv(
    historical_output,
    index=False
)

current_snapshot.to_csv(
    current_output,
    index=False
)


# =========================================================
# Quick EDA / QA
# =========================================================

print("\n========================================")
print("ML DATASET CREATED")
print("========================================")

print(
    f"Historical snapshots: "
    f"{len(historical_snapshots):,}"
)

print(
    f"Current snapshots: "
    f"{len(current_snapshot):,}"
)

print(
    "\nHistorical Fiscal Years:",
    sorted(
        historical_snapshots[
            "FiscalYearNum"
        ].unique()
    )
)

print(
    "Observation Periods:",
    sorted(
        historical_snapshots[
            "PeriodNum"
        ].unique()
    )
)

print(
    "\nYear-End Utilization Summary:"
)

print(
    historical_snapshots[
        "YearEndUtilization"
    ].describe()
)

print(
    "\nMissing values with count > 0:"
)

missing = (
    historical_snapshots
    .isna()
    .sum()
)

print(
    missing[
        missing > 0
    ].sort_values(
        ascending=False
    )
)

print(
    f"\nSaved: {historical_output}"
)

print(
    f"Saved: {current_output}"
)