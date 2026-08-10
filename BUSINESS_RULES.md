# BUSINESS_RULES.md

# Steward Insights Business Rules

> Source of truth for all business logic, simulation rules, and implementation decisions.
>
> If code conflicts with this document, this document wins.

---

# Purpose

This document defines the business rules, data model, simulation rules, and implementation principles for the Steward Insights capstone project.

PROJECT_BIBLE.md defines the project vision.

PROJECT_CHECKLIST.md tracks implementation progress.

This document defines how the business operates.

---

# 1. Fiscal Calendar

- Fiscal Year: October to September
- Historical Years: FY2022–FY2025
- Current Year: FY2026
- Reporting Periods: P01–P12
- Fact tables are monthly (month-end date)
- Dim_Date is daily

---

# 2. Core Tables

## ProjectPortfolio (Master Data)

Stores one record per project.

### Fields

- ProjectNumber
- ProjectName
- OfficeCode
- OfficeName
- RegionCode
- RegionName
- ContextCode
- ContextName
- SupportOfficeCode
- SupportOfficeName
- FundingCode
- FundingType
- ProgramCode
- ProgramName
- SectorCode
- SectorName
- ProjectStartFY
- ProjectEndFY
- ProjectDuration

---

## Fact_PBAS

Planning and Budget data.

### Fields

- Date
- FiscalYear
- Period
- ProjectNumber
- ProjectName
- OfficeCode
- OfficeName
- RegionCode
- RegionName
- ContextCode
- ContextName
- SupportOfficeCode
- SupportOfficeName
- FundingCode
- FundingType
- ProgramCode
- ProgramName
- SectorCode
- SectorName
- ApprovedBudget
- RevisedBudget
- NOForecast

### Business Rules

- Fact_PBAS contains planning, budget, and forecast data only.
- Fact_PBAS must not contain Actual Expenditure.
- Approved Budget is the original annual budget for the project and fiscal year.
- Revised Budget equals Approved Budget until a formal revision is applied.
- Budget revision occurs once in P09 and remains effective through P12.
- National Office Forecast represents the latest year-end forecast submitted by the National Office.
- Forecast accuracy varies by Operating Context and generally improves as the fiscal year progresses.
---

## Fact_ProjectSpending

Actual project spending.

### Fields

- Date
- FiscalYear
- Period
- ProjectNumber
- ProjectName
- OfficeCode
- OfficeName
- RegionCode
- RegionName
- ContextCode
- ContextName
- ProgramCode
- ProgramName
- SectorCode
- SectorName
- CostCategory
- Cost

---
### Business Rules

- Fact_ProjectSpending is the system of record for Actual Expenditure.
- Every spending record must belong to exactly one Cost Category.
- Cost Categories are maintained in `master_data.py`.
- Actual project spending is derived by aggregating `Cost` across spending records.
- Fact_PBAS contains planning data only and must never store Actual Expenditure.
- Fact_ProjectSpending is the system of record for Actual Expenditure.
- Every spending record must belong to exactly one Cost Category.
- Actual Spend is calculated by summing `Cost`.

# 3. Master Data

## National Offices

- 72 National Offices

## Support Offices

- 11 Support Offices

## Regions

- 7 Regions

## Operating Contexts

- Development
- Fragile
- Emergency

## Sectors

- 7 Sectors

## Programs

- 15 Programs

## Funding Types

- Child Sponsorship
- Grants
- Private Non-Sponsorship
- Disaster Response

---

# 4. Project Rules

- Approximately 450–500 projects.
- Every project belongs to exactly one National Office.
- Every project belongs to exactly one Support Office.
- Every project belongs to exactly one Program.
- Every Program belongs to exactly one Sector.
- A project's Sector is derived from its Program and must never be assigned independently.
- Every project has exactly one Funding Type.
- Every project has one Start Fiscal Year.
- Every project has one End Fiscal Year.

Project Duration is calculated as:

> Project End FY − Project Start FY + 1

---

# 5. Office Master Rules

## National Office

- Every National Office belongs to exactly one Region.
- Every National Office belongs to exactly one Operating Context.
- Region and Operating Context are permanent master data attributes of the National Office.
- A National Office may manage multiple projects.
- A project cannot belong to more than one National Office.

## Region

- A Region contains one or more National Offices.
- Region information is maintained in the National Office master data.

## Operating Context

The three operating contexts are:

- Development
- Fragile
- Emergency

Operating Context influences simulation behaviour including:

- Budget planning
- Forecast accuracy
- Spending behaviour
- Financial management maturity
- Project delivery characteristics

Projects inherit their Operating Context from their assigned National Office.

---

# 6. Data Lineage Rules

The following attributes are derived from the assigned National Office:

- RegionCode
- RegionName
- ContextCode
- ContextName

These attributes are generated once in ProjectPortfolio.

Fact_PBAS and Fact_ProjectSpending inherit these values.

Fact tables must never independently assign or modify Region or Context.

---

# 7. Simulation Rules

## Guiding Principle

Generate data that reflects realistic organizational behaviour, even if doing so makes machine learning predictions more difficult.

The objective is to simulate the business first and train AI second.

## Business Rules

- Simulate realistic organizational operations, not machine learning outcomes.
- National Offices have behavioural profiles.
- Sector influences spending patterns.
- Funding Type influences project duration.
- Funding Type influences budget size.
- Funding Type influences spending behaviour.
- Revised Budgets may change during the fiscal year.
- Forecast accuracy varies by National Office.
- Real humanitarian events may influence selected fiscal years.

Historical data should appear realistic before any AI models are trained.

---

# 8. Master Data Principles

The `master_data.py` module is the single source of truth for all reusable business entities.

Generators must never hardcode:

- National Offices
- Regions
- Operating Contexts
- Support Offices
- Programs
- Sectors
- Funding Types
- Cost Categories

Business relationships must always be derived from the master data.

Examples include:

- National Office → Region
- National Office → Operating Context
- Program → Sector

Any changes to business entities or relationships must first be implemented in `master_data.py` before modifying generator logic.

---

# 9. Power BI Rules

- Star schema.
- Dim_Date is the official Date table.
- ProjectPortfolio is the master project dimension.
- Fact tables join using ProjectNumber and Date.
- IsCurrentFY identifies the current fiscal year only.
- IsCurrentPeriod identifies the equivalent reporting period across all fiscal years.
- Actual Spend measures must be derived from Fact_ProjectSpending by summing `Cost`.

---

# 10. Working Agreement

- Update this document before changing business logic.
- PROJECT_BIBLE.md defines project vision.
- PROJECT_CHECKLIST.md tracks implementation progress.
- Business Rules always override implementation convenience.
- Do not invent business logic that is not documented here.

---

# 11. Business Relationship Summary

National Office
├── Region
├── Operating Context
└── Projects

Project
├── Program
│   └── Sector
├── Support Office
├── Funding Type
└── Fiscal Timeline

ProjectPortfolio
↓
Fact_PBAS
↓
Fact_ProjectSpending


