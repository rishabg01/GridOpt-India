
from pathlib import Path
import hashlib
import pandas as pd

# Project folders
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RESULTS = ROOT / "results"

RESULTS.mkdir(exist_ok=True)

print("=" * 60)
print("GRIDOPT INDIA - DATA QUALITY VALIDATION")
print("=" * 60)

# ==========================================
# PART 1: DUPLICATE FILE DETECTION
# ==========================================

print("\nCHECKING DUPLICATE FILES")

hashes = {}
duplicates = []

files = sorted(
    file for file in RAW.rglob("*")
    if file.is_file() and not file.name.startswith(".")
)

for file in files:

    # Generate a unique fingerprint of file contents
    sha = hashlib.sha256()

    with file.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)

    fingerprint = sha.hexdigest()

    # Check whether identical contents already exist
    if fingerprint in hashes:

        duplicates.append({
            "first_file": str(hashes[fingerprint].relative_to(RAW)),
            "duplicate_file": str(file.relative_to(RAW)),
            "size_mb": round(file.stat().st_size / 1024**2, 3),
            "sha256": fingerprint
        })

        print("DUPLICATE:", file.relative_to(RAW))

    else:
        hashes[fingerprint] = file

duplicate_report = pd.DataFrame(
    duplicates,
    columns=[
        "first_file",
        "duplicate_file",
        "size_mb",
        "sha256"
    ]
)

duplicate_report.to_csv(
    RESULTS / "duplicate_files.csv",
    index=False
)

print("Duplicate copies found:", len(duplicates))

# ==========================================
# PART 2: NASA WEATHER DATA VALIDATION
# ==========================================

print("\nCHECKING CHANDIGARH HOURLY WEATHER")

weather_report = []

for year in [2023, 2024, 2025]:

    file = RAW / "weather" / f"chandigarh_{year}.csv"

    print("\nChecking:", file.name)

    if not file.exists():
        print("File not found")

        weather_report.append({
            "year": year,
            "status": "File missing"
        })

        continue

    try:

        # Locate the end of NASA metadata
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

        # Read weather data
        df = pd.read_csv(file, skiprows=skip)

        df.columns = df.columns.str.strip()

        # Count NASA missing-value markers
        sentinel_count = int(
            df.eq(-999).sum().sum()
        )

        # Replace unavailable measurements in memory
        df = df.replace(-999, float("nan"))

        # Construct hourly UTC timestamps
        date_parts = df[["YEAR", "MO", "DY", "HR"]].rename(
            columns={
                "YEAR": "year",
                "MO": "month",
                "DY": "day",
                "HR": "hour"
            }
        )

        timestamps = pd.to_datetime(
            date_parts,
            errors="coerce",
            utc=True
        )

        invalid_timestamps = int(
            timestamps.isna().sum()
        )

        valid_timestamps = timestamps.dropna()

        duplicate_timestamps = int(
            valid_timestamps.duplicated().sum()
        )

        # Expected hourly timestamps for the calendar year
        expected = pd.date_range(
            start=f"{year}-01-01",
            end=f"{year + 1}-01-01",
            freq="h",
            inclusive="left",
            tz="UTC"
        )

        missing_hours = len(
            expected.difference(
                pd.DatetimeIndex(valid_timestamps)
            )
        )

        # Validate weather measurements
        irradiance = pd.to_numeric(
            df["ALLSKY_SFC_SW_DWN"],
            errors="coerce"
        )

        temperature = pd.to_numeric(
            df["T2M"],
            errors="coerce"
        )

        humidity = pd.to_numeric(
            df["RH2M"],
            errors="coerce"
        )

        wind_speed = pd.to_numeric(
            df["WS10M"],
            errors="coerce"
        )

        invalid_irradiance = int(
            (irradiance < 0).sum()
        )

        invalid_humidity = int(
            ((humidity < 0) | (humidity > 100)).sum()
        )

        invalid_wind = int(
            (wind_speed < 0).sum()
        )

        # Save validation results
        record = {
            "year": year,
            "total_rows": len(df),
            "expected_year_hours": len(expected),
            "sentinel_values": sentinel_count,
            "invalid_timestamps": invalid_timestamps,
            "duplicate_timestamps": duplicate_timestamps,
            "missing_hours": missing_hours,
            "missing_irradiance": int(irradiance.isna().sum()),
            "missing_temperature": int(temperature.isna().sum()),
            "missing_humidity": int(humidity.isna().sum()),
            "missing_wind_speed": int(wind_speed.isna().sum()),
            "negative_irradiance": invalid_irradiance,
            "invalid_humidity": invalid_humidity,
            "negative_wind_speed": invalid_wind,
            "maximum_irradiance": irradiance.max(),
            "minimum_temperature": temperature.min(),
            "maximum_temperature": temperature.max(),
            "status": "Checked"
        }

        weather_report.append(record)

        for key, value in record.items():
            print(f"{key}: {value}")

    except Exception as error:

        weather_report.append({
            "year": year,
            "status": "Validation error",
            "details": str(error)
        })

        print("ERROR:", error)

# Save weather validation report
pd.DataFrame(weather_report).to_csv(
    RESULTS / "weather_validation.csv",
    index=False
)

# ==========================================
# PART 3: CHECK CAMPUS DATASET AVAILABILITY
# ==========================================

print("\nCHECKING CAMPUS DATASETS")

campus_files = [
    "All India Load Profile Data.csv",
    "IITK Load Profile Data.csv"
]

for name in campus_files:

    file = RAW / "campus" / name

    if file.exists():
        print("AVAILABLE:", name)
    else:
        print("EXTRACTION REQUIRED:", name)

print("\n" + "=" * 60)
print("DATA QUALITY VALIDATION COMPLETED")
print("=" * 60)

print("Reports generated:")
print("1. results/duplicate_files.csv")
print("2. results/weather_validation.csv")
