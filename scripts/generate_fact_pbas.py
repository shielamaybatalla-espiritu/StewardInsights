"""
Steward Insights
generate_fact_pbas.py

Generates Fact_PBAS as a monthly planning and budget snapshot.

Grain:
    Project x Fiscal Year x Fiscal Period

Scope:
- Planning, budget, and forecast data only
- No Actual Expenditure
- Fiscal year runs from October to September
- Fact data stops at CURRENT_FISCAL_YEAR from master_data.py
- Approved Budget is annual
- Revised Budget takes effect in P09 and remains through P12
- NO Forecast is a monthly National Office year-end forecast
"""

from __future__ import annotations

import random
from calendar import monthrange
from pathlib import Path

import pandas as pd

from master_data import (
    CURRENT_FISCAL_YEAR,
    PROGRAMS,
    validate_master_data,
)


# ======================================================
# Configuration
# ======================================================

RANDOM_SEED = 42
REVISION_PERIOD = 9

# ======================================================
# Project Paths
# ======================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

INPUT_FILE = DATA_DIR / "ProjectPortfolio.csv"
OUTPUT_FILE = DATA_DIR / "Fact_PBAS.csv"


# ======================================================
# Synthetic Financial Assumptions
# ======================================================

FUNDING_BUDGET_RANGES = {
    "Child Sponsorship": (500_000, 2_000_000),
    "Grants": (1_500_000, 6_000_000),
    "Private Non-Sponsorship": (750_000, 3_500_000),
    "Disaster Response": (2_000_000, 8_000_000),
}

CONTEXT_BUDGET_MULTIPLIERS = {
    "Development": 1.00,
    "Fragile": 1.10,
    "Emergency": 1.25,
}

PROGRAM_BUDGET_MULTIPLIERS = {
    "Education": 1.00,
    "Health & Nutrition": 1.15,
    "WASH": 1.10,
    "Child Protection": 0.90,
    "Livelihoods": 1.00,
    "Disaster Risk Reduction": 1.15,
    "Economic Development": 1.05,
    "Community Development": 0.95,
    "Sponsorship Operations": 0.85,
    "Emergency Response": 1.35,
    "Advocacy": 0.75,
    "Faith & Development": 0.75,
    "Gender Equality": 0.85,
    "Climate Resilience": 1.10,
    "Early Childhood Development": 0.90,
}

CONTEXT_REVISION_RANGES = {
    "Development": (0.98, 1.05),
    "Fragile": (0.97, 1.08),
    "Emergency": (1.02, 1.12),
}

CONTEXT_FORECAST_ERROR = {
    "Development": 0.03,
    "Fragile": 0.07,
    "Emergency": 0.12,
}


# ======================================================
# Required Input Columns
# ======================================================

REQUIRED_PORTFOLIO_COLUMNS = {
    "ProjectNumber",
    "ProjectName",
    "OfficeCode",
    "OfficeName",
    "RegionCode",
    "RegionName",
    "ContextCode",
    "ContextName",
    "SupportOfficeCode",
    "SupportOfficeName",
    "FundingCode",
    "FundingType",
    "ProgramCode",
    "ProgramName",
    "SectorCode",
    "SectorName",
    "ProjectStartFY",
    "ProjectEndFY",
}


# ======================================================
# Helpers
# ======================================================

def round_to_thousand(value: float) -> int:
    """Round a synthetic financial amount to the nearest thousand."""
    return int(round(value, -3))


def fiscal_period_end_date(fiscal_year: int, period: int) -> str:
    """Return the month-end date for an October-to-September fiscal year."""
    if not 1 <= period <= 12:
        raise ValueError(
            f"Fiscal period must be between 1 and 12. Received: {period}"
        )

    if period <= 3:
        calendar_year = fiscal_year - 1
        calendar_month = period + 9
    else:
        calendar_year = fiscal_year
        calendar_month = period - 3

    last_day = monthrange(calendar_year, calendar_month)[1]

    return (
        f"{calendar_year:04d}-"
        f"{calendar_month:02d}-"
        f"{last_day:02d}"
    )


def validate_program_multiplier_coverage() -> None:
    """Ensure every Program in master_data.py has one configured multiplier."""
    master_programs = {
        program["ProgramName"]
        for program in PROGRAMS
    }
    configured_programs = set(PROGRAM_BUDGET_MULTIPLIERS)

    missing = sorted(master_programs - configured_programs)
    extra = sorted(configured_programs - master_programs)

    if missing or extra:
        messages = []

        if missing:
            messages.append(f"Missing Program multipliers: {missing}")

        if extra:
            messages.append(f"Unknown Program multipliers: {extra}")

        raise ValueError(" | ".join(messages))


def validate_portfolio(portfolio: pd.DataFrame) -> None:
    """Validate ProjectPortfolio.csv before generation."""
    missing_columns = sorted(
        REQUIRED_PORTFOLIO_COLUMNS - set(portfolio.columns)
    )

    if missing_columns:
        raise ValueError(
            "ProjectPortfolio.csv is missing required columns: "
            + ", ".join(missing_columns)
        )

    if portfolio.empty:
        raise ValueError("ProjectPortfolio.csv contains no rows.")

    if portfolio["ProjectNumber"].duplicated().any():
        raise ValueError(
            "ProjectPortfolio.csv contains duplicate ProjectNumber values."
        )

    invalid_years = portfolio[
        portfolio["ProjectStartFY"] > portfolio["ProjectEndFY"]
    ]

    if not invalid_years.empty:
        raise ValueError(
            "ProjectPortfolio.csv contains ProjectStartFY values later "
            "than ProjectEndFY."
        )

    valid_programs = {
        program["ProgramName"]
        for program in PROGRAMS
    }
    unknown_programs = sorted(
        set(portfolio["ProgramName"].dropna()) - valid_programs
    )

    if unknown_programs:
        raise ValueError(
            "ProjectPortfolio.csv contains ProgramName values not found "
            f"in master_data.py: {unknown_programs}"
        )


def generate_approved_budget(
    project: pd.Series,
    rng: random.Random,
) -> int:
    """Generate one annual Approved Budget."""
    funding_type = str(project["FundingType"])
    context_name = str(project["ContextName"])
    program_name = str(project["ProgramName"])

    if funding_type not in FUNDING_BUDGET_RANGES:
        raise ValueError(f"Unsupported FundingType: {funding_type!r}")

    if context_name not in CONTEXT_BUDGET_MULTIPLIERS:
        raise ValueError(f"Unsupported ContextName: {context_name!r}")

    if program_name not in PROGRAM_BUDGET_MULTIPLIERS:
        raise ValueError(f"Unsupported ProgramName: {program_name!r}")

    low, high = FUNDING_BUDGET_RANGES[funding_type]
    base_budget = rng.randint(low, high)

    approved_budget = (
        base_budget
        * CONTEXT_BUDGET_MULTIPLIERS[context_name]
        * PROGRAM_BUDGET_MULTIPLIERS[program_name]
    )

    return round_to_thousand(approved_budget)


def generate_revised_budget(
    approved_budget: int,
    context_name: str,
    rng: random.Random,
) -> int:
    """Generate the annual Revised Budget that becomes effective in P09."""
    if context_name not in CONTEXT_REVISION_RANGES:
        raise ValueError(f"Unsupported ContextName: {context_name!r}")

    low, high = CONTEXT_REVISION_RANGES[context_name]
    multiplier = rng.uniform(low, high)

    return max(
        0,
        round_to_thousand(approved_budget * multiplier),
    )


def generate_no_forecast(
    effective_budget: int,
    context_name: str,
    period: int,
    rng: random.Random,
) -> int:
    """Generate a monthly National Office year-end forecast."""
    if context_name not in CONTEXT_FORECAST_ERROR:
        raise ValueError(f"Unsupported ContextName: {context_name!r}")

    base_error = CONTEXT_FORECAST_ERROR[context_name]

    remaining_share = (13 - period) / 12
    period_error = max(
        base_error * remaining_share,
        base_error * 0.25,
    )

    forecast_error = rng.uniform(-period_error, period_error)

    return max(
        0,
        round_to_thousand(
            effective_budget * (1 + forecast_error)
        ),
    )


# ======================================================
# Validation
# ======================================================

def validate_fact_pbas(fact: pd.DataFrame) -> None:
    """Validate the generated Fact_PBAS before export."""
    if fact.empty:
        raise ValueError("Fact_PBAS generation produced no rows.")

    grain = ["ProjectNumber", "FiscalYear", "Period"]

    if fact.duplicated(subset=grain).any():
        raise ValueError(
            "Duplicate Project x Fiscal Year x Fiscal Period records detected."
        )

    period_counts = (
        fact.groupby(
            ["ProjectNumber", "FiscalYear"],
            observed=True,
        )["Period"]
        .nunique()
    )

    if not period_counts.eq(12).all():
        raise ValueError(
            "Each active Project and Fiscal Year must contain 12 periods."
        )

    if fact["FiscalYearNumber"].max() > CURRENT_FISCAL_YEAR:
        raise ValueError(
            f"Fact_PBAS contains years beyond FY{CURRENT_FISCAL_YEAR}."
        )

    before_revision = fact["FiscalPeriodNumber"] < REVISION_PERIOD

    if not (
        fact.loc[before_revision, "ApprovedBudget"]
        == fact.loc[before_revision, "RevisedBudget"]
    ).all():
        raise ValueError(
            "RevisedBudget must equal ApprovedBudget before P09."
        )

    approved_budget_counts = (
        fact.groupby(
            ["ProjectNumber", "FiscalYear"],
            observed=True,
        )["ApprovedBudget"]
        .nunique()
    )

    if not approved_budget_counts.eq(1).all():
        raise ValueError(
            "ApprovedBudget must remain constant within each Project-Year."
        )



# ======================================================
# Generator
# ======================================================

def generate_fact_pbas(
    input_file: Path = INPUT_FILE,
    output_file: Path = OUTPUT_FILE,
) -> pd.DataFrame:
    """Generate and export Fact_PBAS."""
    validate_master_data()
    validate_program_multiplier_coverage()

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input file not found: {input_file.resolve()}"
        )

    portfolio = pd.read_csv(input_file)
    validate_portfolio(portfolio)

    rng = random.Random(RANDOM_SEED)
    rows: list[dict[str, object]] = []

    for _, project in portfolio.iterrows():
        project_start_fy = int(project["ProjectStartFY"])
        project_end_fy = min(
            int(project["ProjectEndFY"]),
            CURRENT_FISCAL_YEAR,
        )

        if project_start_fy > CURRENT_FISCAL_YEAR:
            continue

        for fiscal_year in range(
            project_start_fy,
            project_end_fy + 1,
        ):
            approved_budget = generate_approved_budget(
                project=project,
                rng=rng,
            )

            revised_budget_from_p09 = generate_revised_budget(
                approved_budget=approved_budget,
                context_name=str(project["ContextName"]),
                rng=rng,
            )

            for period in range(1, 13):
                revised_budget = (
                    approved_budget
                    if period < REVISION_PERIOD
                    else revised_budget_from_p09
                )

                no_forecast = generate_no_forecast(
                    effective_budget=revised_budget,
                    context_name=str(project["ContextName"]),
                    period=period,
                    rng=rng,
                )

                rows.append(
                    {
                        "Date": fiscal_period_end_date(
                            fiscal_year,
                            period,
                        ),
                        "FiscalYear": f"FY{fiscal_year}",
                        "FiscalYearNumber": fiscal_year,
                        "Period": f"P{period:02d}",
                        "FiscalPeriodNumber": period,
                        "ProjectNumber": project["ProjectNumber"],
                        "ProjectName": project["ProjectName"],
                        "OfficeCode": project["OfficeCode"],
                        "OfficeName": project["OfficeName"],
                        "RegionCode": project["RegionCode"],
                        "RegionName": project["RegionName"],
                        "ContextCode": project["ContextCode"],
                        "ContextName": project["ContextName"],
                        "SupportOfficeCode": project["SupportOfficeCode"],
                        "SupportOfficeName": project["SupportOfficeName"],
                        "FundingCode": project["FundingCode"],
                        "FundingType": project["FundingType"],
                        "ProgramCode": project["ProgramCode"],
                        "ProgramName": project["ProgramName"],
                        "SectorCode": project["SectorCode"],
                        "SectorName": project["SectorName"],
                        "ApprovedBudget": approved_budget,
                        "RevisedBudget": revised_budget,
                        "NOForecast": no_forecast,
                    }
                )

    fact = pd.DataFrame(rows)
    validate_fact_pbas(fact)

    fact = fact.drop(
        columns=[
            "FiscalYearNumber",
            "FiscalPeriodNumber",
        ]
    )

    output_file.parent.mkdir(parents=True, exist_ok=True)
    fact.to_csv(output_file, index=False)

    return fact


# ======================================================
# Run
# ======================================================

if __name__ == "__main__":
    fact_pbas = generate_fact_pbas()

    project_year_count = (
        fact_pbas[
            ["ProjectNumber", "FiscalYear"]
        ]
        .drop_duplicates()
        .shape[0]
    )

    print("Generating Fact_PBAS...")
    print(fact_pbas.head())
    print(f"\nGenerated {len(fact_pbas):,} rows.")
    print(
        "Project-Fiscal Year combinations: "
        f"{project_year_count:,}"
    )
    print(
        "Fiscal years: "
        f"{fact_pbas['FiscalYear'].min()} to "
        f"{fact_pbas['FiscalYear'].max()}"
    )
    print(
        "Fact_PBAS.csv created successfully at: "
        f"{OUTPUT_FILE.resolve()}"
    )
