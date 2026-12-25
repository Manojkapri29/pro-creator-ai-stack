---
name: data-analyst-pro
description: End-to-end data analysis, SQL querying on local files with DuckDB, high-speed DataFrame workflows with Polars and Pandas, statistical hypothesis testing, anomaly detection, publication-grade visualizations (Matplotlib, Seaborn, Plotly), and executive reporting. Use when the user asks to analyze CSV/Excel/Parquet/JSON datasets, clean messy data, run SQL analytics, build KPI dashboards, perform A/B testing or forecasting, or turn raw data into business insights.
---
# Data Analyst Pro

Use this skill for rigorous, reproducible data analysis and executive storytelling.

## 1. Environment Check & Auto-Bootstrap

Ensure core analytics tools are available:

```bash
python3 -c "import pandas, polars, duckdb, scipy, matplotlib, seaborn, plotly" 2>/dev/null \
  || pip install -q pandas polars duckdb numpy scipy scikit-learn statsmodels matplotlib seaborn plotly openpyxl tabulate
```

## 2. Standard Analysis Workflow

### Step 1: Data Audit & Profiling (Always Run First)
Before computing KPIs, inspect schema and data quality:
- Row/column counts, data types, memory usage
- Missing value % per column and exact duplicate rows
- Date range coverage, timezone consistency, and numeric outlier checks (IQR / Z-score)
- Primary key uniqueness and join cardinality checks

### Step 2: Fast Querying & Transformation
- **Large CSV/Parquet/JSON (>100 MB) or multi-table SQL**: Use **DuckDB** (`duckdb.sql("SELECT ... FROM 'data.csv'")`) or **Polars** (`pl.scan_parquet(...)`) for instant, memory-efficient SQL & aggregations.
- **Standard tabular & Excel workbooks**: Use **Pandas** + `openpyxl`.
- Keep all cleaning rules explicit and reproducible in a standalone Python script (never silently drop rows without reporting how many were dropped and why).

### Step 3: Statistical Rigor
- Always report sample size (`n`), central tendency (mean AND median when skewed), and spread (SD or IQR).
- For comparisons / A/B tests: verify assumptions, run appropriate test (`scipy.stats.ttest_ind`, `mannwhitneyu`, `chi2_contingency`, or proportion z-test), and report both **p-value** and **effect size / confidence interval**.
- For trends & forecasting: check seasonality, YoY/MoM growth rates, and rolling averages (`7d`/`28d`) before fitting regression or ARIMA/ETS models (`statsmodels`).

### Step 4: Publication-Grade Visualizations
- Static charts (`matplotlib`/`seaborn`): set clean typography, subtle gridlines, direct data labels on key bars/points, clear title stating the **takeaway** (not just "X vs Y"), subtitle with timeframe/units, and save at `dpi=200` with `bbox_inches="tight"`.
- Interactive dashboards: build self-contained HTML reports with **Plotly** or use the `generative_ui` skill for interactive inline dashboards.
- Inspect generated PNG charts with `view_file` to ensure zero overlapping labels or clipped legends.

### Step 5: Executive Deliverable Format
Structure findings top-down:
1. **Executive Summary (BLUF)**: 3-5 bullet takeaways with exact numbers.
2. **KPI Snapshot Table**: Metric, Current, Previous, Delta (%), Status.
3. **Deep-Dive Findings & Visuals**: Root causes, segment breakdowns, anomalies.
4. **Data Quality Caveats**: Missingness, exclusions, assumptions.
5. **Actionable Recommendations**: Prioritized next steps with estimated impact.

## 3. Google Workspace Integration
When working with Google Sheets, Drive datasets, or executive decks, pair this skill with the built-in `gsheets`, `gdrive`, and `gslides` skills to pull raw sheets directly and push cleaned tables or slide decks back.