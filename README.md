# Where NYC's Ambulance Minutes Go

**Operations performance and equity analysis of 2.7 million life-threatening 911 ambulance calls, 2022–2026**

Capstone project · NYU SPS Accelerated Data Analytics (COOP Cohort C669) · Modou Diokhane

**[Live Tableau dashboard](https://public.tableau.com/app/profile/modou.diokhane/viz/WhereNYCsAmbulanceMinutesGoEMSResponsebyIncomeandTimeofDay/Overview)** · **[Analysis notebook](notebooks/01_analysis.ipynb)** · **[Demand forecast notebook](notebooks/02_demand_forecast.ipynb)** · **[Paper](docs/)**

![Share of life-threatening calls over 10 minutes by NYC ZIP code](images/zip_map.png)

| Where the wait goes | Long waits by income group |
|---|---|
| ![Dispatch vs. travel time by income group](images/dispatch_vs_travel.png) | ![Share of calls over 10 and 8 minutes by income group](images/long_waits_by_income.png) |
| **Dispatch is getting slower (Jan–Sep each year)** | **Travel time by hour and income group** |
| ![Average dispatch time by year, citywide and Bronx](images/dispatch_trend.png) | ![Heatmap of travel time by hour of day and income group](images/travel_heatmap.png) |

## The question

When New Yorkers call 911 for a life-threatening emergency, is the delay in **dispatch** (assigning an ambulance) or **travel** (the drive to the scene)? And does it depend on **neighborhood income** or **time of day**?

## Key findings

1. **The wait is in the drive.** Travel is about 7 minutes in every income group; dispatch is under 1 minute. Travel is about 90% of the response time measured here.
2. **Income has a small but real link to long waits.** Across ZIP codes, income explains under 1% of the differences in dispatch or travel time. But ZIP codes under $50k have 24.4% of calls over 10 minutes vs. 20.8% over $100k, a 3.5-point gap (bootstrap 95% CI 0.8–6.3). Within the same borough, each extra $100k of income is linked to dispatch about 2.6 seconds faster.
3. **Long waits cluster in the Bronx and Queens.** Rockaway Point (ZIP 11697) is the extreme, with 86% of calls over 10 minutes.
4. **Rush hour adds 29–48 seconds of travel** in every income group. With no traffic data, this is a pattern, not a cause.
5. **Dispatch is getting slower.** Comparing January–September of each year, citywide dispatch rose from 31 to 53 seconds (+75%); in the Bronx it went from 35 to 65 seconds.

**Recommendation to the NYC Council:** require quarterly ZIP-by-hour reporting from FDNY, and fund a six-month peak-hour ambulance pilot in the slowest ZIP codes, judged by the share of calls over 10 minutes.

## Skills shown

| Area | What was done |
|---|---|
| **Data extraction** | SoQL queries to the NYC Open Data (Socrata) API with server-side filtering and aggregation; year-by-year pulls with `curl` to avoid timeouts |
| **Data cleaning and validation** | Census API join on ZIP/ZCTA; every exclusion counted (invalid times, missing ZIPs, unmatched income, small ZIPs); a filter bug found and fixed (94 → 180 ZIPs) |
| **Statistics** | Call-weighted averages; OLS with 95% CIs; weighted multiple regression with borough, severity, year and time-of-day controls and ZIP-clustered standard errors; bootstrap confidence interval |
| **Machine learning** | Gradient-boosted trees forecasting calls by ZIP and hour, back-tested on 2025: about 2% lower error than "same as last year", showing demand is highly persistent and that shift-level data is needed |
| **Visualization** | Five-view Tableau Public dashboard with a ZIP-level map |
| **Communication** | 5-page policy paper and a 5-minute executive presentation with a measurable recommendation |

## Data

| Source | What it provides |
|---|---|
| [FDNY EMS Incident Dispatch Data](https://data.cityofnewyork.us/Public-Safety/EMS-Incident-Dispatch-Data/76xm-jjuj) (NYC Open Data, `76xm-jjuj`) | Dispatch, travel and total response seconds per incident |
| [U.S. Census ACS 5-year 2023](https://data.census.gov/), table B19013 | Median household income by ZIP code tabulation area |

**Scope:** severity codes 1–3 (life-threatening), valid response times, January 2022 to September 2026, and 180 ZIP codes with at least 500 calls and a Census income match: 2,715,514 incidents (98.7% of valid calls). The aggregated file has 108,299 rows representing 4,288,509 incidents (2019–2026).

## Repository contents

```
├── README.md
├── notebooks/
│   ├── 01_analysis.ipynb          # Filters, weighted averages, regressions, bootstrap, time of day, trend
│   └── 02_demand_forecast.ipynb   # Baseline ML forecast of calls by ZIP and hour
├── scripts/
│   ├── followup_queries.sh        # SoQL pulls: totals, exclusions, Jan–Sep by borough
│   └── followup_analysis.py       # Same analysis as a script; writes results.txt and zip_map.csv
├── data/
│   ├── ems_equity_2019_2026.csv   # Aggregated EMS data (108,299 rows)
│   ├── acs_income_zcta.csv        # ACS 2023 median income by ZIP
│   ├── ems_tail_zip.csv           # Calls over 8 and 10 minutes by ZIP
│   └── zip_map.csv                # One row per ZIP, used for the Tableau map
├── results/results.txt            # Output of followup_analysis.py
├── images/                        # Charts shown above
├── tableau/                       # Tableau workbook (.twbx)
└── docs/                          # Paper (PDF), slides (PDF and editable PowerPoint)
```

## How to run

```bash
pip install pandas numpy statsmodels scikit-learn matplotlib notebook
cd notebooks
jupyter notebook          # then open 01_analysis.ipynb or 02_demand_forecast.ipynb and Run All
```

## Limitations

- ZIP-level averages, not individual patients; income describes the area, not the caller.
- Patterns, not causes: the data has no traffic, staffing or ambulance-location fields.
- Severity is the code assigned at intake; calls upgraded later are not included.
- Times measured here are dispatch plus travel. The city's published 13:09 (Mayor's Management Report, fiscal 2026) also counts 911 call-taking, so the two are not directly comparable.
- 2026 covers January to September only. The forecast uses yearly hour-of-day counts, not shift-level data.

## Tools

Python (pandas, NumPy, statsmodels, scikit-learn, matplotlib) · SQL (SoQL) / Socrata API · curl · Jupyter · Tableau Public
