
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# Project folders
ROOT = Path(__file__).resolve().parents[1]

PROCESSED = ROOT / "data" / "processed"
SIMULATED = ROOT / "data" / "simulated"
FIGURES = ROOT / "results" / "figures"

FIGURES.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("GRIDOPT INDIA - EXPLORATORY DATA ANALYSIS")
print("=" * 60)

# 1. Read datasets

weather = pd.read_csv(
    PROCESSED / "weather_cleaned.csv"
)

campus = pd.read_csv(
    SIMULATED / "campus_load_2025.csv"
)

# Select 2025 weather

weather = weather[
    weather["year"] == 2025
].copy()

print("Weather records:", len(weather))
print("Campus records:", len(campus))

# ==========================================
# GRAPH 1: WEEKDAY VS WEEKEND LOAD
# ==========================================

weekday = campus[
    campus["is_weekend"] == 0
].groupby("hour")["campus_load_kw"].mean()

weekend = campus[
    campus["is_weekend"] == 1
].groupby("hour")["campus_load_kw"].mean()

plt.figure(figsize=(10, 5))

plt.plot(
    weekday.index,
    weekday.values,
    label="Weekday",
    marker="o"
)

plt.plot(
    weekend.index,
    weekend.values,
    label="Weekend",
    marker="s"
)

plt.title("Campus Daily Electricity Load Profile")
plt.xlabel("Hour of Day (IST)")
plt.ylabel("Simulated Power Demand (kW)")
plt.xticks(range(0, 24, 2))
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()

plt.savefig(
    FIGURES / "campus_daily_load.png",
    dpi=200
)

plt.close()

print("Graph 1 generated")

# ==========================================
# GRAPH 2: MONTHLY ENERGY CONSUMPTION
# ==========================================

months = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec"
]

monthly_energy = (
    campus.groupby("month")["campus_energy_kwh"]
    .sum() / 1000
)

monthly_energy = monthly_energy.reindex(range(1, 13))

plt.figure(figsize=(10, 5))

plt.bar(
    months,
    monthly_energy.values
)

plt.title("Monthly Simulated Campus Energy - 2025")
plt.xlabel("Month")
plt.ylabel("Energy Consumption (MWh)")
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    FIGURES / "monthly_campus_energy.png",
    dpi=200
)

plt.close()

print("Graph 2 generated")

# ==========================================
# GRAPH 3: DAILY SOLAR IRRADIANCE
# ==========================================

solar = weather.groupby(
    "hour"
)["solar_irradiance"].mean()

plt.figure(figsize=(10, 5))

# Weather measurements occur at half-past
# each hour after UTC-to-IST conversion.

plt.plot(
    solar.index + 0.5,
    solar.values,
    marker="o"
)

plt.fill_between(
    solar.index + 0.5,
    solar.values,
    alpha=0.2
)

plt.title("Average Daily Solar Irradiance - Chandigarh")
plt.xlabel("Hour of Day (IST)")
plt.ylabel("Solar Irradiance (Source Units)")
plt.xticks(range(0, 24, 2))
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    FIGURES / "daily_solar_irradiance.png",
    dpi=200
)

plt.close()

print("Graph 3 generated")

# ==========================================
# GRAPH 4: MONTHLY TEMPERATURE
# ==========================================

temperature = weather.groupby(
    "month"
)["temperature_c"].agg(
    ["mean", "min", "max"]
)

plt.figure(figsize=(10, 5))

plt.plot(
    months,
    temperature["mean"],
    marker="o",
    label="Mean temperature"
)

plt.fill_between(
    months,
    temperature["min"].to_numpy(),
    temperature["max"].to_numpy(),
    alpha=0.2,
    label="Minimum-Maximum range"
)

plt.title("Monthly Temperature - Chandigarh 2025")
plt.xlabel("Month")
plt.ylabel("Temperature (°C)")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    FIGURES / "monthly_temperature.png",
    dpi=200
)

plt.close()

print("Graph 4 generated")

# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n" + "=" * 60)
print("EXPLORATORY DATA ANALYSIS COMPLETED")
print("=" * 60)

print("\nMonthly campus energy (MWh):")
print(monthly_energy.round(2))

print("\nPeak weekday load hour:",
      weekday.idxmax())

print("Peak weekend load hour:",
      weekend.idxmax())

print("\nMaximum recorded temperature:",
      weather["temperature_c"].max(), "°C")

print("\nAll graphs saved to:")
print(FIGURES)
