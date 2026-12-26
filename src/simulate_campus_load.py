
from pathlib import Path
import pandas as pd
import numpy as np

# ==========================================
# GRIDOPT INDIA - ANNUAL CAMPUS SIMULATION
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

PROCESSED = ROOT / "data" / "processed"
SIMULATED = ROOT / "data" / "simulated"

SIMULATED.mkdir(parents=True, exist_ok=True)

TARGET_PEAK_KW = 80
SIMULATION_YEAR = 2025

print("=" * 60)
print("GRIDOPT INDIA - ANNUAL CAMPUS LOAD")
print("=" * 60)

# STEP 1: Read cleaned historical data

df = pd.read_csv(
    PROCESSED / "campus_load_cleaned.csv"
)

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="raise"
)

print("Historical hourly records:", len(df))

# STEP 2: Select reliable measurements

valid = df[
    (df["valid_samples"] == 12)
    & df["scaled_load_kw"].notna()
    & np.isfinite(df["scaled_load_kw"])
    & (df["scaled_load_kw"] >= 0)
].copy()

if valid.empty:
    raise ValueError("No valid historical load data")

print("Valid historical hours:", len(valid))

# STEP 3: Identify hour and day type

valid["hour"] = valid["timestamp"].dt.hour

valid["is_weekend"] = (
    valid["timestamp"].dt.dayofweek >= 5
).astype(int)

# STEP 4: Generate typical load profiles

profiles = valid.groupby(
    ["is_weekend", "hour"]
)["scaled_load_kw"].median()

# Fallback profile using all valid days

fallback = valid.groupby(
    "hour"
)["scaled_load_kw"].median()

print("\nTypical load profiles:")
print(profiles)

# STEP 5: Create complete 2025 timeline

timestamps = pd.date_range(
    start=f"{SIMULATION_YEAR}-01-01",
    end=f"{SIMULATION_YEAR + 1}-01-01",
    freq="h",
    inclusive="left",
    tz="Asia/Kolkata"
)

annual = pd.DataFrame({
    "timestamp_ist": timestamps
})

# STEP 6: Create time features

annual["year"] = annual["timestamp_ist"].dt.year
annual["month"] = annual["timestamp_ist"].dt.month
annual["day"] = annual["timestamp_ist"].dt.day
annual["hour"] = annual["timestamp_ist"].dt.hour

annual["day_of_week"] = (
    annual["timestamp_ist"].dt.dayofweek
)

annual["is_weekend"] = (
    annual["day_of_week"] >= 5
).astype(int)

# STEP 7: Assign hourly electricity demand

load_values = []

for row in annual.itertuples(index=False):

    key = (row.is_weekend, row.hour)

    load = profiles.get(key, np.nan)

    if pd.isna(load):
        load = fallback.get(row.hour, np.nan)

    load_values.append(load)

annual["campus_load_kw"] = load_values

# STEP 8: Validate generated values

if not np.isfinite(
    annual["campus_load_kw"]
).all():
    raise ValueError("Missing simulated load values")

if (annual["campus_load_kw"] < 0).any():
    raise ValueError("Negative campus demand detected")

# STEP 9: Scale annual peak to 80 kW

current_peak = annual["campus_load_kw"].max()

if current_peak <= 0:
    raise ValueError("Invalid simulated peak")

annual["campus_load_kw"] *= (
    TARGET_PEAK_KW / current_peak
)

# STEP 10: Calculate hourly energy consumption

TIME_STEP_HOURS = 1

annual["campus_energy_kwh"] = (
    annual["campus_load_kw"] * TIME_STEP_HOURS
)

# Label the simulated data clearly

annual["data_type"] = "synthetic"

# STEP 11: Calculate engineering indicators

peak_demand = annual["campus_load_kw"].max()

average_demand = annual["campus_load_kw"].mean()

annual_energy = annual["campus_energy_kwh"].sum()

load_factor = average_demand / peak_demand

# STEP 12: Save dataset

output = SIMULATED / "campus_load_2025.csv"

annual.to_csv(output, index=False)

# FINAL REPORT

print("\n" + "=" * 60)
print("ANNUAL CAMPUS SIMULATION COMPLETED")
print("=" * 60)

print("Total hourly records:", len(annual))

print("Missing values:",
      annual.isna().sum().sum())

print("Peak demand:",
      round(peak_demand, 2), "kW")

print("Average demand:",
      round(average_demand, 2), "kW")

print("Annual energy consumption:",
      round(annual_energy, 2), "kWh")

print("Load factor:",
      round(load_factor * 100, 2), "%")

print("\nFile saved to:")
print(output)
