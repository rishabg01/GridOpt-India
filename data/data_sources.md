# GridOpt India — Data Source Register

| Source | Dataset | Application |
|---|---|---|
| CEA | Installed capacity | National capacity analysis |
| CEA | Load Generation Balance Report | Demand and supply analysis |
| CEA | Executive Summary | Generation and consumption |
| National Power Portal | Generation reports | Regional analysis |
| GRID-INDIA | Power supply position | Grid demand analysis |
| MNRE | Renewable energy statistics | Renewable growth analysis |
| NITI Aayog ICED | State energy statistics | State-wise comparison |
| NASA POWER | Hourly weather data | Solar modelling and forecasting |
| JERC | Electricity tariff orders | Cost optimization |
| Engineering model | Synthetic campus load | Microgrid simulation |
| Engineering model | Synthetic EV charging demand | Smart charging optimization |

## Data Quality Guidelines

- Preserve original datasets without modification.
- Record the source URL and reporting period.
- Record the download date.
- Verify units before analysis.
- Identify missing values.
- Clearly distinguish official data, estimated weather data and synthetic data.
- Store cleaned datasets separately from raw datasets.
- Use IST for microgrid scheduling.
- Do not use future observed data as forecasting inputs.