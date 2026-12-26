
from pathlib import Path
import pandas as pd

# Project folders
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "campus"
PROCESSED = ROOT / "data" / "processed"

PROCESSED.mkdir(parents=True, exist_ok=True)

file = RAW / "IITK Load Profile Data.csv"

print("=" * 60)
print("GRIDOPT INDIA - CAMPUS LOAD PREPROCESSING")
print("=" * 60)

# 1. Read original dataset
df = pd.read_csv(file, header=None, dtype=str)

print("Original rows:", len(df))

# 2. Assign column names
df.columns = [
    "timestamp",
    "channel_1",
    "channel_2",
    "channel_3",
    "total_load"
]

# 3. Convert timestamps
df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

invalid_rows = df["timestamp"].isna().sum()
df = df.dropna(subset=["timestamp"]).copy()

print("Removed non-measurement rows:", invalid_rows)

# 4. Convert measurements into numbers
columns = [
    "channel_1",
    "channel_2",
    "channel_3",
    "total_load"
]

for column in columns:
    df[column] = pd.to_numeric(
        df[column]
        .str.replace(",", "", regex=False)
        .str.strip(),
        errors="coerce"
    )

# 5. Check duplicate timestamps
duplicates = df["timestamp"].duplicated().sum()

print("Duplicate timestamps:", duplicates)

if duplicates > 0:
    raise ValueError("Duplicate timestamps require review")

df = df.sort_values("timestamp")
df = df.set_index("timestamp")

# 6. Create complete 5-minute timeline
expected = pd.date_range(
    start="2022-08-01",
    end="2022-09-01",
    freq="5min",
    inclusive="left"
)

missing_intervals = len(expected.difference(df.index))

print("Missing time intervals:", missing_intervals)

df = df.reindex(expected)
df.index.name = "timestamp"

# 7. Detect suspicious constant readings
load = df["total_load"].copy()
load = load.where(load >= 0)

groups = load.ne(load.shift()).cumsum()
run_lengths = load.groupby(groups).transform("size")

suspect = load.notna() & (run_lengths >= 12)

df["suspect_flatline"] = suspect

print("Suspicious constant readings:", suspect.sum())

# 8. Create quality-controlled load series
df["valid_load"] = load.mask(suspect)

# 9. Convert 5-minute data to hourly data
hourly = pd.DataFrame()

hourly["observed_load_mean"] = (
    load.resample("h").mean()
)

hourly["valid_samples"] = (
    df["valid_load"].resample("h").count()
)

hourly["missing_samples"] = (
    load.isna().resample("h").sum()
)

hourly["suspect_samples"] = (
    suspect.resample("h").sum()
)

hourly["complete_hour"] = (
    hourly["valid_samples"] == 12
)

hourly["hourly_load"] = (
    df["valid_load"]
    .resample("h")
    .mean()
    .where(hourly["complete_hour"])
)

# 10. Normalize load
peak_load = hourly["hourly_load"].max()

if pd.isna(peak_load) or peak_load <= 0:
    raise ValueError("No valid positive peak load found")

hourly["normalized_load"] = (
    hourly["hourly_load"] / peak_load
)

# 11. Scale to proposed 80 kW campus
TARGET_PEAK_KW = 80

hourly["scaled_load_kw"] = (
    hourly["normalized_load"] * TARGET_PEAK_KW
)

# 12. Add time features
hourly["hour"] = hourly.index.hour
hourly["day"] = hourly.index.day
hourly["day_of_week"] = hourly.index.dayofweek

hourly["is_weekend"] = (
    hourly["day_of_week"] >= 5
).astype(int)

# 13. Save cleaned dataset
hourly.index.name = "timestamp"
hourly = hourly.reset_index()

output = PROCESSED / "campus_load_cleaned.csv"

hourly.to_csv(output, index=False)

# Final report
print("\n" + "=" * 60)
print("CAMPUS LOAD PREPROCESSING COMPLETED")
print("=" * 60)

print("Expected 5-minute records:", len(expected))
print("Missing time intervals:", missing_intervals)
print("Suspicious readings:", suspect.sum())
print("Total hourly records:", len(hourly))

print("Complete valid hours:",
      hourly["complete_hour"].sum())

print("Hours requiring further treatment:",
      hourly["hourly_load"].isna().sum())

print("Historical peak (source units):", peak_load)

print("Scaled campus peak:",
      hourly["scaled_load_kw"].max(), "kW")

print("\nFirst five records:")
print(hourly.head())

print("\nFile saved to:")
print(output)
