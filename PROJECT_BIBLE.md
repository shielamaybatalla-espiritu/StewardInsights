# Steward Insights v1.0 -- Project Bible

> Source of truth for the capstone.

## Project Identity

-   **Project:** Steward Insights
-   **Subtitle:** Turning Data into Wise Stewardship
-   **Tagline:** See Earlier. Understand Better. Steward Wisely.

## Vision

Build an enterprise-inspired Decision Support System using Power BI,
Machine Learning and Explainable AI with a realistic synthetic dataset
inspired by World Vision financial operations.

## Business Problem

Traditional BI answers: - What happened?

Steward Insights answers: - What is likely to happen? - Why? - Where
should I focus? - What should I do next?

## Users

-   Global Finance Solutions
-   Regional Finance Directors
-   National Office Finance Managers
-   Support Offices
-   Executive Leadership

## Design Philosophy

-   Dashboard first.
-   AI augments decision-making.
-   Enterprise semantic model.

## Simulation Philosophy

-   Simulate business operations first.
-   Generate realistic history.
-   Train ML from history.
-   Never generate data just so the AI succeeds.

## Dataset

-   Synthetic only
-   FY2022--FY2025 historical
-   FY2026 current year
-   Monthly facts
-   Daily Date dimension

## Architecture

-   ProjectPortfolio
-   Fact_PBAS
-   Fact_ProjectSpending
-   Star schema

## Scale

-   72 National Offices
-   11 Support Offices
-   7 Regions
-   7 Sectors
-   15 Programs
-   \~450--500 Projects
-   5 Fiscal Years

## Major Dimensions

Date Project Office Support Office Region Context Program Sector Funding
Cost Category

## AI

-   Predict Year-End Expenditure
-   Overspend Risk
-   SHAP Explainability
-   Compare Approved Budget vs NO Forecast vs AI Prediction

## Simulation Behaviour

National Offices have personalities: - Operating Context - Financial
Management Maturity - Portfolio Size - Forecast Accuracy - Spending
Behaviour

Sectors, funding types and real humanitarian events influence spending
patterns.

## Power BI Principles

-   Power BI-first
-   Daily Date dimension
-   Monthly facts
-   Reusable DAX

## Working Rules

-   Check this document before coding.
-   Business rules override convenience.
-   No redesign without approval.

## Open Items

-   Final Region codes
-   Office master list
-   Context assignments
-   Simulation events
-   Final data dictionary
