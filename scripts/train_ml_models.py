from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


# =========================================================
# Steward Insights
# Model Training and Comparison
# =========================================================

DATA_DIR = Path("data") / "ml"
OUTPUT_DIR = Path("outputs") / "ml"
MODEL_DIR = Path("models")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = DATA_DIR / "ML_HistoricalSnapshots_Labeled.csv"


# =========================================================
# Load Dataset
# =========================================================

df = pd.read_csv(INPUT_FILE)

print("Historical labeled ML dataset loaded.")
print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns):,}")


# =========================================================
# Target
# =========================================================

TARGET = "FinancialHealth"

CLASS_ORDER = [
    "On Track",
    "Needs Review",
    "High Financial Risk",
]


# =========================================================
# Predictor Features
#
# IMPORTANT:
# YearEndActual, YearEndBudget, YearEndUtilization,
# and all generator-only audit fields are excluded.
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
    "MonthsElapsed",
    "MonthsRemaining",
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

print("\nNumeric features:")
print(numeric_features)

print("\nCategorical features:")
print(categorical_features)


# =========================================================
# Temporal Train/Test Split
#
# Train: FY2022-FY2024
# Test:  FY2025
#
# This prevents observation snapshots from the same
# Project-Year leaking across train and test.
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

print(
    f"Training snapshots: "
    f"{len(train_df):,}"
)

print(
    f"Testing snapshots: "
    f"{len(test_df):,}"
)

print("\nTraining target distribution:")
print(
    y_train.value_counts(
        normalize=True
    ).mul(100).round(1)
)

print("\nTesting target distribution:")
print(
    y_test.value_counts(
        normalize=True
    ).mul(100).round(1)
)


# =========================================================
# Preprocessing
# =========================================================

numeric_transformer = Pipeline(
    steps=[
        (
            "scaler",
            StandardScaler()
        )
    ]
)

categorical_transformer = Pipeline(
    steps=[
        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore"
            )
        )
    ]
)

preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            numeric_transformer,
            numeric_features
        ),
        (
            "cat",
            categorical_transformer,
            categorical_features
        ),
    ]
)


# =========================================================
# Models
# =========================================================

models = {
    "Logistic Regression": LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    ),

    "Decision Tree": DecisionTreeClassifier(
        max_depth=8,
        min_samples_leaf=15,
        class_weight="balanced",
        random_state=42
    ),

    "Random Forest": RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    ),
}


# =========================================================
# Train and Evaluate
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

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro"
    )

    weighted_f1 = f1_score(
        y_test,
        predictions,
        average="weighted"
    )

    print(
        f"Accuracy: "
        f"{accuracy:.3f}"
    )

    print(
        f"Macro F1: "
        f"{macro_f1:.3f}"
    )

    print(
        f"Weighted F1: "
        f"{weighted_f1:.3f}"
    )

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            predictions,
            labels=CLASS_ORDER,
            zero_division=0
        )
    )

    cm = confusion_matrix(
        y_test,
        predictions,
        labels=CLASS_ORDER
    )

    cm_df = pd.DataFrame(
        cm,
        index=CLASS_ORDER,
        columns=CLASS_ORDER
    )

    safe_name = (
        model_name
        .lower()
        .replace(" ", "_")
    )

    cm_df.to_csv(
        OUTPUT_DIR
        / f"{safe_name}_confusion_matrix.csv"
    )

    report = classification_report(
        y_test,
        predictions,
        labels=CLASS_ORDER,
        output_dict=True,
        zero_division=0
    )

    with open(
        OUTPUT_DIR
        / f"{safe_name}_classification_report.json",
        "w"
    ) as f:
        json.dump(
            report,
            f,
            indent=4
        )

    results.append(
        {
            "Model": model_name,
            "Accuracy": accuracy,
            "MacroF1": macro_f1,
            "WeightedF1": weighted_f1,
        }
    )

    trained_models[
        model_name
    ] = pipeline


# =========================================================
# Model Comparison
# =========================================================

results_df = pd.DataFrame(
    results
).sort_values(
    "MacroF1",
    ascending=False
)

results_df.to_csv(
    OUTPUT_DIR
    / "model_comparison.csv",
    index=False
)

print("\n========================================")
print("MODEL COMPARISON")
print("========================================")

print(
    results_df.to_string(
        index=False
    )
)


# =========================================================
# Select Best Model
#
# Macro F1 is primary because this is a
# three-class problem and each class matters.
# =========================================================

best_model_name = (
    results_df.iloc[0]["Model"]
)

best_model = trained_models[
    best_model_name
]

print("\n========================================")
print("BEST MODEL")
print("========================================")

print(best_model_name)


# =========================================================
# Save Evaluation Version
# =========================================================

evaluation_model_file = (
    MODEL_DIR
    / "best_model_evaluation.joblib"
)

joblib.dump(
    best_model,
    evaluation_model_file
)


# =========================================================
# Retrain Best Model on ALL historical years
#
# FY2022-FY2025
# This version will later score FY2026 P10.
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

final_model_file = (
    MODEL_DIR
    / "best_model_final.joblib"
)

joblib.dump(
    final_model,
    final_model_file
)


# =========================================================
# Save Feature Metadata
# =========================================================

metadata = {
    "target": TARGET,
    "numeric_features": numeric_features,
    "categorical_features": categorical_features,
    "feature_columns": feature_columns,
    "class_order": CLASS_ORDER,
    "train_years": [
        2022,
        2023,
        2024
    ],
    "test_year": 2025,
    "best_model": best_model_name,
}

with open(
    MODEL_DIR
    / "model_metadata.json",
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
print("MODEL TRAINING COMPLETE")
print("========================================")

print(
    f"Comparison saved to: "
    f"{OUTPUT_DIR / 'model_comparison.csv'}"
)

print(
    f"Evaluation model saved to: "
    f"{evaluation_model_file}"
)

print(
    f"Final model saved to: "
    f"{final_model_file}"
)