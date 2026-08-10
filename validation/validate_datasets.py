"""Validate the Steward Insights synthetic datasets.

Expected project layout::

    StewardInsights/
        data/
            ProjectPortfolio.csv
            Fact_PBAS.csv
            Fact_ProjectSpending.csv
        scripts/
            master_data.py
        validation/
            validate_datasets.py
        outputs/
            Validation_Report.md

Run from any working directory::

    python validation/validate_datasets.py

The script exits with code 1 when a critical validation fails. Statistical
checks and documentation-alignment notes are reported as warnings and do not
fail the quality gate.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import pandas as pd


# ---------------------------------------------------------------------------
# Paths and configuration
# ---------------------------------------------------------------------------

SCRIPT_PATH = Path(__file__).resolve()
PROJECT_ROOT = SCRIPT_PATH.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_PATH = OUTPUT_DIR / "Validation_Report.md"

PORTFOLIO_PATH = DATA_DIR / "ProjectPortfolio.csv"
PBAS_PATH = DATA_DIR / "Fact_PBAS.csv"
SPENDING_PATH = DATA_DIR / "Fact_ProjectSpending.csv"
MASTER_DATA_PATH = SCRIPTS_DIR / "master_data.py"

HISTORICAL_FISCAL_YEARS = {2022, 2023, 2024, 2025}
CURRENT_FISCAL_YEAR = 2026
CURRENT_PERIOD_NUMBER = 10
VALID_PERIODS = {f"P{number:02d}" for number in range(1, 13)}
CURRENT_YEAR_PERIODS = {
    f"P{number:02d}" for number in range(1, CURRENT_PERIOD_NUMBER + 1)
}
VALID_BUDGET_OUTCOMES = {"Under", "On", "Over"}
VALID_SPENDING_PROFILES = {
    "Even",
    "FrontLoaded",
    "BackLoaded",
    "Seasonal",
    "Volatile",
}

PORTFOLIO_REQUIRED_COLUMNS = {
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
    "ProjectDuration",
}

PBAS_REQUIRED_COLUMNS = {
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
    "SupportOfficeCode",
    "SupportOfficeName",
    "FundingCode",
    "FundingType",
    "ProgramCode",
    "ProgramName",
    "SectorCode",
    "SectorName",
    "ApprovedBudget",
    "RevisedBudget",
    "NOForecast",
}

SPENDING_REQUIRED_COLUMNS = {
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
}

PORTFOLIO_ATTRIBUTES = [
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
]

SPENDING_PORTFOLIO_ATTRIBUTES = [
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
]


# ---------------------------------------------------------------------------
# Result model
# ---------------------------------------------------------------------------

@dataclass
class CheckResult:
    section: str
    name: str
    status: str
    detail: str = ""
    critical: bool = True


@dataclass
class ValidationRun:
    results: list[CheckResult] = field(default_factory=list)
    statistics: dict[str, Any] = field(default_factory=dict)

    def add(
        self,
        section: str,
        name: str,
        passed: bool,
        detail: str = "",
        *,
        critical: bool = True,
    ) -> None:
        self.results.append(
            CheckResult(
                section=section,
                name=name,
                status="PASS" if passed else ("FAIL" if critical else "WARN"),
                detail=detail,
                critical=critical,
            )
        )

    def warn(self, section: str, name: str, detail: str) -> None:
        self.results.append(
            CheckResult(
                section=section,
                name=name,
                status="WARN",
                detail=detail,
                critical=False,
            )
        )

    @property
    def failed(self) -> list[CheckResult]:
        return [result for result in self.results if result.status == "FAIL"]

    @property
    def warnings(self) -> list[CheckResult]:
        return [result for result in self.results if result.status == "WARN"]

    @property
    def passed(self) -> list[CheckResult]:
        return [result for result in self.results if result.status == "PASS"]


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------

def fiscal_year_number(series: pd.Series) -> pd.Series:
    """Convert FY2026-style values to nullable integers."""
    return pd.to_numeric(
        series.astype("string").str.strip().str.replace("FY", "", regex=False),
        errors="coerce",
    ).astype("Int64")


def period_number(series: pd.Series) -> pd.Series:
    """Convert P01-style values to nullable integers."""
    return pd.to_numeric(
        series.astype("string").str.strip().str.replace("P", "", regex=False),
        errors="coerce",
    ).astype("Int64")


def format_examples(frame: pd.DataFrame, columns: Iterable[str], limit: int = 5) -> str:
    available = [column for column in columns if column in frame.columns]
    if frame.empty or not available:
        return ""
    records = frame.loc[:, available].head(limit).astype(str).to_dict("records")
    return "; ".join(str(record) for record in records)


def load_master_data() -> Any | None:
    if not MASTER_DATA_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("steward_master_data", MASTER_DATA_PATH)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)


def check_required_columns(
    run: ValidationRun,
    section: str,
    frame: pd.DataFrame,
    required: set[str],
) -> None:
    missing = sorted(required - set(frame.columns))
    run.add(
        section,
        "Required columns are present",
        not missing,
        "All required columns found." if not missing else f"Missing: {missing}",
    )
    duplicated = frame.columns[frame.columns.duplicated()].tolist()
    run.add(
        section,
        "No duplicate column names",
        not duplicated,
        "No duplicate columns." if not duplicated else f"Duplicates: {duplicated}",
    )


def check_no_nulls(
    run: ValidationRun,
    section: str,
    frame: pd.DataFrame,
    columns: Iterable[str],
    name: str,
) -> None:
    available = [column for column in columns if column in frame.columns]
    if not available:
        run.add(section, name, False, "Required columns were unavailable.")
        return
    null_counts = frame[available].isna().sum()
    null_counts = null_counts[null_counts > 0]
    run.add(
        section,
        name,
        null_counts.empty,
        "No blank values." if null_counts.empty else f"Null counts: {null_counts.to_dict()}",
    )


def check_unique_grain(
    run: ValidationRun,
    section: str,
    frame: pd.DataFrame,
    grain: list[str],
    name: str,
) -> None:
    if not set(grain).issubset(frame.columns):
        run.add(section, name, False, "Grain columns were unavailable.")
        return
    duplicates = frame.duplicated(grain, keep=False)
    duplicate_count = int(duplicates.sum())
    detail = "No duplicate grain rows."
    if duplicate_count:
        detail = (
            f"{duplicate_count:,} rows participate in duplicate grain combinations. "
            f"Examples: {format_examples(frame.loc[duplicates], grain)}"
        )
    run.add(section, name, duplicate_count == 0, detail)


def check_project_metadata_against_portfolio(
    run: ValidationRun,
    section: str,
    fact: pd.DataFrame,
    portfolio: pd.DataFrame,
    attributes: list[str],
) -> None:
    usable = [column for column in attributes if column in fact.columns and column in portfolio.columns]
    if "ProjectNumber" not in fact.columns or "ProjectNumber" not in portfolio.columns:
        run.add(section, "Project metadata matches ProjectPortfolio", False, "ProjectNumber missing.")
        return

    reference = portfolio[["ProjectNumber", *usable]].drop_duplicates("ProjectNumber")
    merged = fact[["ProjectNumber", *usable]].merge(
        reference,
        on="ProjectNumber",
        how="left",
        suffixes=("_fact", "_portfolio"),
    )

    mismatch_mask = pd.Series(False, index=merged.index)
    mismatch_columns: list[str] = []
    for column in usable:
        fact_col = merged[f"{column}_fact"].astype("string").fillna("<NULL>")
        portfolio_col = merged[f"{column}_portfolio"].astype("string").fillna("<NULL>")
        column_mismatch = fact_col.ne(portfolio_col)
        if column_mismatch.any():
            mismatch_columns.append(column)
            mismatch_mask |= column_mismatch

    mismatch_count = int(mismatch_mask.sum())
    detail = "All inherited project attributes match ProjectPortfolio."
    if mismatch_count:
        detail = (
            f"{mismatch_count:,} rows have mismatched metadata. "
            f"Affected fields: {mismatch_columns}."
        )
    run.add(section, "Project metadata matches ProjectPortfolio", mismatch_count == 0, detail)


def check_period_coverage(
    run: ValidationRun,
    section: str,
    frame: pd.DataFrame,
    grain_prefix: list[str],
    current_year_periods: set[str],
) -> None:
    required = {*grain_prefix, "FiscalYear", "Period"}
    if not required.issubset(frame.columns):
        run.add(section, "Fiscal-period coverage", False, "Required columns were unavailable.")
        return

    working = frame[[*grain_prefix, "FiscalYear", "Period"]].drop_duplicates()
    working["FiscalYearNumber"] = fiscal_year_number(working["FiscalYear"])

    invalid_years = working["FiscalYearNumber"].isna()
    invalid_periods = ~working["Period"].astype(str).isin(VALID_PERIODS)
    run.add(
        section,
        "FiscalYear and Period formats are valid",
        not invalid_years.any() and not invalid_periods.any(),
        "FiscalYear and Period values are valid."
        if not invalid_years.any() and not invalid_periods.any()
        else (
            f"Invalid fiscal years: {int(invalid_years.sum()):,}; "
            f"invalid periods: {int(invalid_periods.sum()):,}."
        ),
    )

    grouped = (
        working.groupby([*grain_prefix, "FiscalYearNumber"], dropna=False)["Period"]
        .agg(lambda values: set(values.astype(str)))
        .reset_index(name="Periods")
    )

    historical = grouped[grouped["FiscalYearNumber"].isin(HISTORICAL_FISCAL_YEARS)]
    historical_bad = historical[historical["Periods"] != VALID_PERIODS]
    run.add(
        section,
        "Historical Project-Year records contain P01-P12",
        historical_bad.empty,
        "All historical Project-Year combinations contain P01-P12."
        if historical_bad.empty
        else (
            f"{len(historical_bad):,} historical combinations have incomplete or extra periods. "
            f"Examples: {format_examples(historical_bad, [*grain_prefix, 'FiscalYearNumber', 'Periods'])}"
        ),
    )

    current = grouped[grouped["FiscalYearNumber"] == CURRENT_FISCAL_YEAR]
    current_bad = current[current["Periods"] != current_year_periods]
    expected_label = f"P01-P{max(int(value[1:]) for value in current_year_periods):02d}"
    run.add(
        section,
        f"FY{CURRENT_FISCAL_YEAR} records contain {expected_label}",
        current_bad.empty,
        f"All FY{CURRENT_FISCAL_YEAR} combinations contain {expected_label}."
        if current_bad.empty
        else (
            f"{len(current_bad):,} FY{CURRENT_FISCAL_YEAR} combinations have unexpected period coverage. "
            f"Examples: {format_examples(current_bad, [*grain_prefix, 'FiscalYearNumber', 'Periods'])}"
        ),
    )


def markdown_table(rows: list[list[str]], headers: list[str]) -> str:
    def clean(value: Any) -> str:
        return str(value).replace("|", "\\|").replace("\n", " ")

    lines = [
        "| " + " | ".join(clean(header) for header in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(clean(value) for value in row) + " |" for row in rows)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Validation sections
# ---------------------------------------------------------------------------

def validate_files(run: ValidationRun) -> bool:
    section = "1. File Checks"
    required_files = [PORTFOLIO_PATH, PBAS_PATH, SPENDING_PATH]
    all_present = True
    for path in required_files:
        exists = path.exists()
        all_present &= exists
        run.add(
            section,
            f"{path.name} exists",
            exists,
            str(path) if exists else f"File not found: {path}",
        )
    if not MASTER_DATA_PATH.exists():
        run.warn(
            section,
            "master_data.py availability",
            f"Not found at {MASTER_DATA_PATH}. Master-data-backed checks will use documented fallback values.",
        )
    else:
        run.add(section, "master_data.py exists", True, str(MASTER_DATA_PATH))
    return all_present


def validate_portfolio(run: ValidationRun, portfolio: pd.DataFrame) -> None:
    section = "2. ProjectPortfolio"
    check_required_columns(run, section, portfolio, PORTFOLIO_REQUIRED_COLUMNS)
    check_no_nulls(
        run,
        section,
        portfolio,
        PORTFOLIO_REQUIRED_COLUMNS,
        "Required fields contain no blanks",
    )

    if "ProjectNumber" in portfolio.columns:
        duplicate_mask = portfolio["ProjectNumber"].duplicated(keep=False)
        run.add(
            section,
            "ProjectNumber is unique",
            not duplicate_mask.any(),
            "Every ProjectNumber is unique."
            if not duplicate_mask.any()
            else (
                f"{int(duplicate_mask.sum()):,} rows have duplicate ProjectNumber values. "
                f"Examples: {format_examples(portfolio.loc[duplicate_mask], ['ProjectNumber', 'ProjectName'])}"
            ),
        )

    lineage_checks = [
        (["OfficeCode"], ["OfficeName", "RegionCode", "RegionName", "ContextCode", "ContextName"], "Office determines Region and Context"),
        (["ProgramCode"], ["ProgramName", "SectorCode", "SectorName"], "Program determines Sector"),
        (["SupportOfficeCode"], ["SupportOfficeName"], "Support Office code determines Support Office name"),
        (["FundingCode"], ["FundingType"], "Funding code determines Funding Type"),
    ]
    for keys, values, name in lineage_checks:
        needed = set(keys + values)
        if not needed.issubset(portfolio.columns):
            run.add(section, name, False, "Required columns were unavailable.")
            continue
        uniqueness = portfolio.groupby(keys, dropna=False)[values].nunique(dropna=False)
        violations = uniqueness[(uniqueness > 1).any(axis=1)]
        run.add(
            section,
            name,
            violations.empty,
            "Relationship is consistent."
            if violations.empty
            else f"{len(violations):,} key values map to multiple attribute combinations.",
        )

    duration_columns = {"ProjectStartFY", "ProjectEndFY", "ProjectDuration"}
    if duration_columns.issubset(portfolio.columns):
        expected_duration = portfolio["ProjectEndFY"] - portfolio["ProjectStartFY"] + 1
        invalid_timeline = portfolio["ProjectEndFY"] < portfolio["ProjectStartFY"]
        wrong_duration = portfolio["ProjectDuration"] != expected_duration
        run.add(
            section,
            "Project fiscal timeline is valid",
            not invalid_timeline.any(),
            "All projects end on or after their start fiscal year."
            if not invalid_timeline.any()
            else f"{int(invalid_timeline.sum()):,} projects have invalid fiscal timelines.",
        )
        run.add(
            section,
            "ProjectDuration follows EndFY - StartFY + 1",
            not wrong_duration.any(),
            "All project durations are correct."
            if not wrong_duration.any()
            else f"{int(wrong_duration.sum()):,} projects have incorrect duration.",
        )

    run.statistics["ProjectPortfolio rows"] = len(portfolio)
    run.statistics["Projects"] = portfolio["ProjectNumber"].nunique() if "ProjectNumber" in portfolio.columns else None


def validate_pbas(run: ValidationRun, pbas: pd.DataFrame, portfolio: pd.DataFrame) -> None:
    section = "3. Fact_PBAS"
    check_required_columns(run, section, pbas, PBAS_REQUIRED_COLUMNS)
    check_no_nulls(run, section, pbas, PBAS_REQUIRED_COLUMNS, "Required fields contain no blanks")
    check_unique_grain(
        run,
        section,
        pbas,
        ["ProjectNumber", "FiscalYear", "Period"],
        "Grain is Project × FiscalYear × Period",
    )

    if "ProjectNumber" in pbas.columns and "ProjectNumber" in portfolio.columns:
        orphan_mask = ~pbas["ProjectNumber"].isin(portfolio["ProjectNumber"])
        run.add(
            section,
            "No orphan ProjectNumber values",
            not orphan_mask.any(),
            "Every PBAS project exists in ProjectPortfolio."
            if not orphan_mask.any()
            else f"{int(orphan_mask.sum()):,} PBAS rows reference unknown projects.",
        )

    check_project_metadata_against_portfolio(run, section, pbas, portfolio, PORTFOLIO_ATTRIBUTES)
    check_period_coverage(run, section, pbas, ["ProjectNumber"], VALID_PERIODS)

    forbidden_actual_columns = {
        "ActualCost",
        "Cost",
        "ActualExpenditure",
        "ActualSpend",
        "CumulativeExpenditure",
    }
    present_forbidden = sorted(forbidden_actual_columns.intersection(pbas.columns))
    run.add(
        section,
        "PBAS contains no actual-spending fields",
        not present_forbidden,
        "Planning table contains no actual-spending fields."
        if not present_forbidden
        else f"Unexpected actual-spending fields: {present_forbidden}",
    )

    for column in ["ApprovedBudget", "RevisedBudget", "NOForecast"]:
        if column in pbas.columns:
            numeric = pd.to_numeric(pbas[column], errors="coerce")
            invalid = numeric.isna() | (numeric <= 0)
            run.add(
                section,
                f"{column} contains positive numeric values",
                not invalid.any(),
                f"All {column} values are positive."
                if not invalid.any()
                else f"{int(invalid.sum()):,} rows contain invalid {column} values.",
            )

    revision_columns = {"ProjectNumber", "FiscalYear", "Period", "ApprovedBudget", "RevisedBudget"}
    if revision_columns.issubset(pbas.columns):
        working = pbas[list(revision_columns)].copy()
        working["PeriodNumber"] = period_number(working["Period"])
        before_p09 = working["PeriodNumber"] < 9
        early_revision = before_p09 & working["ApprovedBudget"].ne(working["RevisedBudget"])
        run.add(
            section,
            "RevisedBudget equals ApprovedBudget before P09",
            not early_revision.any(),
            "No budget revision appears before P09."
            if not early_revision.any()
            else f"{int(early_revision.sum()):,} rows show revisions before P09.",
        )

        post_revision = working[working["PeriodNumber"] >= 9]
        consistency = (
            post_revision.groupby(["ProjectNumber", "FiscalYear"], dropna=False)["RevisedBudget"]
            .nunique(dropna=False)
        )
        inconsistent = consistency[consistency > 1]
        run.add(
            section,
            "RevisedBudget remains constant from P09 through P12",
            inconsistent.empty,
            "RevisedBudget is stable after the revision period."
            if inconsistent.empty
            else f"{len(inconsistent):,} Project-Year combinations change RevisedBudget after P09.",
        )

    if {"Date", "FiscalYear", "Period"}.issubset(pbas.columns):
        dates = pd.to_datetime(pbas["Date"], errors="coerce")
        fy = fiscal_year_number(pbas["FiscalYear"])
        period = period_number(pbas["Period"])
        expected_month = ((period + 8) % 12) + 1
        expected_calendar_year = fy - (period <= 3).astype("Int64")
        date_bad = (
            dates.isna()
            | dates.dt.month.astype("Int64").ne(expected_month)
            | dates.dt.year.astype("Int64").ne(expected_calendar_year)
            | dates.dt.is_month_end.eq(False)
        )
        run.add(
            section,
            "Date matches fiscal period month-end",
            not date_bad.any(),
            "All dates match the October-September fiscal calendar."
            if not date_bad.any()
            else f"{int(date_bad.sum()):,} rows have dates inconsistent with FiscalYear/Period.",
        )

    run.statistics["Fact_PBAS rows"] = len(pbas)
    if {"ProjectNumber", "FiscalYear"}.issubset(pbas.columns):
        run.statistics["PBAS Project-Year combinations"] = pbas[["ProjectNumber", "FiscalYear"]].drop_duplicates().shape[0]


def validate_spending(
    run: ValidationRun,
    spending: pd.DataFrame,
    portfolio: pd.DataFrame,
    master_data: Any | None,
) -> None:
    section = "4. Fact_ProjectSpending"
    check_required_columns(run, section, spending, SPENDING_REQUIRED_COLUMNS)
    check_no_nulls(run, section, spending, SPENDING_REQUIRED_COLUMNS, "Required fields contain no blanks")
    check_unique_grain(
        run,
        section,
        spending,
        ["ProjectNumber", "FiscalYear", "Period", "CostCategory"],
        "Grain is Project × FiscalYear × Period × CostCategory",
    )

    if "ProjectNumber" in spending.columns and "ProjectNumber" in portfolio.columns:
        orphan_mask = ~spending["ProjectNumber"].isin(portfolio["ProjectNumber"])
        run.add(
            section,
            "No orphan ProjectNumber values",
            not orphan_mask.any(),
            "Every spending project exists in ProjectPortfolio."
            if not orphan_mask.any()
            else f"{int(orphan_mask.sum()):,} spending rows reference unknown projects.",
        )

    check_project_metadata_against_portfolio(
        run,
        section,
        spending,
        portfolio,
        SPENDING_PORTFOLIO_ATTRIBUTES,
    )
    check_period_coverage(run, section, spending, ["ProjectNumber"], CURRENT_YEAR_PERIODS)

    if "Cost" in spending.columns:
        numeric_cost = pd.to_numeric(spending["Cost"], errors="coerce")
        invalid_cost = numeric_cost.isna() | (numeric_cost < 0)
        run.add(
            section,
            "Cost contains non-negative numeric values",
            not invalid_cost.any(),
            "All spending costs are valid and non-negative."
            if not invalid_cost.any()
            else f"{int(invalid_cost.sum()):,} rows contain invalid Cost values.",
        )

    valid_cost_categories = set(getattr(master_data, "COST_CATEGORIES", []))
    if not valid_cost_categories:
        valid_cost_categories = {
            "Staff Costs",
            "Travel",
            "Supplies",
            "Training",
            "Equipment",
            "Professional Services",
            "Office & Administration",
            "Monitoring & Evaluation",
            "Other Programme Costs",
        }
        run.warn(
            section,
            "Cost Category source",
            "COST_CATEGORIES could not be loaded from master_data.py; documented fallback values were used.",
        )

    if "CostCategory" in spending.columns:
        invalid_categories = sorted(set(spending["CostCategory"].dropna()) - valid_cost_categories)
        missing_categories = sorted(valid_cost_categories - set(spending["CostCategory"].dropna()))
        run.add(
            section,
            "All CostCategory values exist in master_data.py",
            not invalid_categories,
            "All CostCategory values are valid."
            if not invalid_categories
            else f"Invalid values: {invalid_categories}",
        )
        run.add(
            section,
            "All configured Cost Categories appear in the dataset",
            not missing_categories,
            "Every configured Cost Category appears at least once."
            if not missing_categories
            else f"Missing categories: {missing_categories}",
            critical=False,
        )

    if "BudgetOutcome" in spending.columns:
        invalid = sorted(set(spending["BudgetOutcome"].dropna()) - VALID_BUDGET_OUTCOMES)
        run.add(
            section,
            "BudgetOutcome values are valid",
            not invalid,
            "BudgetOutcome contains only Under, On, and Over."
            if not invalid
            else f"Invalid values: {invalid}",
        )

    if "SpendingProfile" in spending.columns:
        invalid = sorted(set(spending["SpendingProfile"].dropna()) - VALID_SPENDING_PROFILES)
        run.add(
            section,
            "SpendingProfile values are valid",
            not invalid,
            "SpendingProfile contains only approved profiles."
            if not invalid
            else f"Invalid values: {invalid}",
        )

    metadata_columns = ["BudgetOutcome", "SpendingProfile"]
    if {"ProjectNumber", "FiscalYear", *metadata_columns}.issubset(spending.columns):
        uniqueness = spending.groupby(["ProjectNumber", "FiscalYear"])[metadata_columns].nunique(dropna=False)
        violations = uniqueness[(uniqueness > 1).any(axis=1)]
        run.add(
            section,
            "BudgetOutcome and SpendingProfile are constant within Project-Year",
            violations.empty,
            "Metadata is constant within every Project-Year."
            if violations.empty
            else f"{len(violations):,} Project-Year combinations have inconsistent metadata.",
        )

    if {"Date", "FiscalYear", "Period"}.issubset(spending.columns):
        dates = pd.to_datetime(spending["Date"], errors="coerce")
        fy = fiscal_year_number(spending["FiscalYear"])
        period = period_number(spending["Period"])
        expected_month = ((period + 8) % 12) + 1
        expected_calendar_year = fy - (period <= 3).astype("Int64")
        date_bad = (
            dates.isna()
            | dates.dt.month.astype("Int64").ne(expected_month)
            | dates.dt.year.astype("Int64").ne(expected_calendar_year)
            | dates.dt.is_month_end.eq(False)
        )
        run.add(
            section,
            "Date matches fiscal period month-end",
            not date_bad.any(),
            "All dates match the October-September fiscal calendar."
            if not date_bad.any()
            else f"{int(date_bad.sum()):,} rows have dates inconsistent with FiscalYear/Period.",
        )

    run.statistics["Fact_ProjectSpending rows"] = len(spending)
    if {"ProjectNumber", "FiscalYear"}.issubset(spending.columns):
        run.statistics["Spending Project-Year combinations"] = spending[["ProjectNumber", "FiscalYear"]].drop_duplicates().shape[0]


def validate_cross_table(
    run: ValidationRun,
    portfolio: pd.DataFrame,
    pbas: pd.DataFrame,
    spending: pd.DataFrame,
) -> None:
    section = "5. Cross-table Consistency"
    if not all("ProjectNumber" in frame.columns for frame in [portfolio, pbas, spending]):
        run.add(section, "Project sets are comparable", False, "ProjectNumber is missing from one or more tables.")
        return

    portfolio_projects = set(portfolio["ProjectNumber"].dropna())
    pbas_projects = set(pbas["ProjectNumber"].dropna())
    spending_projects = set(spending["ProjectNumber"].dropna())

    missing_spending = sorted(pbas_projects - spending_projects)
    missing_pbas = sorted(spending_projects - pbas_projects)
    run.add(
        section,
        "PBAS and Spending contain the same active project set",
        not missing_spending and not missing_pbas,
        "PBAS and Spending project sets match."
        if not missing_spending and not missing_pbas
        else (
            f"Projects in PBAS but not Spending: {len(missing_spending):,}; "
            f"projects in Spending but not PBAS: {len(missing_pbas):,}."
        ),
    )

    for name, project_set in [("PBAS", pbas_projects), ("Spending", spending_projects)]:
        missing = project_set - portfolio_projects
        run.add(
            section,
            f"{name} project set is contained in ProjectPortfolio",
            not missing,
            f"All {name} projects exist in ProjectPortfolio."
            if not missing
            else f"{len(missing):,} projects are not present in ProjectPortfolio.",
        )

    keys = ["ProjectNumber", "FiscalYear", "Period"]
    if set(keys).issubset(pbas.columns) and set(keys).issubset(spending.columns):
        pbas_keys = set(map(tuple, pbas[keys].drop_duplicates().itertuples(index=False, name=None)))
        spending_keys = set(map(tuple, spending[keys].drop_duplicates().itertuples(index=False, name=None)))
        spending_not_in_pbas = spending_keys - pbas_keys
        run.add(
            section,
            "Every Spending Project-Year-Period exists in PBAS",
            not spending_not_in_pbas,
            "All actual-spending periods have a corresponding PBAS planning record."
            if not spending_not_in_pbas
            else f"{len(spending_not_in_pbas):,} Spending keys have no corresponding PBAS record.",
        )

        future_planning_keys = pbas_keys - spending_keys
        run.warn(
            section,
            "PBAS periods without actual spending",
            f"{len(future_planning_keys):,} PBAS Project-Year-Period keys do not yet have actual spending. "
            "This is expected for FY2026 P11-P12 because PBAS stores full-year planning and forecast data while actuals stop at P10.",
        )

    common_metadata = [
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
    ]
    usable = [column for column in common_metadata if column in pbas.columns and column in spending.columns]
    if usable:
        left = pbas[["ProjectNumber", *usable]].drop_duplicates()
        right = spending[["ProjectNumber", *usable]].drop_duplicates()
        combined = left.merge(right, on="ProjectNumber", how="outer", suffixes=("_pbas", "_spending"), indicator=True)
        mismatch = combined["_merge"].ne("both")
        for column in usable:
            mismatch |= (
                combined[f"{column}_pbas"].astype("string").fillna("<NULL>")
                != combined[f"{column}_spending"].astype("string").fillna("<NULL>")
            )
        run.add(
            section,
            "Shared project metadata matches between PBAS and Spending",
            not mismatch.any(),
            "Shared project metadata is identical across fact tables."
            if not mismatch.any()
            else f"{int(mismatch.sum()):,} merged project records contain metadata differences.",
        )


def add_statistical_qa(
    run: ValidationRun,
    portfolio: pd.DataFrame,
    pbas: pd.DataFrame,
    spending: pd.DataFrame,
) -> None:
    section = "6. Statistical QA"

    if "ApprovedBudget" in pbas.columns:
        budgets = pd.to_numeric(pbas["ApprovedBudget"], errors="coerce")
        run.statistics["Approved Budget minimum"] = float(budgets.min())
        run.statistics["Approved Budget median"] = float(budgets.median())
        run.statistics["Approved Budget maximum"] = float(budgets.max())
        q1, q3 = budgets.quantile([0.25, 0.75])
        iqr = q3 - q1
        outliers = int(((budgets < q1 - 3 * iqr) | (budgets > q3 + 3 * iqr)).sum())
        run.warn(
            section,
            "Approved Budget distribution",
            f"Min={budgets.min():,.2f}; Median={budgets.median():,.2f}; Max={budgets.max():,.2f}; extreme-IQR rows={outliers:,}.",
        )

    if "Cost" in spending.columns:
        costs = pd.to_numeric(spending["Cost"], errors="coerce")
        run.statistics["Spending Cost minimum"] = float(costs.min())
        run.statistics["Spending Cost median"] = float(costs.median())
        run.statistics["Spending Cost maximum"] = float(costs.max())
        run.warn(
            section,
            "Actual spending distribution",
            f"Min={costs.min():,.2f}; Median={costs.median():,.2f}; Max={costs.max():,.2f}.",
        )

    for frame, column, label in [
        (portfolio, "ContextName", "Context mix"),
        (portfolio, "FundingType", "Funding mix"),
        (portfolio, "ProgramName", "Program mix"),
        (spending, "BudgetOutcome", "Budget outcome mix"),
        (spending, "SpendingProfile", "Spending profile mix"),
    ]:
        if column not in frame.columns:
            continue
        if frame is spending and {"ProjectNumber", "FiscalYear"}.issubset(frame.columns):
            distribution_frame = frame[["ProjectNumber", "FiscalYear", column]].drop_duplicates()
        else:
            distribution_frame = frame
        counts = distribution_frame[column].value_counts(dropna=False)
        percentages = distribution_frame[column].value_counts(normalize=True, dropna=False) * 100
        detail = "; ".join(
            f"{index}: {int(counts[index]):,} ({percentages[index]:.1f}%)"
            for index in counts.index
        )
        run.warn(section, label, detail)

    # Documentation alignment note. Current approved implementation uses Cost.
    if "Cost" in spending.columns and "ActualCost" not in spending.columns:
        run.warn(
            section,
            "Documentation alignment",
            "Fact_ProjectSpending uses the approved implementation field 'Cost'. BUSINESS_RULES.md currently names this field 'ActualCost'; align the documentation before final submission.",
        )


def write_report(run: ValidationRun) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    overall = "PASSED" if not run.failed else "FAILED"

    lines = [
        "# Steward Insights Dataset Validation Report",
        "",
        f"**Generated:** {timestamp}",
        f"**Overall result:** **{overall}**",
        "",
        "## Summary",
        "",
        markdown_table(
            [
                ["PASS", f"{len(run.passed):,}"],
                ["WARN", f"{len(run.warnings):,}"],
                ["FAIL", f"{len(run.failed):,}"],
            ],
            ["Status", "Checks"],
        ),
        "",
        "Warnings are informational or statistical-review items. Only FAIL results block the quality gate.",
        "",
    ]

    sections: list[str] = []
    for result in run.results:
        if result.section not in sections:
            sections.append(result.section)

    for section in sections:
        lines.extend([f"## {section}", ""])
        section_results = [result for result in run.results if result.section == section]
        rows = [[result.status, result.name, result.detail] for result in section_results]
        lines.extend([markdown_table(rows, ["Status", "Check", "Detail"]), ""])

    lines.extend(["## Dataset Statistics", ""])
    statistic_rows = []
    for key, value in run.statistics.items():
        if isinstance(value, float):
            display_value = f"{value:,.2f}"
        elif isinstance(value, int):
            display_value = f"{value:,}"
        else:
            display_value = str(value)
        statistic_rows.append([key, display_value])
    lines.extend([markdown_table(statistic_rows, ["Metric", "Value"]), ""])

    if run.failed:
        lines.extend([
            "## Quality Gate",
            "",
            "**DATASET VALIDATION FAILED.** Resolve all FAIL results before importing the datasets into the Power BI semantic model.",
            "",
        ])
    else:
        lines.extend([
            "## Quality Gate",
            "",
            "**ALL CRITICAL VALIDATIONS PASSED.** The generated datasets are cleared for the Power BI semantic-model phase, subject to review of the warnings above.",
            "",
        ])

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def print_console_summary(run: ValidationRun) -> None:
    print("\nSteward Insights dataset validation")
    print("=" * 38)
    for result in run.results:
        symbol = {"PASS": "[PASS]", "WARN": "[WARN]", "FAIL": "[FAIL]"}[result.status]
        print(f"{symbol} {result.name}")
        if result.status != "PASS" and result.detail:
            print(f"       {result.detail}")

    print("\n" + "=" * 38)
    print(f"PASS: {len(run.passed):,} | WARN: {len(run.warnings):,} | FAIL: {len(run.failed):,}")
    if run.failed:
        print("DATASET VALIDATION FAILED")
    else:
        print("ALL CRITICAL VALIDATIONS PASSED")
    print(f"Report: {REPORT_PATH}")


def main() -> int:
    run = ValidationRun()
    if not validate_files(run):
        write_report(run)
        print_console_summary(run)
        return 1

    try:
        portfolio = load_csv(PORTFOLIO_PATH)
        pbas = load_csv(PBAS_PATH)
        spending = load_csv(SPENDING_PATH)
    except Exception as exc:
        run.add("1. File Checks", "CSV files can be read", False, repr(exc))
        write_report(run)
        print_console_summary(run)
        return 1

    master_data = None
    try:
        master_data = load_master_data()
        if master_data is not None:
            run.add("1. File Checks", "master_data.py imports successfully", True, "Master data loaded.")
    except Exception as exc:
        run.warn("1. File Checks", "master_data.py import", f"Could not import master_data.py: {exc!r}")

    validate_portfolio(run, portfolio)
    validate_pbas(run, pbas, portfolio)
    validate_spending(run, spending, portfolio, master_data)
    validate_cross_table(run, portfolio, pbas, spending)
    add_statistical_qa(run, portfolio, pbas, spending)

    write_report(run)
    print_console_summary(run)
    return 1 if run.failed else 0


if __name__ == "__main__":
    sys.exit(main())
