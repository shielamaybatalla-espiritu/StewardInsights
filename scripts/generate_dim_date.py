import pandas as pd

# Create the reporting periods for FY2026
dates = [
    ("2025-10-31", "FY2026", "P01", "Oct"),
    ("2025-11-30", "FY2026", "P02", "Nov"),
    ("2025-12-31", "FY2026", "P03", "Dec"),
    ("2026-01-31", "FY2026", "P04", "Jan"),
    ("2026-02-28", "FY2026", "P05", "Feb"),
    ("2026-03-31", "FY2026", "P06", "Mar"),
    ("2026-04-30", "FY2026", "P07", "Apr"),
    ("2026-05-31", "FY2026", "P08", "May"),
    ("2026-06-30", "FY2026", "P09", "Jun"),
    ("2026-07-31", "FY2026", "P10", "Jul"),
    ("2026-08-31", "FY2026", "P11", "Aug"),
    ("2026-09-30", "FY2026", "P12", "Sep")
]

# Create the DataFrame
dim_date = pd.DataFrame(
    dates,
    columns=[
        "Date",
        "FiscalYear",
        "Period",
        "Mon"
    ]
)

# Display the result
print(dim_date)

# Save to CSV
dim_date.to_csv("data/Dim_Date.csv", index=False)

print("\nDim_Date.csv created successfully!")