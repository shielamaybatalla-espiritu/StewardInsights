# Steward Insights - Project Checklist

## 1. Business Rules & Data Model

- [x] Finalize BUSINESS_RULES.md
- [ ] Finalize Star Schema
- [ ] Create Data Dictionary
- [x] Finalize Synthetic Data Business Rules

## 2. Python Data Generation

-   [x] master_data.py
-   [x] generate_project_portfolio.py
-   [x] generate_fact_pbas.py
-   [x] generate_fact_project_spending.py
-   [x] ProjectPortfolio.csv
-   [x] Fact_PBAS.csv
-   [x] Fact_ProjectSpending.csv
-   [x] Validate generated datasets

## 3. Power BI

-   [x] Dynamic Dim_Date
-   [ ] Dim_ProjectPortfolio
-   [ ] Dim_Office
-   [ ] Dim_Region
-   [ ] Dim_Context
-   [ ] Dim_SupportOffice
-   [ ] Dim_Program
-   [ ] Dim_Sector
-   [ ] Dim_Funding
-   [ ] Dim_CostCategory
-   [ ] Relationships
-   [ ] Semantic Model
-   [ ] DAX Measures
-   [ ] Dashboards

## 4. EDA

-   [ ] Dataset Overview
-   [ ] Data Dictionary
-   [ ] Missing Values
-   [ ] Duplicates
-   [ ] Outliers
-   [ ] Correlations
-   [ ] Insights

## 5. Feature Engineering

-   [ ] Train/Test Split
-   [ ] Encoding
-   [ ] Scaling
-   [ ] Feature Selection
-   [ ] PCA
-   [ ] Feature Importance

## 6. Machine Learning

-   [ ] Problem Definition
-   [ ] Baseline Model
-   [ ] Random Forest
-   [ ] XGBoost
-   [ ] Model Comparison
-   [ ] Save Best Model

## 7. Ethical AI

-   [ ] SHAP Explainability
-   [ ] Bias Analysis
-   [ ] Fairness
-   [ ] Limitations
-   [ ] Mitigation

## 8. Documentation

-   [ ] Final Report
-   [ ] EDA Report
-   [ ] Model Comparison
-   [ ] Bias & Fairness
-   [ ] Technical Architecture

## 9. Presentations

-   [ ] Technical Presentation
-   [ ] Business Presentation

## 10. GitHub

-   [ ] Repository
-   [ ] README
-   [ ] requirements.txt
-   [ ] Reproducible Code
-   [ ] Project Structure

## Decisions

-   5 Fiscal Years (FY2022--FY2026)
-   PBAS = Planning & Budget
-   Project Spending = Actuals
-   Dynamic Dim_Date
-   Synthetic dataset approved by coordinator
-   master_data.py is the single source of truth.
-   Program determines Sector.
-   National Office determines Region.
-   National Office determines Operating Context.
-   Simulate the business before training AI.
-   AI augments decision-making, not replaces it.
-   15 Programs

## 11. Capstone Completion

-   [ ] All scripts reproducible
-   [ ] All documentation finalized
-   [ ] Final Power BI demo
-   [ ] Final AI demo
-   [ ] Repository cleaned
-   [ ] Capstone ready for submission
-   [ ] Coordinator-ready submission