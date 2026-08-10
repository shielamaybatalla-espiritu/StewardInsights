# Steward Insights

**Turning Data into Wise Stewardship**

> See Earlier. Understand Better. Steward Wisely.

Steward Insights is an AI-enhanced financial decision-support prototype for grant-funded humanitarian organizations. It combines Power BI, machine learning, and SHAP explainability to help finance teams identify potential year-end financial risk earlier.

## Business Problem

Traditional financial dashboards are mainly descriptive. They explain what has already happened but provide limited support for identifying which projects may end the year significantly under or over budget.

Steward Insights extends the traditional BI workflow by predicting **year-end budget utilization** from current financial performance and translating that prediction into an operational financial-health indicator.

The solution helps finance managers answer:

- What is happening now?
- What is likely to happen by year-end?
- Which projects may require attention?
- Why is the model making that prediction?

## Solution Architecture

```text
Synthetic Finance Data
        ↓
Power BI Semantic Model
        ↓
ML Feature Pipeline
        ↓
Year-End Utilization Prediction
        ↓
Financial Health Classification
        ↓
SHAP Explainability
        ↓
Power BI AI Insights
```

## Dataset

The project uses a fully synthetic financial dataset designed to simulate enterprise-style operations.

It includes:

- FY2022 to FY2025 historical data
- FY2026 current-year data
- 450 projects
- 72 National Offices
- 7 Regions
- 3 Operating Contexts
- 15 Programs
- 7 Sectors
- 4 Funding Types

The fiscal year runs from **October to September**.

FY2026 actual expenditure is available through **P10**, while planning and forecast data extend through P12.

## Core Data Tables

### Fact_PBAS

Contains planning and forecast information, including:

- Approved Budget
- Revised Budget
- National Office Forecast

### Fact_ProjectSpending

Contains actual project expenditure by fiscal period and cost category.

### ProjectPortfolio

Contains project and organizational master data.

## Machine Learning Objective

The primary machine learning task is **regression**.

The model predicts **Year-End Budget Utilization** using project financial information available at **P10**, two periods before fiscal year-end.

Predicted utilization is translated into financial-health categories:

| Financial Health | Year-End Utilization |
|---|---|
| On Track | 95% to 102% |
| Needs Review | 90% to <95% or >102% to 105% |
| High Financial Risk | <90% or >105% |

Both significant underspending and overspending are treated as financial risks.

## Model Development

A temporal evaluation strategy was used.

**Training:** FY2022 to FY2024  
**Holdout Evaluation:** FY2025  
**Observation Point:** P10

Models evaluated:

- Linear Regression
- Random Forest Regressor
- Gradient Boosting Regressor

The existing **National Office Forecast** was used as the business baseline.

## Model Results

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| National Office Forecast | 6.40 pp | 8.21 pp | -0.088 |
| Linear Regression | 3.90 pp | 4.84 pp | 0.623 |
| Random Forest | 3.52 pp | 4.51 pp | 0.672 |
| **Gradient Boosting** | **3.25 pp** | **4.18 pp** | **0.719** |

The selected Gradient Boosting model reduced average forecast error by approximately **49.2%** compared with the National Office Forecast baseline.

## Feature Engineering

Engineered features include:

- Budget Utilization
- Actual Spend YTD
- Remaining Budget
- Current Period Spend
- Prior Period Spend
- Average Monthly Spend
- Forecast Consumption %
- Forecast Variance
- Budget Revision %
- Burn Rate Index
- Project Age
- Project Duration
- Project Progress

## Feature Selection and PCA

`SelectKBest` with `f_regression` was used for feature screening.

The strongest individual predictors included:

1. Budget Utilization
2. Burn Rate Index
3. Forecast Consumption %
4. Emergency Operating Context
5. Actual Spend YTD
6. Average Monthly Spend
7. Remaining Budget

PCA was evaluated on 17 standardized numeric features.

**Six principal components retained approximately 91% of total variance.**

The final model retained the original business features rather than PCA components so that explanations remain interpretable to finance users.

## Explainable AI

SHAP is used to explain model predictions.

The strongest global drivers included:

1. Forecast Consumption %
2. Current Period Spend
3. Burn Rate Index
4. Prior Period Spend
5. Budget Utilization
6. Remaining Budget
7. National Office Forecast

For individual projects, the Power BI dashboard displays the top prediction driver, its direction, and its contribution in percentage points.

SHAP explanations represent **model contributions, not causal relationships**.

## Responsible AI

Steward Insights is designed as a **decision-support tool**, not an automated financial decision-maker.

Performance was reviewed across:

- Operating Context
- Funding Type
- Region

The model improved upon the National Office Forecast across all evaluated groups, although performance varied.

Examples:

- Development Context MAE: 2.72 pp
- Emergency Context MAE: 4.22 pp
- East Asia MAE: 2.94 pp
- West Africa MAE: 4.14 pp

Predictions should therefore be interpreted with additional caution in more volatile operational environments.

The project uses synthetic organizational and financial data and contains no beneficiary-level personal data.

## Power BI Solution

The reporting solution includes three main views:

### Executive Overview

Portfolio-level budget, spending, forecast, utilization, and variance monitoring.

### Budget & Spending

Period-level expenditure trends and cost-category analysis.

### AI Risk & Explainability

Displays:

- AI Predicted Utilization
- AI Predicted Year-End Spend
- AI vs National Office Forecast
- High Financial Risk Projects
- Project-level Financial Health
- Project-level SHAP explanations
- Global AI forecast drivers

## Repository Structure

```text
StewardInsights/
│
├── data/
├── models/
├── outputs/
├── scripts/
├── validation/
├── BUSINESS_RULES.md
├── PROJECT_BIBLE.md
├── PROJECT_CHECKLIST.md
├── .gitignore
└── README.md
```

## Reproducing the Analysis

From the project root:

```bash
python scripts/generate_project_portfolio.py
python scripts/generate_fact_pbas.py
python scripts/generate_fact_project_spending.py

python validation/validate_datasets.py

python scripts/build_ml_dataset.py
python scripts/prepare_ml_eda.py
python scripts/train_regression_models.py
python scripts/evaluate_regression_risk.py
python scripts/evaluate_model_subgroups.py
python scripts/feature_selection_pca.py
python scripts/score_current_fy.py
python scripts/explain_with_shap.py
```

## Data Disclaimer

All project and financial records in this repository are **synthetic** and were generated specifically for this capstone project.

No confidential donor, employee, organizational, or beneficiary data is included.

## Key Takeaway

Steward Insights demonstrates how an existing Power BI financial reporting environment can be extended with machine learning and explainable AI.

**BI does not get replaced by AI. AI makes BI smarter.**