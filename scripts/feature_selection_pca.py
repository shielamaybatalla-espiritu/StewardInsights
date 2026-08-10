from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectKBest, f_regression
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# =========================================================
# Steward Insights
# Feature Selection + PCA Analysis
# =========================================================

INPUT_FILE = Path(
    "data/ml/ML_HistoricalSnapshots_Labeled.csv"
)

OUTPUT_DIR = Path("outputs/eda")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_SELECTION_FILE = (
    OUTPUT_DIR / "selectkbest_feature_scores.csv"
)

PCA_FILE = (
    OUTPUT_DIR / "pca_explained_variance.csv"
)

PCA_PLOT_FILE = (
    OUTPUT_DIR / "pca_cumulative_variance.png"
)

TARGET = "YearEndUtilization"


# =========================================================
# Features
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


# =========================================================
# Load Data
# =========================================================

df = pd.read_csv(INPUT_FILE)

# Match final model design:
# P10 snapshots only
p10 = df[
    df["PeriodNum"] == 10
].copy()

# Use training years only.
# FY2025 remains untouched for model evaluation.
train_df = p10[
    p10["FiscalYearNum"].isin(
        [2022, 2023, 2024]
    )
].copy()


numeric_features = [
    column
    for column in numeric_features
    if column in train_df.columns
]

categorical_features = [
    column
    for column in categorical_features
    if column in train_df.columns
]

feature_columns = (
    numeric_features
    + categorical_features
)

X = train_df[feature_columns]
y = train_df[TARGET]


print("\n========================================")
print("FEATURE SELECTION + PCA")
print("========================================")

print(
    f"Training rows: {len(train_df):,}"
)

print(
    f"Original predictor fields: "
    f"{len(feature_columns)}"
)


# =========================================================
# SELECTKBEST
#
# Numeric variables are standardized.
# Categorical variables are one-hot encoded.
#
# f_regression evaluates the relationship between each
# transformed predictor and YearEndUtilization.
# =========================================================

preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            StandardScaler(),
            numeric_features,
        ),
        (
            "cat",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False,
            ),
            categorical_features,
        ),
    ]
)


X_transformed = preprocessor.fit_transform(X)

feature_names = (
    preprocessor.get_feature_names_out()
)

print(
    f"Features after encoding: "
    f"{len(feature_names)}"
)


# Use SelectKBest as a feature-screening exercise.
# We rank all predictors and identify the top 15.

k = min(
    15,
    len(feature_names)
)

selector = SelectKBest(
    score_func=f_regression,
    k=k,
)

selector.fit(
    X_transformed,
    y,
)


feature_scores = pd.DataFrame(
    {
        "TransformedFeature":
            feature_names,

        "FScore":
            selector.scores_,

        "PValue":
            selector.pvalues_,

        "SelectedTop15":
            selector.get_support(),
    }
)


# Clean the transformed feature names for readability
feature_scores[
    "Feature"
] = (
    feature_scores[
        "TransformedFeature"
    ]
    .str.replace(
        r"^[^_]+__",
        "",
        regex=True,
    )
)


feature_scores = (
    feature_scores
    .sort_values(
        "FScore",
        ascending=False,
    )
    .reset_index(drop=True)
)


feature_scores[
    "Rank"
] = (
    np.arange(
        1,
        len(feature_scores) + 1
    )
)


feature_scores[
    [
        "Rank",
        "Feature",
        "TransformedFeature",
        "FScore",
        "PValue",
        "SelectedTop15",
    ]
].to_csv(
    FEATURE_SELECTION_FILE,
    index=False,
)


print("\n========================================")
print("SELECTKBEST - TOP 15 FEATURES")
print("========================================")

print(
    feature_scores[
        [
            "Rank",
            "Feature",
            "FScore",
            "PValue",
        ]
    ]
    .head(15)
    .to_string(
        index=False,
        formatters={
            "FScore":
                "{:.3f}".format,

            "PValue":
                "{:.4g}".format,
        },
    )
)


# =========================================================
# PCA
#
# PCA is applied only to continuous/numeric predictors.
# One-hot categorical variables are excluded because
# PCA on dummy variables is less meaningful for this
# business interpretation exercise.
# =========================================================

scaler = StandardScaler()

X_numeric_scaled = (
    scaler.fit_transform(
        train_df[
            numeric_features
        ]
    )
)


pca = PCA()

pca.fit(
    X_numeric_scaled
)


explained_variance = (
    pca.explained_variance_ratio_
)

cumulative_variance = (
    np.cumsum(
        explained_variance
    )
)


components_90 = (
    np.argmax(
        cumulative_variance >= 0.90
    )
    + 1
)


pca_results = pd.DataFrame(
    {
        "Component":
            np.arange(
                1,
                len(explained_variance) + 1
            ),

        "ExplainedVarianceRatio":
            explained_variance,

        "CumulativeVariance":
            cumulative_variance,
    }
)


pca_results.to_csv(
    PCA_FILE,
    index=False,
)


print("\n========================================")
print("PCA")
print("========================================")

print(
    f"Numeric features analysed: "
    f"{len(numeric_features)}"
)

print(
    "Components required to retain "
    f"at least 90% variance: "
    f"{components_90}"
)

print(
    "Cumulative variance retained: "
    f"{cumulative_variance[components_90 - 1]:.1%}"
)


print("\nFirst 10 Components:")

print(
    pca_results
    .head(10)
    .to_string(
        index=False,
        formatters={
            "ExplainedVarianceRatio":
                "{:.3f}".format,

            "CumulativeVariance":
                "{:.1%}".format,
        },
    )
)


# =========================================================
# PCA Plot
# =========================================================

plt.figure(
    figsize=(8, 5)
)

plt.plot(
    pca_results["Component"],
    pca_results[
        "CumulativeVariance"
    ],
    marker="o",
)

plt.axhline(
    y=0.90,
    linestyle="--",
)

plt.axvline(
    x=components_90,
    linestyle="--",
)

plt.xlabel(
    "Number of Principal Components"
)

plt.ylabel(
    "Cumulative Explained Variance"
)

plt.title(
    "PCA Cumulative Explained Variance"
)

plt.ylim(
    0,
    1.05,
)

plt.tight_layout()

plt.savefig(
    PCA_PLOT_FILE,
    dpi=200,
)

plt.close()


# =========================================================
# Final Summary
# =========================================================

print("\n========================================")
print("ANALYSIS COMPLETE")
print("========================================")

print(
    "\nSelectKBest output:"
    f"\n{FEATURE_SELECTION_FILE}"
)

print(
    "\nPCA output:"
    f"\n{PCA_FILE}"
)

print(
    "\nPCA chart:"
    f"\n{PCA_PLOT_FILE}"
)

print(
    "\nInterpretation:"
)

print(
    "- SelectKBest was used to assess which "
    "encoded predictors had the strongest "
    "individual statistical relationship "
    "with year-end utilization."
)

print(
    "- PCA was evaluated as a dimensionality "
    "reduction technique on standardized "
    "numeric predictors."
)

print(
    "- The final Gradient Boosting model "
    "retains the original business features "
    "rather than PCA components so that SHAP "
    "explanations remain interpretable to "
    "finance users."
)