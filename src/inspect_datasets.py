from pathlib import Path
import zipfile
import pandas as pd

# Locate project folders
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RESULTS = ROOT / "results"

RESULTS.mkdir(exist_ok=True)

if not RAW.is_dir():
    raise FileNotFoundError("Raw data folder not found")

inventory = []

print("=" * 60)
print("GRIDOPT INDIA - DATASET INSPECTION")
print("=" * 60)

# Find all raw datasets
files = sorted(
    file for file in RAW.rglob("*")
    if file.is_file() and not file.name.startswith(".")
)

print(f"Total files found: {len(files)}")

for file in files:

    record = {
        "file": str(file.relative_to(RAW)),
        "format": file.suffix.lower(),
        "size_mb": round(file.stat().st_size / 1024**2, 3),
        "rows": None,
        "columns": None,
        "missing_values": None,
        "details": "",
        "status": "Listed"
    }

    print("\n" + "-" * 60)
    print("File:", record["file"])
    print("Size:", record["size_mb"], "MB")

    try:

        # CSV dataset inspection
        if file.suffix.lower() == ".csv":

            skip = 0

            # Handle NASA POWER metadata
            with file.open(
                encoding="utf-8-sig",
                errors="replace"
            ) as f:

                for i in range(100):
                    line = f.readline()

                    if not line:
                        break

                    if "-END HEADER-" in line:
                        skip = i + 1
                        break

            # IIT Kanpur file has no proper header
            header = (
                None if file.name == "IITK Load Profile Data.csv"
                else 0
            )

            rows = 0
            missing = 0

            # Read in chunks to reduce memory usage
            for chunk in pd.read_csv(
                file,
                skiprows=skip,
                header=header,
                chunksize=50000,
                low_memory=False
            ):

                rows += len(chunk)
                missing += int(chunk.isna().sum().sum())

                record["columns"] = len(chunk.columns)
                record["details"] = str(chunk.columns.tolist())

            record["rows"] = rows
            record["missing_values"] = missing
            record["status"] = "Readable"

        # Excel workbook inspection
        elif file.suffix.lower() == ".xlsx":

            with pd.ExcelFile(file) as workbook:
                record["details"] = str(workbook.sheet_names)

            record["status"] = "Workbook readable"

        # ZIP archive inspection
        elif file.suffix.lower() == ".zip":

            with zipfile.ZipFile(file) as archive:
                record["details"] = str(archive.namelist())

            record["status"] = "Archive readable"

        # PDF report
        elif file.suffix.lower() == ".pdf":

            record["status"] = "Manual review required"

        else:

            record["status"] = "Other file format"

    except Exception as error:

        record["status"] = "Inspection error"
        record["details"] = str(error)

    inventory.append(record)

    print("Rows:", record["rows"])
    print("Columns:", record["columns"])
    print("Missing values:", record["missing_values"])
    print("Status:", record["status"])
    print("Details:", record["details"][:300])

# Save complete inspection report
report = pd.DataFrame(inventory)

output = RESULTS / "dataset_inventory.csv"
report.to_csv(output, index=False)

print("\n" + "=" * 60)
print("DATASET INSPECTION COMPLETED")
print("=" * 60)

print(report["status"].value_counts())
print("\nReport saved to:", output)