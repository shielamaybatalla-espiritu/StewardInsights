from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd
import shap


# =========================================================
# Steward Insights
# SHAP Explainability for FY2026 P10 Predictions
# =========================================================

PREDICTIONS_FILE = Path(
    "data/ml/FY2026_P10_AI_Predictions.csv"
)

MODEL_FILE = Path(
    "models/best_regression_final.joblib"
)

METADATA_FILE = Path(
    "models/regression_model_metadata.json"
)

INSIGHTS_FILE = Path(
    "data/ml/FY2026_P10_AI_Insights.csv"
)

TOP_DRIVERS_FILE = Path(
    "data/ml/FY2026_P10_AI_TopDrivers.csv"
)

GLOBAL_IMPORTANCE_FILE = Path(
    "outputs/ml/shap_global_importance.csv"
)


# =========================================================
# Friendly Feature Names
# =========================================================

FRIENDLY_NAMES = {
    "EffectiveBudget": "Effective Budget",
    "ActualSpendYTD": "Actual Spend YTD",
    "BudgetUtilization": "Budget Utilization",
    "RemainingBudget": "Remaining Budget",
    "NOForecast": "National Office Forecast",
    "ForecastVariance": "Forecast Variance",
    "ForecastVariancePct": "Forecast Variance %",
    "BudgetRevisionPct": "Budget Revision %",
    "PeriodSpend": "Current Period Spend",
    "PriorPeriodSpend": "Prior Period Spend",
    "AvgMonthlySpend": "Average Monthly Spend",
    "SpendChangePct": "Spend Change %",
    "ForecastConsumptionPct": "Forecast Consumption %",
    "BurnRateIndex": "Burn Rate Index",
    "ProjectAgeYears": "Project Age",
    "ProjectDuration": "Project Duration",
    "ProjectProgressPct": "Project Progress %",
    "RegionName": "Region",
    "ContextName": "Operating Context",
    "FundingType": "Funding Type",
    "ProgramName": "Program",
    "SectorName": "Sector",
}


PERCENT_FEATURES = {
    "BudgetUtilization",
    "ForecastVariancePct",
    "BudgetRevisionPct",
    "SpendChangePct",
    "ForecastConsumptionPct",
    "ProjectProgressPct",
}

AMOUNT_FEATURES = {
    "EffectiveBudget",
    "ActualSpendYTD",
    "RemainingBudget",
    "NOForecast",
    "ForecastVariance",
    "PeriodSpend",
    "PriorPeriodSpend",
    "AvgMonthlySpend",
}


# =========================================================
# Helper
# =========================================================

def format_feature_value(feature, value):

    if pd.isna(value):
        return ""

    if feature in PERCENT_FEATURES:
        return f"{float(value):.1%}"

    if feature == "BurnRateIndex":
        return f"{float(value):.2f}x"

    if feature in AMOUNT_FEATURES:
        return f"{float(value):,.0f}"

    if feature in {
        "ProjectAgeYears",
        "ProjectDuration",
    }:
        return f"{float(value):.1f}"

    return str(value)


# =========================================================
# Load Data and Model
# =========================================================

df = pd.read_csv(PREDICTIONS_FILE)

model = joblib.load(MODEL_FILE)

with open(
    METADATA_FILE,
    "r"
) as f:
    metadata = json.load(f)


feature_columns = metadata["feature_columns"]
numeric_features = metadata["numeric_features"]
categorical_features = metadata["categorical_features"]

X = df[feature_columns].copy()


print("FY2026 prediction dataset loaded.")
print(f"Projects: {len(df):,}")


# =========================================================
# Access Pipeline Components
# =========================================================

preprocessor = model.named_steps["preprocessor"]
regressor = model.named_steps["model"]


# =========================================================
# Transform Features
# =========================================================

X_transformed = preprocessor.transform(X)

if hasattr(X_transformed, "toarray"):
    X_transformed = X_transformed.toarray()

X_transformed = np.asarray(
    X_transformed,
    dtype=float
)

transformed_names = (
    preprocessor.get_feature_names_out()
)


# =========================================================
# SHAP
# =========================================================

print("\nCalculating SHAP values...")

explainer = shap.TreeExplainer(
    regressor
)

shap_values = explainer.shap_values(
    X_transformed
)

shap_values = np.asarray(
    shap_values,
    dtype=float
)

base_value = float(
    np.asarray(
        explainer.expected_value
    ).reshape(-1)[0]
)


# =========================================================
# Validate SHAP Reconstruction
# =========================================================

model_predictions = regressor.predict(
    X_transformed
)

shap_predictions = (
    base_value
    + shap_values.sum(axis=1)
)

max_difference = np.max(
    np.abs(
        model_predictions
        - shap_predictions
    )
)

print(
    "Maximum SHAP reconstruction difference: "
    f"{max_difference:.10f}"
)

if max_difference > 1e-5:
    raise ValueError(
        "SHAP values do not reconcile with model predictions."
    )


# =========================================================
# Map Transformed Features Back to Original Features
#
# This combines one-hot encoded categories back into
# meaningful business features such as Program or Context.
# =========================================================

source_feature_by_index = []

for transformed_name in transformed_names:

    if "__" in transformed_name:
        raw_name = transformed_name.split(
            "__",
            1
        )[1]
    else:
        raw_name = transformed_name

    source_feature = None

    if raw_name in numeric_features:
        source_feature = raw_name

    else:
        for feature in categorical_features:

            prefix = f"{feature}_"

            if raw_name.startswith(prefix):
                source_feature = feature
                break

    if source_feature is None:
        raise ValueError(
            "Unable to map transformed feature: "
            f"{transformed_name}"
        )

    source_feature_by_index.append(
        source_feature
    )


# =========================================================
# Aggregate SHAP to Original Business Features
# =========================================================

aggregated_shap = pd.DataFrame(
    index=df.index
)

for feature in feature_columns:

    indices = [
        index
        for index, source
        in enumerate(source_feature_by_index)
        if source == feature
    ]

    if not indices:
        continue

    aggregated_shap[feature] = (
        shap_values[:, indices]
        .sum(axis=1)
    )


# =========================================================
# Global Feature Importance
# =========================================================

global_importance = []

for feature in aggregated_shap.columns:

    mean_abs_shap = (
        aggregated_shap[feature]
        .abs()
        .mean()
    )

    global_importance.append(
        {
            "Feature": feature,
            "FeatureName": FRIENDLY_NAMES.get(
                feature,
                feature
            ),
            "MeanAbsoluteSHAP": mean_abs_shap,
            "MeanAbsoluteImpactPP": (
                mean_abs_shap * 100
            ),
        }
    )


global_df = pd.DataFrame(
    global_importance
).sort_values(
    "MeanAbsoluteSHAP",
    ascending=False
)

total_importance = (
    global_df["MeanAbsoluteSHAP"]
    .sum()
)

global_df[
    "ImportanceShare"
] = (
    global_df["MeanAbsoluteSHAP"]
    / total_importance
)

global_df.to_csv(
    GLOBAL_IMPORTANCE_FILE,
    index=False
)


# =========================================================
# Top 3 Drivers Per Project
# =========================================================

top_driver_rows = []

for row_index in df.index:

    project_shap = (
        aggregated_shap
        .loc[row_index]
    )

    top_features = (
        project_shap
        .abs()
        .sort_values(
            ascending=False
        )
        .head(3)
        .index
        .tolist()
    )

    for rank, feature in enumerate(
        top_features,
        start=1
    ):

        shap_impact = float(
            project_shap[feature]
        )

        raw_value = df.loc[
            row_index,
            feature
        ]

        direction = (
            "Raises predicted utilization"
            if shap_impact > 0
            else "Lowers predicted utilization"
        )

        top_driver_rows.append(
            {
                "ProjectNumber":
                    df.loc[
                        row_index,
                        "ProjectNumber"
                    ],

                "DriverRank":
                    rank,

                "Driver":
                    FRIENDLY_NAMES.get(
                        feature,
                        feature
                    ),

                "DriverField":
                    feature,

                "DriverValue":
                    format_feature_value(
                        feature,
                        raw_value
                    ),

                "SHAPImpact":
                    shap_impact,

                "SHAPImpactPP":
                    shap_impact * 100,

                "Direction":
                    direction,
            }
        )


top_drivers_df = pd.DataFrame(
    top_driver_rows
)

top_drivers_df.to_csv(
    TOP_DRIVERS_FILE,
    index=False
)


# =========================================================
# Add Top Drivers to Main AI Dataset
# =========================================================

insights_df = df.copy()

insights_df[
    "AI_SHAP_BaseUtilization"
] = base_value


for rank in [1, 2, 3]:

    ranked = (
        top_drivers_df[
            top_drivers_df[
                "DriverRank"
            ] == rank
        ]
        .set_index(
            "ProjectNumber"
        )
    )

    insights_df[
        f"TopDriver{rank}"
    ] = (
        insights_df[
            "ProjectNumber"
        ]
        .map(
            ranked["Driver"]
        )
    )

    insights_df[
        f"TopDriver{rank}Value"
    ] = (
        insights_df[
            "ProjectNumber"
        ]
        .map(
            ranked["DriverValue"]
        )
    )

    insights_df[
        f"TopDriver{rank}ImpactPP"
    ] = (
        insights_df[
            "ProjectNumber"
        ]
        .map(
            ranked["SHAPImpactPP"]
        )
    )

    insights_df[
        f"TopDriver{rank}Direction"
    ] = (
        insights_df[
            "ProjectNumber"
        ]
        .map(
            ranked["Direction"]
        )
    )


insights_df.to_csv(
    INSIGHTS_FILE,
    index=False
)


# =========================================================
# Summary
# =========================================================

print("\n========================================")
print("SHAP EXPLAINABILITY COMPLETE")
print("========================================")

print(
    f"Projects explained: {len(df):,}"
)

print(
    f"Project-driver rows: "
    f"{len(top_drivers_df):,}"
)

print("\nTop 10 Global Drivers:")

print(
    global_df[
        [
            "FeatureName",
            "MeanAbsoluteImpactPP",
            "ImportanceShare",
        ]
    ]
    .head(10)
    .to_string(
        index=False,
        formatters={
            "MeanAbsoluteImpactPP":
                "{:.3f}".format,
            "ImportanceShare":
                "{:.1%}".format,
        }
    )
)

print(
    "\nSaved AI Insights to:"
    f"\n{INSIGHTS_FILE}"
)

print(
    "\nSaved project-level drivers to:"
    f"\n{TOP_DRIVERS_FILE}"
)

print(
    "\nSaved global SHAP importance to:"
    f"\n{GLOBAL_IMPORTANCE_FILE}"
)