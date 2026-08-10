"""Generate the Steward Insights ProjectPortfolio dataset.

The generator uses ``master_data.py`` as the single source of truth for
National Offices, Regions, Operating Contexts, Support Offices, Funding Types,
Programs, and Sectors.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence, TypeVar

import pandas as pd

import master_data


# ======================================================
# Configuration
# ======================================================

RANDOM_SEED = 20260726
START_PROJECT_NUMBER = 100001
OUTPUT_PATH = Path("data") / "ProjectPortfolio.csv"

MIN_PROJECTS_PER_OFFICE = 3
MAX_PROJECTS_PER_OFFICE = 7
TARGET_MIN_PROJECTS = 450
TARGET_MAX_PROJECTS = 500

# Allows 3-7 projects per office while strongly favoring 6 and 7.
PROJECT_COUNT_WEIGHTS: dict[int, float] = {
    3: 2,
    4: 5,
    5: 13,
    6: 30,
    7: 50,
}

# USAO is the largest Support Office, followed by KORO and CANO.
SUPPORT_OFFICE_WEIGHTS: dict[str, float] = {
    "USAO": 24,
    "KORO": 15,
    "CANO": 12,
    "AUSO": 10,
    "DEUO": 9,
    "UKOO": 8,
    "JPNO": 7,
    "SGPO": 5,
    "NZLO": 4,
    "HKGO": 3,
    "TAWO": 3,
}

# Overall target mix, adjusted below by Operating Context.
BASE_FUNDING_WEIGHTS: dict[str, float] = {
    "Child Sponsorship": 35,
    "Grants": 35,
    "Private Non-Sponsorship": 20,
    "Disaster Response": 10,
}

CONTEXT_FUNDING_MULTIPLIERS: dict[str, dict[str, float]] = {
    "DEV": {
        "Child Sponsorship": 1.35,
        "Grants": 0.80,
        "Private Non-Sponsorship": 1.30,
        "Disaster Response": 0.25,
    },
    "FRG": {
        "Child Sponsorship": 0.85,
        "Grants": 1.35,
        "Private Non-Sponsorship": 0.75,
        "Disaster Response": 1.10,
    },
    "EMR": {
        "Child Sponsorship": 0.30,
        "Grants": 1.35,
        "Private Non-Sponsorship": 0.35,
        "Disaster Response": 3.20,
    },
}

# Inclusive project-duration ranges by Funding Type.
FUNDING_DURATION_RANGES: dict[str, tuple[int, int]] = {
    "Child Sponsorship": (3, 5),
    "Grants": (1, 3),
    "Private Non-Sponsorship": (1, 3),
    "Disaster Response": (1, 2),
}

# Start years favor earlier years so the portfolio contains useful history.
START_FY_WEIGHTS: dict[int, float] = {
    2022: 25,
    2023: 23,
    2024: 21,
    2025: 18,
    2026: 13,
}

# Context affects program selection. Programs not listed retain a multiplier of 1.
CONTEXT_PROGRAM_MULTIPLIERS: dict[str, dict[str, float]] = {
    "DEV": {
        "Education": 1.35,
        "Early Childhood Development": 1.35,
        "Livelihoods": 1.35,
        "Economic Development": 1.35,
        "Community Development": 1.25,
        "Sponsorship Operations": 1.25,
        "Emergency Response": 0.25,
        "Disaster Risk Reduction": 0.65,
    },
    "FRG": {
        "WASH": 1.25,
        "Health & Nutrition": 1.25,
        "Child Protection": 1.25,
        "Gender Equality": 1.20,
        "Disaster Risk Reduction": 1.25,
        "Emergency Response": 1.15,
        "Economic Development": 0.80,
    },
    "EMR": {
        "Emergency Response": 3.00,
        "Disaster Risk Reduction": 2.00,
        "WASH": 1.65,
        "Health & Nutrition": 1.65,
        "Child Protection": 1.45,
        "Climate Resilience": 1.25,
        "Sponsorship Operations": 0.35,
        "Economic Development": 0.45,
    },
}

PROJECT_NAME_SUFFIXES: tuple[str, ...] = (
    "Initiative",
    "Programme",
    "Partnership",
    "Strengthening Project",
    "Community Project",
    "Development Initiative",
    "Resilience Programme",
    "Impact Partnership",
)

PROJECT_COLUMNS: list[str] = [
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
]


T = TypeVar("T")


# ======================================================
# Helper Functions
# ======================================================

def weighted_choice(
    rng: random.Random,
    items: Sequence[T],
    weights: Sequence[float],
) -> T:
    """Return one item using the supplied non-negative weights."""
    if not items:
        raise ValueError("weighted_choice received an empty item list.")
    if len(items) != len(weights):
        raise ValueError("Items and weights must have the same length.")
    if any(weight < 0 for weight in weights):
        raise ValueError("Weights cannot be negative.")
    if sum(weights) <= 0:
        raise ValueError("At least one weight must be greater than zero.")

    return rng.choices(list(items), weights=list(weights), k=1)[0]


def validate_configuration() -> None:
    """Validate generator settings against the master data."""
    master_data.validate_master_data()

    support_codes = {code for code, _ in master_data.SUPPORT_OFFICES}
    funding_names = {name for _, name in master_data.FUNDING_TYPES}
    program_names = {
        program["ProgramName"] for program in master_data.PROGRAMS
    }

    missing_support_weights = support_codes - set(SUPPORT_OFFICE_WEIGHTS)
    unknown_support_weights = set(SUPPORT_OFFICE_WEIGHTS) - support_codes
    if missing_support_weights or unknown_support_weights:
        raise ValueError(
            "SUPPORT_OFFICE_WEIGHTS does not match master_data. "
            f"Missing: {sorted(missing_support_weights)}; "
            f"Unknown: {sorted(unknown_support_weights)}"
        )

    for mapping_name, mapping in (
        ("BASE_FUNDING_WEIGHTS", BASE_FUNDING_WEIGHTS),
        ("FUNDING_DURATION_RANGES", FUNDING_DURATION_RANGES),
    ):
        missing = funding_names - set(mapping)
        unknown = set(mapping) - funding_names
        if missing or unknown:
            raise ValueError(
                f"{mapping_name} does not match master_data funding types. "
                f"Missing: {sorted(missing)}; Unknown: {sorted(unknown)}"
            )

    context_codes = set(master_data.CONTEXT_LOOKUP)
    for mapping_name, mapping in (
        ("CONTEXT_FUNDING_MULTIPLIERS", CONTEXT_FUNDING_MULTIPLIERS),
        ("CONTEXT_PROGRAM_MULTIPLIERS", CONTEXT_PROGRAM_MULTIPLIERS),
    ):
        if set(mapping) != context_codes:
            raise ValueError(
                f"{mapping_name} must contain exactly these contexts: "
                f"{sorted(context_codes)}"
            )

    referenced_programs = {
        name
        for context_weights in CONTEXT_PROGRAM_MULTIPLIERS.values()
        for name in context_weights
    }
    unknown_programs = referenced_programs - program_names
    if unknown_programs:
        raise ValueError(
            "CONTEXT_PROGRAM_MULTIPLIERS references unknown programs: "
            f"{sorted(unknown_programs)}"
        )

    expected_years = set(
        range(master_data.START_FISCAL_YEAR, master_data.END_FISCAL_YEAR + 1)
    )
    if set(START_FY_WEIGHTS) != expected_years:
        raise ValueError(
            "START_FY_WEIGHTS must contain every fiscal year from "
            f"FY{master_data.START_FISCAL_YEAR} to "
            f"FY{master_data.END_FISCAL_YEAR}."
        )


def allocate_project_counts(rng: random.Random) -> dict[str, int]:
    """Assign 3-7 projects per office and keep the total within target."""
    counts = {
        office["OfficeCode"]: weighted_choice(
            rng,
            list(PROJECT_COUNT_WEIGHTS),
            list(PROJECT_COUNT_WEIGHTS.values()),
        )
        for office in master_data.NATIONAL_OFFICES
    }

    # Lift a low random draw to the agreed portfolio minimum without allowing
    # any office to exceed seven projects.
    while sum(counts.values()) < TARGET_MIN_PROJECTS:
        eligible = [
            office_code
            for office_code, count in counts.items()
            if count < MAX_PROJECTS_PER_OFFICE
        ]
        if not eligible:
            raise RuntimeError("Unable to reach the minimum project target.")
        counts[rng.choice(eligible)] += 1

    # Defensive logic in case the distribution is changed in the future.
    while sum(counts.values()) > TARGET_MAX_PROJECTS:
        eligible = [
            office_code
            for office_code, count in counts.items()
            if count > MIN_PROJECTS_PER_OFFICE
        ]
        if not eligible:
            raise RuntimeError("Unable to reduce the portfolio to its maximum.")
        counts[rng.choice(eligible)] -= 1

    return counts


def choose_support_office(rng: random.Random) -> tuple[str, str]:
    """Select one Support Office using the agreed portfolio weighting."""
    offices = list(master_data.SUPPORT_OFFICES)
    weights = [SUPPORT_OFFICE_WEIGHTS[code] for code, _ in offices]
    return weighted_choice(rng, offices, weights)


def choose_funding_type(
    rng: random.Random,
    context_code: str,
) -> tuple[str, str]:
    """Select Funding Type with probabilities influenced by context."""
    funding_types = list(master_data.FUNDING_TYPES)
    multipliers = CONTEXT_FUNDING_MULTIPLIERS[context_code]
    weights = [
        BASE_FUNDING_WEIGHTS[name] * multipliers[name]
        for _, name in funding_types
    ]
    return weighted_choice(rng, funding_types, weights)


def choose_program(
    rng: random.Random,
    context_code: str,
) -> Mapping[str, Any]:
    """Select a Program with probabilities influenced by context."""
    programs = list(master_data.PROGRAMS)
    multipliers = CONTEXT_PROGRAM_MULTIPLIERS[context_code]
    weights = [multipliers.get(program["ProgramName"], 1.0) for program in programs]
    return weighted_choice(rng, programs, weights)


def choose_start_fy(rng: random.Random) -> int:
    """Select the project's starting fiscal year."""
    years = list(START_FY_WEIGHTS)
    return weighted_choice(rng, years, list(START_FY_WEIGHTS.values()))


def choose_duration(rng: random.Random, funding_type: str) -> int:
    """Generate duration using the agreed Funding Type rule."""
    minimum, maximum = FUNDING_DURATION_RANGES[funding_type]
    return rng.randint(minimum, maximum)


def generate_unique_project_name(
    rng: random.Random,
    office_name: str,
    program_name: str,
    used_names: set[str],
) -> str:
    """Create a natural NGO-style project name and guarantee uniqueness."""
    suffixes = list(PROJECT_NAME_SUFFIXES)
    rng.shuffle(suffixes)

    for suffix in suffixes:
        candidate = f"{office_name} {program_name} {suffix}"
        if candidate not in used_names:
            used_names.add(candidate)
            return candidate

    # This fallback is rarely needed, but keeps names unique if an office has
    # repeated projects under the same Program and all suffixes are exhausted.
    sequence = 2
    base_name = f"{office_name} {program_name} Initiative"
    candidate = f"{base_name} {sequence}"
    while candidate in used_names:
        sequence += 1
        candidate = f"{base_name} {sequence}"

    used_names.add(candidate)
    return candidate


def generate_project_portfolio(seed: int = RANDOM_SEED) -> pd.DataFrame:
    """Generate and return the complete ProjectPortfolio table."""
    validate_configuration()
    rng = random.Random(seed)
    project_counts = allocate_project_counts(rng)
    used_names: set[str] = set()
    records: list[dict[str, Any]] = []
    project_number = START_PROJECT_NUMBER

    for office in master_data.NATIONAL_OFFICES:
        office_code = office["OfficeCode"]
        office_name = office["OfficeName"]
        region_code = office["RegionCode"]
        context_code = office["ContextCode"]

        region_name = master_data.REGION_LOOKUP[region_code]
        context_name = master_data.CONTEXT_LOOKUP[context_code]

        for _ in range(project_counts[office_code]):
            support_code, support_name = choose_support_office(rng)
            funding_code, funding_type = choose_funding_type(rng, context_code)
            program = choose_program(rng, context_code)

            program_code = program["ProgramCode"]
            program_name = program["ProgramName"]
            sector_code = program["SectorCode"]
            sector_name = master_data.SECTOR_LOOKUP[sector_code]

            start_fy = choose_start_fy(rng)
            duration = choose_duration(rng, funding_type)
            end_fy = start_fy + duration - 1

            records.append(
                {
                    "ProjectNumber": project_number,
                    "ProjectName": generate_unique_project_name(
                        rng,
                        office_name,
                        program_name,
                        used_names,
                    ),
                    "OfficeCode": office_code,
                    "OfficeName": office_name,
                    "RegionCode": region_code,
                    "RegionName": region_name,
                    "ContextCode": context_code,
                    "ContextName": context_name,
                    "SupportOfficeCode": support_code,
                    "SupportOfficeName": support_name,
                    "FundingCode": funding_code,
                    "FundingType": funding_type,
                    "ProgramCode": program_code,
                    "ProgramName": program_name,
                    "SectorCode": sector_code,
                    "SectorName": sector_name,
                    "ProjectStartFY": start_fy,
                    "ProjectEndFY": end_fy,
                    "ProjectDuration": duration,
                }
            )
            project_number += 1

    return pd.DataFrame(records, columns=PROJECT_COLUMNS)


# ======================================================
# Validation
# ======================================================

def _assert_no_duplicates(df: pd.DataFrame, column: str) -> None:
    duplicates = df.loc[df[column].duplicated(keep=False), column].tolist()
    if duplicates:
        raise ValueError(f"Duplicate {column} values found: {duplicates[:10]}")


def validate_project_portfolio(df: pd.DataFrame) -> None:
    """Validate output structure, lineage, and agreed business rules."""
    if list(df.columns) != PROJECT_COLUMNS:
        raise ValueError("ProjectPortfolio columns do not match PROJECT_COLUMNS.")

    if df.empty:
        raise ValueError("ProjectPortfolio cannot be empty.")

    if df.isna().any().any():
        missing = df.columns[df.isna().any()].tolist()
        raise ValueError(f"ProjectPortfolio contains missing values in: {missing}")

    _assert_no_duplicates(df, "ProjectNumber")
    _assert_no_duplicates(df, "ProjectName")

    if not df["ProjectNumber"].between(100000, 999999).all():
        raise ValueError("Every ProjectNumber must be a six-digit number.")

    office_counts = df.groupby("OfficeCode").size()
    if not office_counts.between(
        MIN_PROJECTS_PER_OFFICE,
        MAX_PROJECTS_PER_OFFICE,
    ).all():
        raise ValueError("Every office must have between 3 and 7 projects.")

    if not TARGET_MIN_PROJECTS <= len(df) <= TARGET_MAX_PROJECTS:
        raise ValueError(
            f"Project count must be {TARGET_MIN_PROJECTS}-{TARGET_MAX_PROJECTS}; "
            f"found {len(df)}."
        )

    support_counts = df["SupportOfficeCode"].value_counts()
    if not (
        support_counts["USAO"]
        > support_counts["KORO"]
        > support_counts["CANO"]
    ):
        raise ValueError(
            "Support Office ranking must be USAO first, KORO second, "
            "and CANO third."
        )

    expected_duration = df["ProjectEndFY"] - df["ProjectStartFY"] + 1
    if not expected_duration.equals(df["ProjectDuration"]):
        raise ValueError("ProjectDuration does not match End FY - Start FY + 1.")

    office_lookup = master_data.OFFICE_LOOKUP
    program_lookup = master_data.PROGRAM_LOOKUP

    for row in df.itertuples(index=False):
        office = office_lookup[row.OfficeCode]
        if (
            row.OfficeName != office["OfficeName"]
            or row.RegionCode != office["RegionCode"]
            or row.RegionName != master_data.REGION_LOOKUP[office["RegionCode"]]
            or row.ContextCode != office["ContextCode"]
            or row.ContextName != master_data.CONTEXT_LOOKUP[office["ContextCode"]]
        ):
            raise ValueError(
                f"Office lineage validation failed for project {row.ProjectNumber}."
            )

        program = program_lookup[row.ProgramCode]
        if (
            row.ProgramName != program["ProgramName"]
            or row.SectorCode != program["SectorCode"]
            or row.SectorName != master_data.SECTOR_LOOKUP[program["SectorCode"]]
        ):
            raise ValueError(
                f"Program-to-Sector validation failed for project {row.ProjectNumber}."
            )

        if (
            master_data.SUPPORT_OFFICE_LOOKUP.get(row.SupportOfficeCode)
            != row.SupportOfficeName
        ):
            raise ValueError(
                f"Invalid Support Office for project {row.ProjectNumber}."
            )

        if master_data.FUNDING_TYPE_LOOKUP.get(row.FundingCode) != row.FundingType:
            raise ValueError(
                f"Invalid Funding Type for project {row.ProjectNumber}."
            )

        minimum, maximum = FUNDING_DURATION_RANGES[row.FundingType]
        if not minimum <= row.ProjectDuration <= maximum:
            raise ValueError(
                f"Invalid duration for project {row.ProjectNumber}: "
                f"{row.ProjectDuration} years for {row.FundingType}."
            )


def print_summary(df: pd.DataFrame) -> None:
    """Print a compact validation and distribution summary."""
    office_counts = df.groupby("OfficeCode").size()

    print("\nProjectPortfolio validation passed.")
    print(f"Projects generated: {len(df)}")
    print(f"National Offices: {df['OfficeCode'].nunique()}")
    print(f"Average projects per office: {office_counts.mean():.2f}")
    print(
        "Project range per office: "
        f"{office_counts.min()}-{office_counts.max()}"
    )

    print("\nSupport Office mix:")
    support_mix = (
        df["SupportOfficeCode"]
        .value_counts(normalize=True)
        .mul(100)
        .round(1)
    )
    print(support_mix.to_string())

    print("\nFunding mix:")
    funding_mix = (
        df["FundingType"]
        .value_counts(normalize=True)
        .mul(100)
        .round(1)
    )
    print(funding_mix.to_string())


def main() -> None:
    """Generate, validate, and export ProjectPortfolio.csv."""
    print("Generating Project Portfolio...")

    df = generate_project_portfolio()
    validate_project_portfolio(df)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print(df.head().to_string(index=False))
    print_summary(df)
    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
