# Steward Insights Dataset Validation Report

**Generated:** 2026-08-11 02:57:38 Malay Peninsula Standard Time
**Overall result:** **PASSED**

## Summary

| Status | Checks |
| --- | --- |
| PASS | 52 |
| WARN | 9 |
| FAIL | 0 |

Warnings are informational or statistical-review items. Only FAIL results block the quality gate.

## 1. File Checks

| Status | Check | Detail |
| --- | --- | --- |
| PASS | ProjectPortfolio.csv exists | C:\Users\Joseph Ramon\OneDrive\Documents\StewardInsights\data\ProjectPortfolio.csv |
| PASS | Fact_PBAS.csv exists | C:\Users\Joseph Ramon\OneDrive\Documents\StewardInsights\data\Fact_PBAS.csv |
| PASS | Fact_ProjectSpending.csv exists | C:\Users\Joseph Ramon\OneDrive\Documents\StewardInsights\data\Fact_ProjectSpending.csv |
| PASS | master_data.py exists | C:\Users\Joseph Ramon\OneDrive\Documents\StewardInsights\scripts\master_data.py |
| PASS | master_data.py imports successfully | Master data loaded. |

## 2. ProjectPortfolio

| Status | Check | Detail |
| --- | --- | --- |
| PASS | Required columns are present | All required columns found. |
| PASS | No duplicate column names | No duplicate columns. |
| PASS | Required fields contain no blanks | No blank values. |
| PASS | ProjectNumber is unique | Every ProjectNumber is unique. |
| PASS | Office determines Region and Context | Relationship is consistent. |
| PASS | Program determines Sector | Relationship is consistent. |
| PASS | Support Office code determines Support Office name | Relationship is consistent. |
| PASS | Funding code determines Funding Type | Relationship is consistent. |
| PASS | Project fiscal timeline is valid | All projects end on or after their start fiscal year. |
| PASS | ProjectDuration follows EndFY - StartFY + 1 | All project durations are correct. |

## 3. Fact_PBAS

| Status | Check | Detail |
| --- | --- | --- |
| PASS | Required columns are present | All required columns found. |
| PASS | No duplicate column names | No duplicate columns. |
| PASS | Required fields contain no blanks | No blank values. |
| PASS | Grain is Project × FiscalYear × Period | No duplicate grain rows. |
| PASS | No orphan ProjectNumber values | Every PBAS project exists in ProjectPortfolio. |
| PASS | Project metadata matches ProjectPortfolio | All inherited project attributes match ProjectPortfolio. |
| PASS | FiscalYear and Period formats are valid | FiscalYear and Period values are valid. |
| PASS | Historical Project-Year records contain P01-P12 | All historical Project-Year combinations contain P01-P12. |
| PASS | FY2026 records contain P01-P12 | All FY2026 combinations contain P01-P12. |
| PASS | PBAS contains no actual-spending fields | Planning table contains no actual-spending fields. |
| PASS | ApprovedBudget contains positive numeric values | All ApprovedBudget values are positive. |
| PASS | RevisedBudget contains positive numeric values | All RevisedBudget values are positive. |
| PASS | NOForecast contains positive numeric values | All NOForecast values are positive. |
| PASS | RevisedBudget equals ApprovedBudget before P09 | No budget revision appears before P09. |
| PASS | RevisedBudget remains constant from P09 through P12 | RevisedBudget is stable after the revision period. |
| PASS | Date matches fiscal period month-end | All dates match the October-September fiscal calendar. |

## 4. Fact_ProjectSpending

| Status | Check | Detail |
| --- | --- | --- |
| PASS | Required columns are present | All required columns found. |
| PASS | No duplicate column names | No duplicate columns. |
| PASS | Required fields contain no blanks | No blank values. |
| PASS | Grain is Project × FiscalYear × Period × CostCategory | No duplicate grain rows. |
| PASS | No orphan ProjectNumber values | Every spending project exists in ProjectPortfolio. |
| PASS | Project metadata matches ProjectPortfolio | All inherited project attributes match ProjectPortfolio. |
| PASS | FiscalYear and Period formats are valid | FiscalYear and Period values are valid. |
| PASS | Historical Project-Year records contain P01-P12 | All historical Project-Year combinations contain P01-P12. |
| PASS | FY2026 records contain P01-P10 | All FY2026 combinations contain P01-P10. |
| PASS | Cost contains non-negative numeric values | All spending costs are valid and non-negative. |
| PASS | All CostCategory values exist in master_data.py | All CostCategory values are valid. |
| PASS | All configured Cost Categories appear in the dataset | Every configured Cost Category appears at least once. |
| PASS | BudgetOutcome values are valid | BudgetOutcome contains only Under, On, and Over. |
| PASS | SpendingProfile values are valid | SpendingProfile contains only approved profiles. |
| PASS | BudgetOutcome and SpendingProfile are constant within Project-Year | Metadata is constant within every Project-Year. |
| PASS | Date matches fiscal period month-end | All dates match the October-September fiscal calendar. |

## 5. Cross-table Consistency

| Status | Check | Detail |
| --- | --- | --- |
| PASS | PBAS and Spending contain the same active project set | PBAS and Spending project sets match. |
| PASS | PBAS project set is contained in ProjectPortfolio | All PBAS projects exist in ProjectPortfolio. |
| PASS | Spending project set is contained in ProjectPortfolio | All Spending projects exist in ProjectPortfolio. |
| PASS | Every Spending Project-Year-Period exists in PBAS | All actual-spending periods have a corresponding PBAS planning record. |
| WARN | PBAS periods without actual spending | 418 PBAS Project-Year-Period keys do not yet have actual spending. This is expected for FY2026 P11-P12 because PBAS stores full-year planning and forecast data while actuals stop at P10. |
| PASS | Shared project metadata matches between PBAS and Spending | Shared project metadata is identical across fact tables. |

## 6. Statistical QA

| Status | Check | Detail |
| --- | --- | --- |
| WARN | Approved Budget distribution | Min=392,000.00; Median=2,094,500.00; Max=13,187,000.00; extreme-IQR rows=12. |
| WARN | Actual spending distribution | Min=207.67; Median=14,522.71; Max=1,055,190.08. |
| WARN | Context mix | Development: 167 (37.1%); Fragile: 146 (32.4%); Emergency: 137 (30.4%) |
| WARN | Funding mix | Grants: 172 (38.2%); Child Sponsorship: 139 (30.9%); Private Non-Sponsorship: 75 (16.7%); Disaster Response: 64 (14.2%) |
| WARN | Program mix | Early Childhood Development: 39 (8.7%); Gender Equality: 36 (8.0%); Child Protection: 35 (7.8%); Climate Resilience: 34 (7.6%); Emergency Response: 33 (7.3%); Economic Development: 33 (7.3%); Education: 31 (6.9%); Disaster Risk Reduction: 30 (6.7%); Advocacy: 29 (6.4%); Livelihoods: 29 (6.4%); Community Development: 28 (6.2%); WASH: 26 (5.8%); Health & Nutrition: 25 (5.6%); Sponsorship Operations: 21 (4.7%); Faith & Development: 21 (4.7%) |
| WARN | Budget outcome mix | Under: 382 (40.9%); On: 300 (32.1%); Over: 252 (27.0%) |
| WARN | Spending profile mix | Even: 327 (35.0%); BackLoaded: 206 (22.1%); FrontLoaded: 188 (20.1%); Volatile: 137 (14.7%); Seasonal: 76 (8.1%) |
| WARN | Documentation alignment | Fact_ProjectSpending uses the approved implementation field 'Cost'. BUSINESS_RULES.md currently names this field 'ActualCost'; align the documentation before final submission. |

## Dataset Statistics

| Metric | Value |
| --- | --- |
| ProjectPortfolio rows | 450 |
| Projects | 450 |
| Fact_PBAS rows | 11,208 |
| PBAS Project-Year combinations | 934 |
| Fact_ProjectSpending rows | 97,110 |
| Spending Project-Year combinations | 934 |
| Approved Budget minimum | 392,000.00 |
| Approved Budget median | 2,094,500.00 |
| Approved Budget maximum | 13,187,000.00 |
| Spending Cost minimum | 207.67 |
| Spending Cost median | 14,522.71 |
| Spending Cost maximum | 1,055,190.08 |

## Quality Gate

**ALL CRITICAL VALIDATIONS PASSED.** The generated datasets are cleared for the Power BI semantic-model phase, subject to review of the warnings above.
