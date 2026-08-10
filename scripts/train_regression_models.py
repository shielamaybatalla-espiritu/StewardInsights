from pathlib import Path
import json
import math

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# =========================================================
# Steward Insights
# P10 Year-End Utilization Prediction
# =========================================================

DATA_DIR = Path("data") / "ml"
OUTPUT_DIR = Path("outputs") / "ml"
MODEL_DIR = Path("models")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = DATA_DIR / "ML_HistoricalSnapshots_Labeled.csv"

TARGET = "YearEndUtilization"


# =========================================================
# Load Dataset
# =========================================================

df = pd.read_csv(INPUT_FILE)

# P10 prototype only
df = df[df["PeriodNum"] == 10].copy()

print("P10 regression dataset loaded.")
print(f"Rows: {len(df):,}")


# =========================================================
# Features
#
# Only information available at P10.
# No YearEndActual / YearEndBudget / YearEndUtilization
# used as predictors.
# =========================================================

numeric_features = [
    "EffectiveBudget",
    "ActualSpendYTD",
    "BudgetUtilization",
    "RemainingBudget",
    "NOForecast",
    "ForecastVariance",
    "ForecastVariancePct",
    "BudgetRevisionPct",
    "PeriodSpend",
    "PriorPeriodSpend",
    "AvgMonthlySpend",
    "SpendChangePct",
    "ForecastConsumptionPct",
    "BurnRateIndex",
    "ProjectAgeYears",
    "ProjectDuration",
    "ProjectProgressPct",
]

categorical_features = [
    "RegionName",
    "ContextName",
    "FundingType",
    "ProgramName",
    "SectorName",
]

numeric_features = [
    c for c in numeric_features
    if c in df.columns
]

categorical_features = [
    c for c in categorical_features
    if c in df.columns
]

feature_columns = (
    numeric_features
    + categorical_features
)


# =========================================================
# Temporal Train/Test Split
#
# Train = FY2022-FY2024
# Test  = FY2025
# =========================================================

train_df = df[
    df["FiscalYearNum"].isin(
        [2022, 2023, 2024]
    )
].copy()

test_df = df[
    df["FiscalYearNum"] == 2025
].copy()

X_train = train_df[feature_columns]
y_train = train_df[TARGET]

X_test = test_df[feature_columns]
y_test = test_df[TARGET]


print("\n========================================")
print("TRAIN / TEST SPLIT")
print("========================================")

print(f"Training Project-Years: {len(train_df):,}")
print(f"Testing Project-Years: {len(test_df):,}")


# =========================================================
# Preprocessing
# =========================================================

preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            StandardScaler(),
            numeric_features
        ),
        (
            "cat",
            OneHotEncoder(
                handle_unknown="ignore"
            ),
            categorical_features
        ),
    ]
)


# =========================================================
# Regression Models
# =========================================================

models = {
    "Linear Regression": LinearRegression(),

    "Random Forest": RandomForestRegressor(
        n_estimators=400,
        max_depth=10,
        min_samples_leaf=4,
        random_state=42,
        n_jobs=-1
    ),

    "Gradient Boosting": GradientBoostingRegressor(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=3,
        random_state=42
    ),
}


# =========================================================
# Evaluate National Office Forecast Baseline
#
# At P10 the revised budget is already effective.
# Therefore:
#
# NO Forecast Utilization =
# NOForecast / EffectiveBudget
# =========================================================

test_df["NOForecastUtilization"] = (
    test_df["NOForecast"]
    / test_df["EffectiveBudget"]
)

no_mae = mean_absolute_error(
    y_test,
    test_df["NOForecastUtilization"]
)

no_rmse = math.sqrt(
    mean_squared_error(
        y_test,
        test_df["NOForecastUtilization"]
    )
)

no_r2 = r2_score(
    y_test,
    test_df["NOForecastUtilization"]
)


print("\n========================================")
print("NATIONAL OFFICE FORECAST BASELINE")
print("========================================")

print(f"MAE:  {no_mae:.4f}")
print(f"RMSE: {no_rmse:.4f}")
print(f"R2:   {no_r2:.4f}")


# =========================================================
# Train and Evaluate ML Models
# =========================================================

results = []

trained_models = {}

for model_name, model in models.items():

    print("\n========================================")
    print(model_name.upper())
    print("========================================")

    pipeline = Pipeline(
        steps=[
            (
                "preprocessor",
                preprocessor
            ),
            (
                "model",
                model
            )
        ]
    )

    pipeline.fit(
        X_train,
        y_train
    )

    predictions = pipeline.predict(
        X_test
    )

    mae = mean_absolute_error(
        y_test,
        predictions
    )

    rmse = math.sqrt(
        mean_squared_error(
            y_test,
            predictions
        )
    )

    r2 = r2_score(
        y_test,
        predictions
    )

    print(f"MAE:  {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")
    print(f"R2:   {r2:.4f}")

    results.append(
        {
            "Model": model_name,
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2,
        }
    )

    trained_models[
        model_name
    ] = pipeline


# =========================================================
# Add NO Forecast to Comparison
# =========================================================

results.append(
    {
        "Model": "National Office Forecast",
        "MAE": no_mae,
        "RMSE": no_rmse,
        "R2": no_r2,
    }
)


results_df = pd.DataFrame(
    results
).sort_values(
    "MAE"
)


print("\n========================================")
print("MODEL COMPARISON")
print("========================================")

print(
    results_df.to_string(
        index=False,
        formatters={
            "MAE": "{:.4f}".format,
            "RMSE": "{:.4f}".format,
            "R2": "{:.4f}".format,
        }
    )
)


results_df.to_csv(
    OUTPUT_DIR
    / "regression_model_comparison.csv",
    index=False
)


# =========================================================
# Choose Best ML Model
#
# National Office Forecast is a benchmark,
# not an ML candidate.
# =========================================================

ml_results = results_df[
    results_df["Model"]
    != "National Office Forecast"
].copy()

best_model_name = (
    ml_results
    .sort_values("MAE")
    .iloc[0]["Model"]
)

best_model = trained_models[
    best_model_name
]


print("\n========================================")
print("BEST ML MODEL")
print("========================================")

print(best_model_name)


# =========================================================
# Save FY2025 Predictions for Analysis
# =========================================================

test_predictions = best_model.predict(
    X_test
)

prediction_output = test_df[
    [
        "ProjectNumber",
        "FiscalYearNum",
        "ObservationPeriod",
        "ContextName",
        "ProgramName",
        "SectorName",
        "FundingType",
        "EffectiveBudget",
        "ActualSpendYTD",
        "NOForecast",
        "YearEndActual",
        "YearEndUtilization",
        "FinancialHealth",
    ]
].copy()

prediction_output[
    "AI_PredictedUtilization"
] = test_predictions

prediction_output[
    "NOForecastUtilization"
] = test_df[
    "NOForecastUtilization"
].values

prediction_output[
    "AI_AbsoluteError"
] = abs(
    prediction_output[
        "AI_PredictedUtilization"
    ]
    - prediction_output[
        "YearEndUtilization"
    ]
)

prediction_output[
    "NO_AbsoluteError"
] = abs(
    prediction_output[
        "NOForecastUtilization"
    ]
    - prediction_output[
        "YearEndUtilization"
    ]
)

prediction_output.to_csv(
    OUTPUT_DIR
    / "fy2025_regression_predictions.csv",
    index=False
)


# =========================================================
# Save Evaluation Model
# =========================================================

joblib.dump(
    best_model,
    MODEL_DIR
    / "best_regression_evaluation.joblib"
)


# =========================================================
# Retrain Best Model on FY2022-FY2025
#
# This version will score FY2026 P10.
# =========================================================

X_full = df[feature_columns]
y_full = df[TARGET]

final_model = Pipeline(
    steps=[
        (
            "preprocessor",
            preprocessor
        ),
        (
            "model",
            models[
                best_model_name
            ]
        )
    ]
)

final_model.fit(
    X_full,
    y_full
)

joblib.dump(
    final_model,
    MODEL_DIR
    / "best_regression_final.joblib"
)


# =========================================================
# Save Metadata
# =========================================================

metadata = {
    "target": TARGET,
    "observation_period": "P10",
    "train_years": [
        2022,
        2023,
        2024
    ],
    "test_year": 2025,
    "numeric_features": numeric_features,
    "categorical_features": categorical_features,
    "feature_columns": feature_columns,
    "best_model": best_model_name,
}

with open(
    MODEL_DIR
    / "regression_model_metadata.json",
    "w"
) as f:

    json.dump(
        metadata,
        f,
        indent=4
    )


# =========================================================
# Final Output
# =========================================================

print("\n========================================")
print("REGRESSION TRAINING COMPLETE")
print("========================================")

print(
    "Saved comparison to: "
    "outputs/ml/regression_model_comparison.csv"
)

print(
    "Saved FY2025 predictions to: "
    "outputs/ml/fy2025_regression_predictions.csv"
)

print(
    "Saved final model to: "
    "models/best_regression_final.joblib"
)