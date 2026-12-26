
from pathlib import Path
import pandas as pd
import numpy as np

# ==========================================
# GRIDOPT INDIA - WEATHER PREPROCESSING
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data" / "raw" / "weather"

PROCESSED = ROOT / "data" / "processed"

PROCESSED.mkdir(parents=True, exist_ok=True)

weather_datasets = []

print("=" * 60)
print("GRIDOPT INDIA - WEATHER PREPROCESSING")
print("=" * 60)

# ==========================================
# PROCESS EACH YEAR
# ==========================================

for year in [2023, 2024, 2025]:

    file = RAW / f"chandigarh_{year}.csv"

    print("\nProcessing:", file.name)

    if not file.is_file():
        raise FileNotFoundError(file)

    # STEP 1: Find NASA metadata

    skip = 0

    with file.open(
        encoding="utf-8-sig",
        errors="replace"
    ) as f:

        for i, line in enumerate(f):

            if "-END HEADER-" in line:
                skip = i + 1
                break

            if i >= 100:
                break

    # STEP 2: Read actual measurements

    df = pd.read_csv(file, skiprows=skip)

    df.columns = df.columns.str.strip()

    raw_rows = len(df)

    # STEP 3: Standardize column names

    df = df.rename(columns={
        "ALLSKY_SFC_SW_DWN": "solar_irradiance",
        "T2M": "temperature_c",
        "WS10M": "wind_speed_ms",
        "RH2M": "relative_humidity_pct"
    })

    weather_columns = [
        "solar_irradiance",
        "temperature_c",
        "wind_speed_ms",
        "relative_humidity_pct"
    ]

    # STEP 4: Convert measurements into numbers

    for column in weather_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        df[column] = df[column].replace(
            -999,
            np.nan
        )

    # STEP 5: Construct UTC timestamps

    date_parts = df[
        ["YEAR", "MO", "DY", "HR"]
    ].rename(columns={
        "YEAR": "year",
        "MO": "month",
        "DY": "day",
        "HR": "hour"
    })

    df["timestamp_utc"] = pd.to_datetime(
        date_parts,
        errors="coerce",
        utc=True
    )

    # STEP 6: Convert UTC to Indian Standard Time

    df["timestamp_ist"] = (
        df["timestamp_utc"]
        .dt.tz_convert("Asia/Kolkata")
    )

    # STEP 7: Validate timestamps

    if df["timestamp_utc"].isna().any():
        raise ValueError(
            f"Invalid timestamps in {year}"
        )

    if df["timestamp_utc"].duplicated().any():
        raise ValueError(
            f"Duplicate timestamps in {year}"
        )

    # STEP 8: Select only the required IST year

    df = df[
        df["timestamp_ist"].dt.year == year
    ].copy()

    df = df.sort_values(
        "timestamp_ist"
    ).reset_index(drop=True)

    # STEP 9: Verify hourly coverage

    expected = pd.date_range(
        start=f"{year}-01-01 00:30",
        end=f"{year}-12-31 23:30",
        freq="h",
        tz="Asia/Kolkata"
    )

    actual = pd.DatetimeIndex(
        df["timestamp_ist"]
    )

    if not actual.equals(expected):
        raise ValueError(
            f"Incomplete hourly coverage in {year}"
        )

    # STEP 10: Validate measurements

    if not np.isfinite(
        df[weather_columns].to_numpy()
    ).all():
        raise ValueError(
            f"Missing or non-finite measurements in {year}"
        )

    if (df["solar_irradiance"] < 0).any():
        raise ValueError("Negative solar irradiance")

    if (df["wind_speed_ms"] < 0).any():
        raise ValueError("Negative wind speed")

    if not df["relative_humidity_pct"].between(
        0, 100
    ).all():
        raise ValueError("Invalid relative humidity")

    # STEP 11: Add useful time features

    df["year"] = df["timestamp_ist"].dt.year

    df["month"] = df["timestamp_ist"].dt.month

    df["day"] = df["timestamp_ist"].dt.day

    df["hour"] = df["timestamp_ist"].dt.hour

    df["minute"] = df["timestamp_ist"].dt.minute

    df["day_of_week"] = (
        df["timestamp_ist"].dt.dayofweek
    )

    # STEP 12: Keep useful columns

    df = df[
        [
            "timestamp_utc",
            "timestamp_ist",
            "year",
            "month",
            "day",
            "hour",
            "minute",
            "day_of_week",
            "solar_irradiance",
            "temperature_c",
            "wind_speed_ms",
            "relative_humidity_pct"
        ]
    ]

    weather_datasets.append(df)

    print("Original rows:", raw_rows)
    print("Processed rows:", len(df))
    print("Missing values:", df.isna().sum().sum())
    print("Start:", df["timestamp_ist"].min())
    print("End:", df["timestamp_ist"].max())
    print("Status: SUCCESS")

# ==========================================
# COMBINE ALL THREE YEARS
# ==========================================

weather = pd.concat(
    weather_datasets,
    ignore_index=True
)

weather = weather.sort_values(
    "timestamp_ist"
).reset_index(drop=True)

if weather["timestamp_ist"].duplicated().any():
    raise ValueError("Duplicate combined timestamps")

# Save processed dataset

output = PROCESSED / "weather_cleaned.csv"

weather.to_csv(output, index=False)

# ==========================================
# FINAL REPORT
# ==========================================

print("\n" + "=" * 60)
print("WEATHER PREPROCESSING COMPLETED")
print("=" * 60)

print("Total rows:", len(weather))
print("Total columns:", len(weather.columns))
print("Missing values:", weather.isna().sum().sum())

print("\nFirst five records:")
print(weather.head())

print("\nRecords per year:")
print(weather.groupby("year").size())

print("\nFile saved to:")
print(output)
