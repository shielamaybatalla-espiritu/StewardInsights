# ======================================================
# Steward Insights - Master Data
# ======================================================

"""
Single source of truth for reusable business entities used by the
Steward Insights synthetic data generators.

Business relationships:
- National Office -> Region
- National Office -> Operating Context
- Program -> Sector
"""

from __future__ import annotations

from typing import Any, Iterable


# ======================================================
# Fiscal Calendar
# ======================================================

START_FISCAL_YEAR = 2022
NUMBER_OF_FISCAL_YEARS = 5
END_FISCAL_YEAR = START_FISCAL_YEAR + NUMBER_OF_FISCAL_YEARS - 1
CURRENT_FISCAL_YEAR = END_FISCAL_YEAR

# Existing project-density assumption retained from the previous version.
PROJECTS_PER_OFFICE = 7


# ======================================================
# Regions
# ======================================================

REGIONS = [
    ("EARO", "East Africa"),
    ("WARO", "West Africa"),
    ("SARO", "Southern Africa"),
    ("EASO", "East Asia"),
    ("SAPO", "South Asia & Pacific"),
    ("LCRO", "Latin America & Caribbean"),
    ("MEEO", "Middle East & Eastern Europe"),
]


# ======================================================
# Operating Contexts
# ======================================================

OPERATING_CONTEXTS = [
    ("DEV", "Development"),
    ("FRG", "Fragile"),
    ("EMR", "Emergency"),
]


# ======================================================
# National Offices
# ======================================================

# These are synthetic office assignments created for the capstone.
# Each office permanently belongs to one Region and one Operating Context.

NATIONAL_OFFICES = [
    # East Africa
    {
        "OfficeCode": "BDIO",
        "OfficeName": "Burundi",
        "RegionCode": "EARO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "ETHO",
        "OfficeName": "Ethiopia",
        "RegionCode": "EARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "KENO",
        "OfficeName": "Kenya",
        "RegionCode": "EARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "RWAO",
        "OfficeName": "Rwanda",
        "RegionCode": "EARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "SOMO",
        "OfficeName": "Somalia",
        "RegionCode": "EARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "SSDO",
        "OfficeName": "South Sudan",
        "RegionCode": "EARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "SDNO",
        "OfficeName": "Sudan",
        "RegionCode": "EARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "TZAO",
        "OfficeName": "Tanzania",
        "RegionCode": "EARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "UGAO",
        "OfficeName": "Uganda",
        "RegionCode": "EARO",
        "ContextCode": "DEV",
    },

    # West Africa
    {
        "OfficeCode": "BFAO",
        "OfficeName": "Burkina Faso",
        "RegionCode": "WARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "CAFO",
        "OfficeName": "Central African Republic",
        "RegionCode": "WARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "TCDO",
        "OfficeName": "Chad",
        "RegionCode": "WARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "GHAO",
        "OfficeName": "Ghana",
        "RegionCode": "WARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "MLIO",
        "OfficeName": "Mali",
        "RegionCode": "WARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "MRTO",
        "OfficeName": "Mauritania",
        "RegionCode": "WARO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "NERO",
        "OfficeName": "Niger",
        "RegionCode": "WARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "SENO",
        "OfficeName": "Senegal",
        "RegionCode": "WARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "SLEO",
        "OfficeName": "Sierra Leone",
        "RegionCode": "WARO",
        "ContextCode": "FRG",
    },

    # Southern Africa
    {
        "OfficeCode": "AGOO",
        "OfficeName": "Angola",
        "RegionCode": "SARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "CODO",
        "OfficeName": "Congo (DRC)",
        "RegionCode": "SARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "SWZO",
        "OfficeName": "Eswatini",
        "RegionCode": "SARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "LSOO",
        "OfficeName": "Lesotho",
        "RegionCode": "SARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "MWIO",
        "OfficeName": "Malawi",
        "RegionCode": "SARO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "MOZO",
        "OfficeName": "Mozambique",
        "RegionCode": "SARO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "ZAFO",
        "OfficeName": "South Africa",
        "RegionCode": "SARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "ZMBO",
        "OfficeName": "Zambia",
        "RegionCode": "SARO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "ZWEO",
        "OfficeName": "Zimbabwe",
        "RegionCode": "SARO",
        "ContextCode": "FRG",
    },

    # East Asia
    {
        "OfficeCode": "KHMO",
        "OfficeName": "Cambodia",
        "RegionCode": "EASO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "CHNO",
        "OfficeName": "China",
        "RegionCode": "EASO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "LAOO",
        "OfficeName": "Laos",
        "RegionCode": "EASO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "MNGO",
        "OfficeName": "Mongolia",
        "RegionCode": "EASO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "MMRO",
        "OfficeName": "Myanmar",
        "RegionCode": "EASO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "PRKO",
        "OfficeName": "North Korea",
        "RegionCode": "EASO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "THAO",
        "OfficeName": "Thailand",
        "RegionCode": "EASO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "VNMO",
        "OfficeName": "Vietnam",
        "RegionCode": "EASO",
        "ContextCode": "DEV",
    },

    # South Asia & Pacific
    {
        "OfficeCode": "BGDO",
        "OfficeName": "Bangladesh",
        "RegionCode": "SAPO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "INDO",
        "OfficeName": "India",
        "RegionCode": "SAPO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "IDNO",
        "OfficeName": "Indonesia",
        "RegionCode": "SAPO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "NPLO",
        "OfficeName": "Nepal",
        "RegionCode": "SAPO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "PGNO",
        "OfficeName": "Papua New Guinea",
        "RegionCode": "SAPO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "PHLO",
        "OfficeName": "Philippines",
        "RegionCode": "SAPO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "SLBO",
        "OfficeName": "Solomon Islands",
        "RegionCode": "SAPO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "LKAO",
        "OfficeName": "Sri Lanka",
        "RegionCode": "SAPO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "TLSO",
        "OfficeName": "Timor-Leste",
        "RegionCode": "SAPO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "VUTO",
        "OfficeName": "Vanuatu",
        "RegionCode": "SAPO",
        "ContextCode": "FRG",
    },

    # Latin America & Caribbean
    {
        "OfficeCode": "BOLO",
        "OfficeName": "Bolivia",
        "RegionCode": "LCRO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "COLO",
        "OfficeName": "Colombia",
        "RegionCode": "LCRO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "CRIO",
        "OfficeName": "Costa Rica",
        "RegionCode": "LCRO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "DOMO",
        "OfficeName": "Dominican Republic",
        "RegionCode": "LCRO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "ECUO",
        "OfficeName": "Ecuador",
        "RegionCode": "LCRO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "SLVO",
        "OfficeName": "El Salvador",
        "RegionCode": "LCRO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "GTMO",
        "OfficeName": "Guatemala",
        "RegionCode": "LCRO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "HTIO",
        "OfficeName": "Haiti",
        "RegionCode": "LCRO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "HNDO",
        "OfficeName": "Honduras",
        "RegionCode": "LCRO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "MEXO",
        "OfficeName": "Mexico",
        "RegionCode": "LCRO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "NICO",
        "OfficeName": "Nicaragua",
        "RegionCode": "LCRO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "PERO",
        "OfficeName": "Peru",
        "RegionCode": "LCRO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "VENO",
        "OfficeName": "Venezuela",
        "RegionCode": "LCRO",
        "ContextCode": "EMR",
    },

    # Middle East & Eastern Europe
    {
        "OfficeCode": "AFGO",
        "OfficeName": "Afghanistan",
        "RegionCode": "MEEO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "ALBO",
        "OfficeName": "Albania",
        "RegionCode": "MEEO",
        "ContextCode": "DEV",
    },
    {
        "OfficeCode": "ARMO",
        "OfficeName": "Armenia",
        "RegionCode": "MEEO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "BIHO",
        "OfficeName": "Bosnia and Herzegovina",
        "RegionCode": "MEEO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "GEOO",
        "OfficeName": "Georgia",
        "RegionCode": "MEEO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "IRQO",
        "OfficeName": "Iraq",
        "RegionCode": "MEEO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "JORO",
        "OfficeName": "Jordan",
        "RegionCode": "MEEO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "LBNO",
        "OfficeName": "Lebanon",
        "RegionCode": "MEEO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "MDAO",
        "OfficeName": "Moldova",
        "RegionCode": "MEEO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "PSEO",
        "OfficeName": "West Bank",
        "RegionCode": "MEEO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "SYRO",
        "OfficeName": "Syria",
        "RegionCode": "MEEO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "TURO",
        "OfficeName": "Türkiye",
        "RegionCode": "MEEO",
        "ContextCode": "FRG",
    },
    {
        "OfficeCode": "UKRO",
        "OfficeName": "Ukraine",
        "RegionCode": "MEEO",
        "ContextCode": "EMR",
    },
    {
        "OfficeCode": "YEMO",
        "OfficeName": "Yemen",
        "RegionCode": "MEEO",
        "ContextCode": "EMR",
    },
]


# ======================================================
# Support Offices
# ======================================================

SUPPORT_OFFICES = [
    ("AUSO", "Australia"),
    ("CANO", "Canada"),
    ("DEUO", "Germany"),
    ("HKGO", "Hong Kong"),
    ("JPNO", "Japan"),
    ("KORO", "Korea"),
    ("NZLO", "New Zealand"),
    ("SGPO", "Singapore"),
    ("TAWO", "Taiwan"),
    ("UKOO", "United Kingdom"),
    ("USAO", "United States"),
]


# ======================================================
# Funding Types
# ======================================================

FUNDING_TYPES = [
    ("F001", "Child Sponsorship"),
    ("F002", "Grants"),
    ("F003", "Private Non-Sponsorship"),
    ("F004", "Disaster Response"),
]


# ======================================================
# Sectors
# ======================================================

SECTORS = [
    ("S1001", "Education"),
    ("S2001", "Health & Nutrition"),
    ("S3001", "WASH"),
    ("S4001", "Child Protection"),
    ("S5001", "Livelihoods"),
    ("S6001", "Disaster Response"),
    ("S7001", "Advocacy"),
]


# ======================================================
# Programs
# ======================================================

PROGRAMS = [
    {
        "ProgramCode": "PRG001",
        "ProgramName": "Education",
        "SectorCode": "S1001",
    },
    {
        "ProgramCode": "PRG002",
        "ProgramName": "Health & Nutrition",
        "SectorCode": "S2001",
    },
    {
        "ProgramCode": "PRG003",
        "ProgramName": "WASH",
        "SectorCode": "S3001",
    },
    {
        "ProgramCode": "PRG004",
        "ProgramName": "Child Protection",
        "SectorCode": "S4001",
    },
    {
        "ProgramCode": "PRG005",
        "ProgramName": "Livelihoods",
        "SectorCode": "S5001",
    },
    {
        "ProgramCode": "PRG006",
        "ProgramName": "Disaster Risk Reduction",
        "SectorCode": "S6001",
    },
    {
        "ProgramCode": "PRG007",
        "ProgramName": "Economic Development",
        "SectorCode": "S5001",
    },
    {
        "ProgramCode": "PRG008",
        "ProgramName": "Community Development",
        "SectorCode": "S5001",
    },
    {
        "ProgramCode": "PRG009",
        "ProgramName": "Sponsorship Operations",
        "SectorCode": "S4001",
    },
    {
        "ProgramCode": "PRG010",
        "ProgramName": "Emergency Response",
        "SectorCode": "S6001",
    },
    {
        "ProgramCode": "PRG011",
        "ProgramName": "Advocacy",
        "SectorCode": "S7001",
    },
    {
        "ProgramCode": "PRG012",
        "ProgramName": "Faith & Development",
        "SectorCode": "S7001",
    },
    {
        "ProgramCode": "PRG013",
        "ProgramName": "Gender Equality",
        "SectorCode": "S4001",
    },
    {
        "ProgramCode": "PRG014",
        "ProgramName": "Climate Resilience",
        "SectorCode": "S6001",
    },
    {
        "ProgramCode": "PRG015",
        "ProgramName": "Early Childhood Development",
        "SectorCode": "S1001",
    },
]


# ======================================================
# Cost Categories
# ======================================================

COST_CATEGORIES = [
    "Staff Costs",
    "Travel",
    "Supplies",
    "Training",
    "Equipment",
    "Professional Services",
    "Office & Administration",
    "Monitoring & Evaluation",
    "Other Programme Costs",
]


# ======================================================
# Lookup Dictionaries
# ======================================================

REGION_LOOKUP = dict(REGIONS)
CONTEXT_LOOKUP = dict(OPERATING_CONTEXTS)
SUPPORT_OFFICE_LOOKUP = dict(SUPPORT_OFFICES)
FUNDING_TYPE_LOOKUP = dict(FUNDING_TYPES)
SECTOR_LOOKUP = dict(SECTORS)

OFFICE_LOOKUP = {
    office["OfficeCode"]: office
    for office in NATIONAL_OFFICES
}

PROGRAM_LOOKUP = {
    program["ProgramCode"]: program
    for program in PROGRAMS
}


# ======================================================
# Validation Helpers
# ======================================================

def _find_duplicates(values: Iterable[Any]) -> list[Any]:
    """Return duplicated values while preserving first duplicated appearance."""
    seen: set[Any] = set()
    duplicates: list[Any] = []

    for value in values:
        if value in seen and value not in duplicates:
            duplicates.append(value)
        seen.add(value)

    return duplicates


def _validate_unique_codes(
    records: Iterable[Any],
    entity_name: str,
    code_field: str | None = None,
) -> None:
    """Validate that an entity collection does not contain duplicate codes."""
    if code_field is None:
        codes = [record[0] for record in records]
    else:
        codes = [record[code_field] for record in records]

    duplicates = _find_duplicates(codes)

    if duplicates:
        raise ValueError(
            f"{entity_name} contains duplicate codes: {duplicates}"
        )


def validate_regions() -> None:
    """Validate Region master data."""
    _validate_unique_codes(REGIONS, "REGIONS")

    if len(REGIONS) != 7:
        raise ValueError(
            f"REGIONS must contain exactly 7 records; found {len(REGIONS)}."
        )


def validate_contexts() -> None:
    """Validate Operating Context master data."""
    _validate_unique_codes(OPERATING_CONTEXTS, "OPERATING_CONTEXTS")

    expected_context_codes = {"DEV", "FRG", "EMR"}
    actual_context_codes = {code for code, _ in OPERATING_CONTEXTS}

    if actual_context_codes != expected_context_codes:
        raise ValueError(
            "OPERATING_CONTEXTS must contain DEV, FRG, and EMR."
        )


def validate_support_offices() -> None:
    """Validate Support Office master data."""
    _validate_unique_codes(SUPPORT_OFFICES, "SUPPORT_OFFICES")

    if len(SUPPORT_OFFICES) != 11:
        raise ValueError(
            "SUPPORT_OFFICES must contain exactly 11 records; "
            f"found {len(SUPPORT_OFFICES)}."
        )


def validate_funding_types() -> None:
    """Validate Funding Type master data."""
    _validate_unique_codes(FUNDING_TYPES, "FUNDING_TYPES")

    if len(FUNDING_TYPES) != 4:
        raise ValueError(
            f"FUNDING_TYPES must contain exactly 4 records; "
            f"found {len(FUNDING_TYPES)}."
        )


def validate_sectors() -> None:
    """Validate Sector master data."""
    _validate_unique_codes(SECTORS, "SECTORS")

    if len(SECTORS) != 7:
        raise ValueError(
            f"SECTORS must contain exactly 7 records; found {len(SECTORS)}."
        )


def validate_programs() -> None:
    """Validate Program master data and Program-to-Sector relationships."""
    _validate_unique_codes(
        PROGRAMS,
        "PROGRAMS",
        code_field="ProgramCode",
    )

    if len(PROGRAMS) != 15:
        raise ValueError(
            f"PROGRAMS must contain exactly 15 records; found {len(PROGRAMS)}."
        )

    valid_sector_codes = set(SECTOR_LOOKUP)

    invalid_references = [
        program["ProgramCode"]
        for program in PROGRAMS
        if program["SectorCode"] not in valid_sector_codes
    ]

    if invalid_references:
        raise ValueError(
            "PROGRAMS contains invalid SectorCode references for: "
            f"{invalid_references}"
        )


def validate_national_offices() -> None:
    """Validate National Office master data and office relationships."""
    required_fields = {
        "OfficeCode",
        "OfficeName",
        "RegionCode",
        "ContextCode",
    }

    missing_fields = [
        office.get("OfficeCode", "<unknown>")
        for office in NATIONAL_OFFICES
        if not required_fields.issubset(office)
    ]

    if missing_fields:
        raise ValueError(
            "NATIONAL_OFFICES contains records with missing required fields: "
            f"{missing_fields}"
        )

    _validate_unique_codes(
        NATIONAL_OFFICES,
        "NATIONAL_OFFICES",
        code_field="OfficeCode",
    )

    invalid_office_codes = [
        office["OfficeCode"]
        for office in NATIONAL_OFFICES
        if len(office["OfficeCode"]) != 4
        or not office["OfficeCode"].endswith("O")
        or not office["OfficeCode"].isupper()
    ]

    if invalid_office_codes:
        raise ValueError(
            "National Office codes must use the uppercase ISO-3 code "
            f"plus O: {invalid_office_codes}"
        )

    if len(NATIONAL_OFFICES) != 72:
        raise ValueError(
            "NATIONAL_OFFICES must contain exactly 72 records; "
            f"found {len(NATIONAL_OFFICES)}."
        )

    valid_region_codes = set(REGION_LOOKUP)
    valid_context_codes = set(CONTEXT_LOOKUP)

    invalid_regions = [
        office["OfficeCode"]
        for office in NATIONAL_OFFICES
        if office["RegionCode"] not in valid_region_codes
    ]

    invalid_contexts = [
        office["OfficeCode"]
        for office in NATIONAL_OFFICES
        if office["ContextCode"] not in valid_context_codes
    ]

    if invalid_regions:
        raise ValueError(
            "NATIONAL_OFFICES contains invalid RegionCode references for: "
            f"{invalid_regions}"
        )

    if invalid_contexts:
        raise ValueError(
            "NATIONAL_OFFICES contains invalid ContextCode references for: "
            f"{invalid_contexts}"
        )


def validate_cost_categories() -> None:
    """Validate Cost Category master data."""
    duplicates = _find_duplicates(COST_CATEGORIES)

    if duplicates:
        raise ValueError(
            f"COST_CATEGORIES contains duplicates: {duplicates}"
        )

    if not COST_CATEGORIES:
        raise ValueError("COST_CATEGORIES cannot be empty.")


def validate_master_data() -> None:
    """Run all master-data validation checks."""
    validate_regions()
    validate_contexts()
    validate_national_offices()
    validate_support_offices()
    validate_funding_types()
    validate_sectors()
    validate_programs()
    validate_cost_categories()


if __name__ == "__main__":
    validate_master_data()

    print("Master data validation passed.")
    print(f"Fiscal years: FY{START_FISCAL_YEAR}-FY{END_FISCAL_YEAR}")
    print(f"National Offices: {len(NATIONAL_OFFICES)}")
    print(f"Support Offices: {len(SUPPORT_OFFICES)}")
    print(f"Regions: {len(REGIONS)}")
    print(f"Operating Contexts: {len(OPERATING_CONTEXTS)}")
    print(f"Sectors: {len(SECTORS)}")
    print(f"Programs: {len(PROGRAMS)}")
    print(f"Funding Types: {len(FUNDING_TYPES)}")
    print(f"Cost Categories: {len(COST_CATEGORIES)}")
