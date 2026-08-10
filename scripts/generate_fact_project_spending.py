"""
Steward Insights
generate_fact_project_spending.py

Generates Fact_ProjectSpending as monthly actual project expenditure.

Grain:
    Project x Fiscal Year x Fiscal Period x Cost Category

Scope:
- Actual expenditure only
- Fiscal year runs from October to September
- Historical years FY2022-FY2025 include P01-P12
- Current year FY2026 includes P01-P10 only
- Annual expenditure is generated once per Project-Year
- Annual expenditure is distributed across fiscal periods
- Monthly expenditure is allocated across Cost Categories
- Spending profile is independent from the PBAS forecast pattern
"""

from __future__ import annotations

import random
from calendar import monthrange
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from master_data import (
    COST_CATEGORIES,
    CURRENT_FISCAL_YEAR,
    PROGRAMS,
    validate_master_data,
)


# ======================================================
# Configuration
# ======================================================

RANDOM_SEED = 42
CURRENT_FISCAL_PERIOD = 10
ROUNDING_DECIMALS = 2
RECONCILIATION_TOLERANCE = 0.05

HISTORICAL_PERIODS = tuple(range(1, 13))
CURRENT_YEAR_PERIODS = tuple(range(1, CURRENT_FISCAL_PERIOD + 1))


# ======================================================
# Project Paths
# ======================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

INPUT_FILE = DATA_DIR / "Fact_PBAS.csv"
OUTPUT_FILE = DATA_DIR / "Fact_ProjectSpending.csv"
AUDIT_OUTPUT_FILE = DATA_DIR / "ProjectSpending_GenerationAudit.csv"


# ======================================================
# Required Input Columns
# ======================================================

REQUIRED_PBAS_COLUMNS = {
    "Date",
    "FiscalYear",
    "Period",
    "ProjectNumber",
    "ProjectName",
    "OfficeCode",
    "OfficeName",
    "RegionCode",
    "RegionName",
    "ContextCode",
    "ContextName",
    "FundingCode",
    "FundingType",
    "ProgramCode",
    "ProgramName",
    "SectorCode",
    "SectorName",
    "ApprovedBudget",
    "RevisedBudget",
}


# ======================================================
# Synthetic Spending Assumptions
# ======================================================

# One spending behaviour is assigned per Project-Year.
SPENDING_PROFILE_WEIGHTS = {
    "Even": 35,
    "FrontLoaded": 20,
    "BackLoaded": 25,
    "Seasonal": 10,
    "Volatile": 10,
}

# One budget outcome is assigned per Project-Year.
BUDGET_OUTCOME_WEIGHTS = {
    "Under": 45,
    "On": 30,
    "Over": 25,
}

# Annual utilization ranges against the final annual Revised Budget.
BUDGET_OUTCOME_RANGES = {
    "Under": (0.82, 0.97),
    "On": (0.98, 1.02),
    "Over": (1.03, 1.12),
}

# Context affects the likelihood of spending profiles.
CONTEXT_PROFILE_WEIGHTS = {
    "Development": {
        "Even": 50,
        "FrontLoaded": 15,
        "BackLoaded": 20,
        "Seasonal": 10,
        "Volatile": 5,
    },
    "Fragile": {
        "Even": 30,
        "FrontLoaded": 20,
        "BackLoaded": 25,
        "Seasonal": 10,
        "Volatile": 15,
    },
    "Emergency": {
        "Even": 15,
        "FrontLoaded": 30,
        "BackLoaded": 15,
        "Seasonal": 5,
        "Volatile": 35,
    },
}

# Context affects budget outcomes without forcing deterministic results.
CONTEXT_OUTCOME_WEIGHTS = {
    "Development": {
        "Under": 45,
        "On": 40,
        "Over": 15,
    },
    "Fragile": {
        "Under": 50,
        "On": 25,
        "Over": 25,
    },
    "Emergency": {
        "Under": 25,
        "On": 20,
        "Over": 55,
    },
}

# Funding Type influences spending timing.
FUNDING_PROFILE_ADJUSTMENTS = {
    "Child Sponsorship": {
        "Even": 15,
        "FrontLoaded": 0,
        "BackLoaded": 0,
        "Seasonal": 5,
        "Volatile": -5,
    },
    "Grants": {
        "Even": 0,
        "FrontLoaded": 0,
        "BackLoaded": 10,
        "Seasonal": 0,
        "Volatile": 0,
    },
    "Private Non-Sponsorship": {
        "Even": 5,
        "FrontLoaded": 0,
        "BackLoaded": 0,
        "Seasonal": 0,
        "Volatile": 0,
    },
    "Disaster Response": {
        "Even": -10,
        "FrontLoaded": 20,
        "BackLoaded": -5,
        "Seasonal": -5,
        "Volatile": 20,
    },
}

# Program-specific base cost mixes. Each Program totals 1.00.
# These are synthetic assumptions approved for the capstone.
PROGRAM_COST_WEIGHTS = {
    "Education": {
        "Staff Costs": 0.30,
        "Travel": 0.07,
        "Supplies": 0.18,
        "Training": 0.14,
        "Equipment": 0.08,
        "Professional Services": 0.05,
        "Office & Administration": 0.05,
        "Monitoring & Evaluation": 0.06,
        "Other Programme Costs": 0.07,
    },
    "Health & Nutrition": {
        "Staff Costs": 0.27,
        "Travel": 0.08,
        "Supplies": 0.22,
        "Training": 0.08,
        "Equipment": 0.10,
        "Professional Services": 0.07,
        "Office & Administration": 0.04,
        "Monitoring & Evaluation": 0.06,
        "Other Programme Costs": 0.08,
    },
    "WASH": {
        "Staff Costs": 0.20,
        "Travel": 0.07,
        "Supplies": 0.18,
        "Training": 0.06,
        "Equipment": 0.24,
        "Professional Services": 0.09,
        "Office & Administration": 0.03,
        "Monitoring & Evaluation": 0.05,
        "Other Programme Costs": 0.08,
    },
    "Child Protection": {
        "Staff Costs": 0.38,
        "Travel": 0.08,
        "Supplies": 0.08,
        "Training": 0.12,
        "Equipment": 0.04,
        "Professional Services": 0.08,
        "Office & Administration": 0.06,
        "Monitoring & Evaluation": 0.07,
        "Other Programme Costs": 0.09,
    },
    "Livelihoods": {
        "Staff Costs": 0.24,
        "Travel": 0.08,
        "Supplies": 0.18,
        "Training": 0.13,
        "Equipment": 0.10,
        "Professional Services": 0.06,
        "Office & Administration": 0.04,
        "Monitoring & Evaluation": 0.07,
        "Other Programme Costs": 0.10,
    },
    "Disaster Risk Reduction": {
        "Staff Costs": 0.24,
        "Travel": 0.10,
        "Supplies": 0.12,
        "Training": 0.12,
        "Equipment": 0.16,
        "Professional Services": 0.08,
        "Office & Administration": 0.04,
        "Monitoring & Evaluation": 0.06,
        "Other Programme Costs": 0.08,
    },
    "Economic Development": {
        "Staff Costs": 0.27,
        "Travel": 0.08,
        "Supplies": 0.10,
        "Training": 0.12,
        "Equipment": 0.08,
        "Professional Services": 0.12,
        "Office & Administration": 0.05,
        "Monitoring & Evaluation": 0.07,
        "Other Programme Costs": 0.11,
    },
    "Community Development": {
        "Staff Costs": 0.34,
        "Travel": 0.09,
        "Supplies": 0.11,
        "Training": 0.12,
        "Equipment": 0.05,
        "Professional Services": 0.06,
        "Office & Administration": 0.06,
        "Monitoring & Evaluation": 0.07,
        "Other Programme Costs": 0.10,
    },
    "Sponsorship Operations": {
        "Staff Costs": 0.46,
        "Travel": 0.08,
        "Supplies": 0.08,
        "Training": 0.07,
        "Equipment": 0.05,
        "Professional Services": 0.05,
        "Office & Administration": 0.09,
        "Monitoring & Evaluation": 0.07,
        "Other Programme Costs": 0.05,
    },
    "Emergency Response": {
        "Staff Costs": 0.18,
        "Travel": 0.11,
        "Supplies": 0.27,
        "Training": 0.03,
        "Equipment": 0.14,
        "Professional Services": 0.06,
        "Office & Administration": 0.03,
        "Monitoring & Evaluation": 0.05,
        "Other Programme Costs": 0.13,
    },
    "Advocacy": {
        "Staff Costs": 0.43,
        "Travel": 0.10,
        "Supplies": 0.05,
        "Training": 0.09,
        "Equipment": 0.03,
        "Professional Services": 0.12,
        "Office & Administration": 0.07,
        "Monitoring & Evaluation": 0.06,
        "Other Programme Costs": 0.05,
    },
    "Faith & Development": {
        "Staff Costs": 0.39,
        "Travel": 0.10,
        "Supplies": 0.08,
        "Training": 0.14,
        "Equipment": 0.03,
        "Professional Services": 0.06,
        "Office & Administration": 0.06,
        "Monitoring & Evaluation": 0.05,
        "Other Programme Costs": 0.09,
    },
    "Gender Equality": {
        "Staff Costs": 0.38,
        "Travel": 0.09,
        "Supplies": 0.07,
        "Training": 0.14,
        "Equipment": 0.03,
        "Professional Services": 0.08,
        "Office & Administration": 0.05,
        "Monitoring & Evaluation": 0.07,
        "Other Programme Costs": 0.09,
    },
    "Climate Resilience": {
        "Staff Costs": 0.22,
        "Travel": 0.09,
        "Supplies": 0.14,
        "Training": 0.10,
        "Equipment": 0.18,
        "Professional Services": 0.08,
        "Office & Administration": 0.04,
        "Monitoring & Evaluation": 0.06,
        "Other Programme Costs": 0.09,
    },
    "Early Childhood Development": {
        "Staff Costs": 0.34,
        "Travel": 0.07,
        "Supplies": 0.16,
        "Training": 0.13,
        "Equipment": 0.07,
        "Professional Services": 0.05,
        "Office & Administration": 0.05,
        "Monitoring & Evaluation": 0.06,
        "Other Programme Costs": 0.07,
    },
}


# ======================================================
# General Helpers
# ======================================================

def parse_fiscal_year(value: object) -> int:
    """Convert FY2026 or 2026 to the integer 2026."""
    text = str(value).strip().upper()
    if text.startswith("FY"):
        text = text[2:]

    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"Invalid FiscalYear value: {value}") from exc


def parse_period(value: object) -> int:
    """Convert P01 or 1 to the integer 1."""
    text = str(value).strip().upper()
    if text.startswith("P"):
        text = text[1:]

    try:
        period = int(text)
    except ValueError as exc:
        raise ValueError(f"Invalid Period value: {value}") from exc

    if not 1 <= period <= 12:
        raise ValueError(f"Invalid Period value: {value}")

    return period


def format_fiscal_year(fiscal_year: int) -> str:
    """Return a fiscal year label such as FY2026."""
    return f"FY{fiscal_year}"


def format_period(period: int) -> str:
    """Return a fiscal period label such as P01."""
    return f"P{period:02d}"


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
    return f"{calendar_year:04d}-{calendar_month:02d}-{last_day:02d}"


def weighted_choice(
    weights: dict[str, float],
    rng: random.Random,
) -> str:
    """Return one key selected according to positive numeric weights."""
    choices = []
    values = []

    for key, value in weights.items():
        adjusted_value = max(float(value), 0.0)
        if adjusted_value > 0:
            choices.append(key)
            values.append(adjusted_value)

    if not choices:
        raise ValueError("At least one positive weight is required.")

    return rng.choices(choices, weights=values, k=1)[0]


def normalize(values: Iterable[float]) -> np.ndarray:
    """Return non-negative values normalized to sum to one."""
    array = np.asarray(list(values), dtype=float)
    array = np.clip(array, 0.0, None)

    total = float(array.sum())
    if total <= 0:
        raise ValueError("Cannot normalize values whose total is zero.")

    return array / total


def allocate_rounded_total(
    total: float,
    weights: Iterable[float],
    decimals: int = ROUNDING_DECIMALS,
) -> list[float]:
    """
    Allocate a total using weights while preserving the exact rounded total.

    The final item absorbs any rounding difference.
    """
    normalized_weights = normalize(weights)
    rounded_total = round(float(total), decimals)

    allocations: list[float] = []
    allocated_so_far = 0.0

    for index, weight in enumerate(normalized_weights):
        if index == len(normalized_weights) - 1:
            amount = round(rounded_total - allocated_so_far, decimals)
        else:
            amount = round(rounded_total * float(weight), decimals)
            allocated_so_far = round(allocated_so_far + amount, decimals)

        allocations.append(max(amount, 0.0))

    rounding_difference = round(
        rounded_total - round(sum(allocations), decimals),
        decimals,
    )
    allocations[-1] = round(allocations[-1] + rounding_difference, decimals)

    return allocations


# ======================================================
# Configuration Validation
# ======================================================

def validate_configuration() -> None:
    """Validate all local spending assumptions before generation."""
    master_programs = {
        program["ProgramName"]
        for program in PROGRAMS
    }
    configured_programs = set(PROGRAM_COST_WEIGHTS)

    missing_programs = sorted(master_programs - configured_programs)
    extra_programs = sorted(configured_programs - master_programs)

    if missing_programs or extra_programs:
        messages = []

        if missing_programs:
            messages.append(
                f"Missing Program cost weights: {missing_programs}"
            )

        if extra_programs:
            messages.append(
                f"Unknown Program cost weights: {extra_programs}"
            )

        raise ValueError(" | ".join(messages))

    expected_categories = set(COST_CATEGORIES)

    for program_name, weights in PROGRAM_COST_WEIGHTS.items():
        configured_categories = set(weights)

        missing_categories = sorted(
            expected_categories - configured_categories
        )
        extra_categories = sorted(
            configured_categories - expected_categories
        )

        if missing_categories or extra_categories:
            raise ValueError(
                f"{program_name} has invalid Cost Category coverage. "
                f"Missing: {missing_categories}; Extra: {extra_categories}"
            )

        total = sum(weights.values())
        if not np.isclose(total, 1.0, atol=1e-9):
            raise ValueError(
                f"{program_name} cost weights total {total:.6f}, not 1.00."
            )

        if any(value < 0 for value in weights.values()):
            raise ValueError(
                f"{program_name} contains a negative Cost Category weight."
            )

    for label, weights in {
        "SPENDING_PROFILE_WEIGHTS": SPENDING_PROFILE_WEIGHTS,
        "BUDGET_OUTCOME_WEIGHTS": BUDGET_OUTCOME_WEIGHTS,
    }.items():
        if not weights or sum(weights.values()) <= 0:
            raise ValueError(f"{label} must contain positive weights.")


# ======================================================
# Input Validation
# ======================================================

def validate_pbas(pbas: pd.DataFrame) -> None:
    """Validate Fact_PBAS.csv before spending generation."""
    missing_columns = sorted(
        REQUIRED_PBAS_COLUMNS - set(pbas.columns)
    )

    if missing_columns:
        raise ValueError(
            "Fact_PBAS.csv is missing required columns: "
            + ", ".join(missing_columns)
        )

    if pbas.empty:
        raise ValueError("Fact_PBAS.csv contains no rows.")

    numeric_columns = [
        "ProjectNumber",
        "ApprovedBudget",
        "RevisedBudget",
    ]

    for column in numeric_columns:
        if pbas[column].isna().any():
            raise ValueError(
                f"Fact_PBAS.csv contains blank values in {column}."
            )

    if pbas["ProjectNumber"].astype(str).str.strip().eq("").any():
        raise ValueError(
            "Fact_PBAS.csv contains blank ProjectNumber values."
        )

    canonical_grain = pd.DataFrame(
        {
            "ProjectNumber": pbas["ProjectNumber"],
            "FiscalYear": pbas["FiscalYear"].map(parse_fiscal_year),
            "Period": pbas["Period"].map(parse_period),
        }
    )
    duplicate_grain = canonical_grain.duplicated()

    if duplicate_grain.any():
        raise ValueError(
            "Fact_PBAS.csv contains duplicate "
            "Project-Year-Period records."
        )

    parsed_periods = pbas["Period"].map(parse_period)
    parsed_years = pbas["FiscalYear"].map(parse_fiscal_year)

    invalid_periods = pbas[
        ~parsed_periods.between(1, 12)
    ]

    if not invalid_periods.empty:
        raise ValueError(
            "Fact_PBAS.csv contains Fiscal Periods outside P01-P12."
        )

    future_years = pbas[
        parsed_years > CURRENT_FISCAL_YEAR
    ]

    if not future_years.empty:
        raise ValueError(
            "Fact_PBAS.csv contains years later than "
            f"FY{CURRENT_FISCAL_YEAR}."
        )

    negative_amounts = pbas[
        (pbas["ApprovedBudget"] < 0)
        | (pbas["RevisedBudget"] < 0)
    ]

    if not negative_amounts.empty:
        raise ValueError(
            "Fact_PBAS.csv contains negative budget values."
        )

    expected_programs = set(PROGRAM_COST_WEIGHTS)
    unknown_programs = sorted(
        set(pbas["ProgramName"].dropna()) - expected_programs
    )

    if unknown_programs:
        raise ValueError(
            "Fact_PBAS.csv contains Programs without configured "
            f"cost weights: {unknown_programs}"
        )

    identity_columns = [
        "ProjectName",
        "OfficeCode",
        "OfficeName",
        "RegionCode",
        "RegionName",
        "ContextCode",
        "ContextName",
        "FundingCode",
        "FundingType",
        "ProgramCode",
        "ProgramName",
        "SectorCode",
        "SectorName",
    ]

    identity_counts = (
        pbas.groupby("ProjectNumber")[identity_columns]
        .nunique(dropna=False)
    )

    changing_identity = identity_counts.gt(1).any(axis=1)

    if changing_identity.any():
        projects = identity_counts.index[changing_identity].tolist()[:10]
        raise ValueError(
            "Project master attributes change within Fact_PBAS.csv. "
            f"Example ProjectNumbers: {projects}"
        )


# ======================================================
# Spending Logic
# ======================================================

def get_final_revised_budget(project_year: pd.DataFrame) -> float:
    """
    Return the final annual Revised Budget for one Project-Year.

    The last available period is used because PBAS revisions take effect
    during the year and remain in later periods.
    """
    ordered = project_year.assign(
        _PeriodNumber=project_year["Period"].map(parse_period)
    ).sort_values("_PeriodNumber")
    return float(ordered.iloc[-1]["RevisedBudget"])


def choose_spending_profile(
    context_name: str,
    funding_type: str,
    rng: random.Random,
) -> str:
    """Choose a spending profile using Context and Funding Type."""
    weights = dict(
        CONTEXT_PROFILE_WEIGHTS.get(
            context_name,
            SPENDING_PROFILE_WEIGHTS,
        )
    )

    adjustments = FUNDING_PROFILE_ADJUSTMENTS.get(
        funding_type,
        {},
    )

    for profile, adjustment in adjustments.items():
        weights[profile] = weights.get(profile, 0) + adjustment

    return weighted_choice(weights, rng)


def choose_budget_outcome(
    context_name: str,
    rng: random.Random,
) -> str:
    """Choose an annual budget outcome using Operating Context."""
    weights = CONTEXT_OUTCOME_WEIGHTS.get(
        context_name,
        BUDGET_OUTCOME_WEIGHTS,
    )
    return weighted_choice(weights, rng)


def generate_utilization(
    outcome: str,
    rng: random.Random,
) -> float:
    """Generate annual utilization for a selected budget outcome."""
    lower, upper = BUDGET_OUTCOME_RANGES[outcome]
    return rng.uniform(lower, upper)


def base_profile_weights(
    profile: str,
    periods: list[int],
    np_rng: np.random.Generator,
) -> np.ndarray:
    """Generate raw period weights for one spending profile."""
    count = len(periods)

    if profile == "Even":
        base = np.ones(count)

    elif profile == "FrontLoaded":
        base = np.linspace(1.65, 0.55, count)

    elif profile == "BackLoaded":
        base = np.linspace(0.55, 1.65, count)

    elif profile == "Seasonal":
        full_year = np.array(
            [0.75, 0.85, 1.20, 0.95, 0.80, 0.90,
             1.10, 0.90, 0.85, 1.25, 1.20, 1.05],
            dtype=float,
        )
        base = full_year[:count]

    elif profile == "Volatile":
        base = np_rng.lognormal(
            mean=0.0,
            sigma=0.55,
            size=count,
        )

    else:
        raise ValueError(f"Unknown spending profile: {profile}")

    return base


def generate_monthly_weights(
    profile: str,
    periods: list[int],
    context_name: str,
    np_rng: np.random.Generator,
) -> np.ndarray:
    """Generate normalized monthly weights with context-based variation."""
    base = base_profile_weights(profile, periods, np_rng)

    noise_sigma = {
        "Development": 0.06,
        "Fragile": 0.12,
        "Emergency": 0.20,
    }.get(context_name, 0.10)

    if profile == "Volatile":
        noise_sigma *= 1.35

    noise = np_rng.lognormal(
        mean=0.0,
        sigma=noise_sigma,
        size=len(periods),
    )

    return normalize(base * noise)


def generate_category_weights(
    program_name: str,
    context_name: str,
    np_rng: np.random.Generator,
) -> np.ndarray:
    """
    Generate a monthly Cost Category mix around the Program base mix.

    Context changes the amount of variation but does not replace the
    Program-specific base allocation.
    """
    base = np.array(
        [
            PROGRAM_COST_WEIGHTS[program_name][category]
            for category in COST_CATEGORIES
        ],
        dtype=float,
    )

    concentration = {
        "Development": 260.0,
        "Fragile": 150.0,
        "Emergency": 90.0,
    }.get(context_name, 180.0)

    alpha = np.clip(base * concentration, 0.01, None)
    sampled = np_rng.dirichlet(alpha)

    return normalize(sampled)


def generate_project_year_rows(
    project_year: pd.DataFrame,
    rng: random.Random,
    np_rng: np.random.Generator,
) -> tuple[list[dict], dict]:
    """Generate all spending rows for one Project-Year."""
    project_year = project_year.assign(
        _FiscalYearNumber=project_year["FiscalYear"].map(parse_fiscal_year),
        _PeriodNumber=project_year["Period"].map(parse_period),
    ).sort_values("_PeriodNumber").copy()
    first = project_year.iloc[0]

    fiscal_year = int(first["_FiscalYearNumber"])
    available_periods = sorted(
        int(period)
        for period in project_year["_PeriodNumber"].unique()
    )

    permitted_periods = (
        list(CURRENT_YEAR_PERIODS)
        if fiscal_year == CURRENT_FISCAL_YEAR
        else list(HISTORICAL_PERIODS)
    )

    periods = [
        period
        for period in available_periods
        if period in permitted_periods
    ]

    if not periods:
        return [], {}

    context_name = str(first["ContextName"])
    funding_type = str(first["FundingType"])
    program_name = str(first["ProgramName"])

    profile = choose_spending_profile(
        context_name=context_name,
        funding_type=funding_type,
        rng=rng,
    )

    outcome = choose_budget_outcome(
        context_name=context_name,
        rng=rng,
    )

    utilization = generate_utilization(
        outcome=outcome,
        rng=rng,
    )

    final_revised_budget = get_final_revised_budget(project_year)

    # Generate one full-year expenditure target for the Project-Year.
    # Historical years export all 12 periods. For FY2026, actuals stop at
    # P10, so P11-P12 must remain future expenditure rather than being
    # compressed into the first 10 periods.
    annual_actual = round(
        final_revised_budget * utilization,
        ROUNDING_DECIMALS,
    )

    # Always create the spending curve across all 12 fiscal periods first.
    # This keeps FY2026 P10 comparable with historical P10 snapshots.
    full_year_periods = list(HISTORICAL_PERIODS)
    full_year_weights = generate_monthly_weights(
        profile=profile,
        periods=full_year_periods,
        context_name=context_name,
        np_rng=np_rng,
    )

    full_year_monthly_amounts = allocate_rounded_total(
        total=annual_actual,
        weights=full_year_weights,
    )

    monthly_amount_by_period = dict(
        zip(full_year_periods, full_year_monthly_amounts)
    )
    monthly_amounts = [
        monthly_amount_by_period[period]
        for period in periods
    ]

    # GeneratedActual represents only the periods actually exported.
    # For historical years this equals the full-year target; for FY2026
    # it is the P01-P10 actual-to-date amount.
    generated_actual = round(
        sum(monthly_amounts),
        ROUNDING_DECIMALS,
    )

    rows: list[dict] = []

    identity = {
        "ProjectNumber": first["ProjectNumber"],
        "ProjectName": first["ProjectName"],
        "OfficeCode": first["OfficeCode"],
        "OfficeName": first["OfficeName"],
        "RegionCode": first["RegionCode"],
        "RegionName": first["RegionName"],
        "ContextCode": first["ContextCode"],
        "ContextName": first["ContextName"],
        "ProgramCode": first["ProgramCode"],
        "ProgramName": first["ProgramName"],
        "SectorCode": first["SectorCode"],
        "SectorName": first["SectorName"],
    }

    for period, monthly_total in zip(periods, monthly_amounts):
        category_weights = generate_category_weights(
            program_name=program_name,
            context_name=context_name,
            np_rng=np_rng,
        )

        category_amounts = allocate_rounded_total(
            total=monthly_total,
            weights=category_weights,
        )

        for category, cost in zip(
            COST_CATEGORIES,
            category_amounts,
        ):
            rows.append(
                {
                    "Date": fiscal_period_end_date(
                        fiscal_year,
                        period,
                    ),
                    "FiscalYear": format_fiscal_year(fiscal_year),
                    "Period": format_period(period),
                    **identity,
                    "CostCategory": category,
                    "Cost": cost,
                    "BudgetOutcome": outcome,
                    "SpendingProfile": profile,
                }
            )

    audit = {
        "ProjectNumber": first["ProjectNumber"],
        "FiscalYear": format_fiscal_year(fiscal_year),
        "FinalRevisedBudget": final_revised_budget,
        "BudgetOutcome": outcome,
        "Utilization": utilization,
        "SpendingProfile": profile,
        "FullYearTargetActual": annual_actual,
        "GeneratedActual": generated_actual,
        "PeriodsGenerated": len(periods),
    }

    return rows, audit


# ======================================================
# Output Validation
# ======================================================

def validate_output(
    fact: pd.DataFrame,
    audit: pd.DataFrame,
) -> None:
    """Validate Fact_ProjectSpending after generation."""
    if fact.empty:
        raise ValueError(
            "Fact_ProjectSpending generation produced no rows."
        )

    expected_columns = [
        "Date",
        "FiscalYear",
        "Period",
        "ProjectNumber",
        "ProjectName",
        "OfficeCode",
        "OfficeName",
        "RegionCode",
        "RegionName",
        "ContextCode",
        "ContextName",
        "ProgramCode",
        "ProgramName",
        "SectorCode",
        "SectorName",
        "CostCategory",
        "Cost",
        "BudgetOutcome",
        "SpendingProfile",
    ]

    if list(fact.columns) != expected_columns:
        raise ValueError(
            "Fact_ProjectSpending columns do not match the "
            "required schema."
        )

    grain = [
        "ProjectNumber",
        "FiscalYear",
        "Period",
        "CostCategory",
    ]

    if fact.duplicated(grain).any():
        raise ValueError(
            "Fact_ProjectSpending contains duplicate grain records."
        )

    if fact["Cost"].isna().any():
        raise ValueError(
            "Fact_ProjectSpending contains blank Cost values."
        )

    if (fact["Cost"] < 0).any():
        raise ValueError(
            "Fact_ProjectSpending contains negative Cost values."
        )

    if fact["BudgetOutcome"].isna().any():
        raise ValueError(
            "Fact_ProjectSpending contains blank BudgetOutcome values."
        )

    if fact["SpendingProfile"].isna().any():
        raise ValueError(
            "Fact_ProjectSpending contains blank SpendingProfile values."
        )

    invalid_outcomes = sorted(
        set(fact["BudgetOutcome"]) - set(BUDGET_OUTCOME_WEIGHTS)
    )

    if invalid_outcomes:
        raise ValueError(
            "Fact_ProjectSpending contains unknown BudgetOutcome values: "
            f"{invalid_outcomes}"
        )

    invalid_profiles = sorted(
        set(fact["SpendingProfile"]) - set(SPENDING_PROFILE_WEIGHTS)
    )

    if invalid_profiles:
        raise ValueError(
            "Fact_ProjectSpending contains unknown SpendingProfile values: "
            f"{invalid_profiles}"
        )

    invalid_categories = sorted(
        set(fact["CostCategory"]) - set(COST_CATEGORIES)
    )

    if invalid_categories:
        raise ValueError(
            "Fact_ProjectSpending contains unknown Cost Categories: "
            f"{invalid_categories}"
        )

    category_counts = (
        fact.groupby(
            ["ProjectNumber", "FiscalYear", "Period"]
        )["CostCategory"]
        .nunique()
    )

    if not category_counts.eq(len(COST_CATEGORIES)).all():
        raise ValueError(
            "Every Project-Year-Period must contain every "
            "Cost Category exactly once."
        )

    fiscal_year_numbers = fact["FiscalYear"].map(parse_fiscal_year)
    period_numbers = fact["Period"].map(parse_period)

    historical = fact[
        fiscal_year_numbers < CURRENT_FISCAL_YEAR
    ].copy()
    historical["_PeriodNumber"] = historical["Period"].map(parse_period)

    historical_period_counts = (
        historical.groupby(
            ["ProjectNumber", "FiscalYear"]
        )["_PeriodNumber"]
        .nunique()
    )

    if not historical_period_counts.eq(12).all():
        raise ValueError(
            "Historical Project-Year records must contain P01-P12."
        )

    current_year = fact[
        fiscal_year_numbers == CURRENT_FISCAL_YEAR
    ].copy()
    current_year["_PeriodNumber"] = current_year["Period"].map(parse_period)

    if not current_year.empty:
        invalid_current_periods = current_year[
            current_year["_PeriodNumber"] > CURRENT_FISCAL_PERIOD
        ]

        if not invalid_current_periods.empty:
            raise ValueError(
                f"FY{CURRENT_FISCAL_YEAR} contains periods later "
                f"than P{CURRENT_FISCAL_PERIOD:02d}."
            )

        current_period_counts = (
            current_year.groupby(
                ["ProjectNumber", "FiscalYear"]
            )["_PeriodNumber"]
            .nunique()
        )

        if not current_period_counts.eq(
            CURRENT_FISCAL_PERIOD
        ).all():
            raise ValueError(
                f"FY{CURRENT_FISCAL_YEAR} Project-Year records "
                f"must contain P01-P{CURRENT_FISCAL_PERIOD:02d}."
            )

    metadata_counts = (
        fact.groupby(
            ["ProjectNumber", "FiscalYear"]
        )[["BudgetOutcome", "SpendingProfile"]]
        .nunique(dropna=False)
    )

    if metadata_counts.gt(1).any(axis=1).any():
        raise ValueError(
            "BudgetOutcome and SpendingProfile must remain "
            "constant within each Project-Year."
        )

    actual_totals = (
        fact.groupby(
            ["ProjectNumber", "FiscalYear"],
            as_index=False,
        )["Cost"]
        .sum()
        .rename(columns={"Cost": "ValidatedActual"})
    )

    reconciliation = audit.merge(
        actual_totals,
        on=["ProjectNumber", "FiscalYear"],
        how="left",
        validate="one_to_one",
    )

    differences = (
        reconciliation["GeneratedActual"]
        - reconciliation["ValidatedActual"]
    ).abs()

    if (differences > RECONCILIATION_TOLERANCE).any():
        raise ValueError(
            "Generated Project-Year actuals do not reconcile with "
            "the exported-period audit totals."
        )

    dates = pd.to_datetime(fact["Date"], errors="coerce")
    if dates.isna().any():
        raise ValueError(
            "Fact_ProjectSpending contains invalid Date values."
        )

    expected_dates = fact.apply(
        lambda row: fiscal_period_end_date(
            parse_fiscal_year(row["FiscalYear"]),
            parse_period(row["Period"]),
        ),
        axis=1,
    )

    if not fact["Date"].astype(str).eq(expected_dates).all():
        raise ValueError(
            "Fact_ProjectSpending Date does not match "
            "FiscalYear and Period."
        )


# ======================================================
# Generator
# ======================================================

def generate_fact_project_spending(
    pbas: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate Fact_ProjectSpending and an internal audit table."""
    rng = random.Random(RANDOM_SEED)
    np_rng = np.random.default_rng(RANDOM_SEED)

    rows: list[dict] = []
    audits: list[dict] = []

    working = pbas.assign(
        _FiscalYearNumber=pbas["FiscalYear"].map(parse_fiscal_year)
    )

    grouped = working.groupby(
        ["ProjectNumber", "_FiscalYearNumber"],
        sort=True,
    )

    for _, project_year in grouped:
        generated_rows, audit = generate_project_year_rows(
            project_year=project_year,
            rng=rng,
            np_rng=np_rng,
        )

        rows.extend(generated_rows)

        if audit:
            audits.append(audit)

    fact = pd.DataFrame(rows)
    audit_table = pd.DataFrame(audits)

    column_order = [
        "Date",
        "FiscalYear",
        "Period",
        "ProjectNumber",
        "ProjectName",
        "OfficeCode",
        "OfficeName",
        "RegionCode",
        "RegionName",
        "ContextCode",
        "ContextName",
        "ProgramCode",
        "ProgramName",
        "SectorCode",
        "SectorName",
        "CostCategory",
        "Cost",
        "BudgetOutcome",
        "SpendingProfile",
    ]

    fact = fact[column_order].sort_values(
        [
            "FiscalYear",
            "Period",
            "ProjectNumber",
            "CostCategory",
        ]
    ).reset_index(drop=True)

    return fact, audit_table


# ======================================================
# Summary
# ======================================================

def print_summary(
    fact: pd.DataFrame,
    audit: pd.DataFrame,
) -> None:
    """Print a concise generation summary."""
    print("\nFact_ProjectSpending generation summary")
    print("---------------------------------------")
    print(f"Rows generated: {len(fact):,}")
    print(
        "Project-Year combinations: "
        f"{len(audit):,}"
    )
    print(
        "Fiscal years: "
        f"FY{fact['FiscalYear'].map(parse_fiscal_year).min()}-"
        f"FY{fact['FiscalYear'].map(parse_fiscal_year).max()}"
    )
    print(
        f"FY{CURRENT_FISCAL_YEAR} actuals through: "
        f"P{CURRENT_FISCAL_PERIOD:02d}"
    )

    print("\nBudget outcomes:")
    print(
        audit["BudgetOutcome"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nSpending profiles:")
    print(
        audit["SpendingProfile"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nOutcome percentages:")
    outcome_percentages = (
        audit["BudgetOutcome"]
        .value_counts(normalize=True)
        .mul(100)
        .round(1)
        .sort_index()
    )
    print(outcome_percentages.astype(str).add("%").to_string())

    print(
        "\nAverage utilization: "
        f"{audit['Utilization'].mean():.2%}"
    )

    print("\nSample:")
    print(fact.head().to_string(index=False))


# ======================================================
# Main
# ======================================================

def main() -> None:
    """Run generation, validation, and export."""
    print("Generating Fact_ProjectSpending...")

    validate_master_data()
    validate_configuration()

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    pbas = pd.read_csv(INPUT_FILE)

    validate_pbas(pbas)

    fact, audit = generate_fact_project_spending(pbas)

    validate_output(fact, audit)

    fact.to_csv(OUTPUT_FILE, index=False)
    audit.to_csv(AUDIT_OUTPUT_FILE, index=False)

    print_summary(fact, audit)
    print(
        "\nFact_ProjectSpending.csv created successfully at: "
        f"{OUTPUT_FILE}"
    )
    print(
        "ProjectSpending_GenerationAudit.csv created successfully at: "
        f"{AUDIT_OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()
