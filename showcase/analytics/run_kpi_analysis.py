import json
import os
import duckdb
import numpy as np
import pandas as pd
import polars as pl
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT_DIR = "/home/antigravity/creator_showcase/02_data_analytics"
os.makedirs(OUT_DIR, exist_ok=True)

rng = np.random.default_rng(42)

# Generate realistic 60-video YouTube + Tech Creator analytics dataset (2026)
categories = ["AI & Agents", "Data Analytics", "Blender 3D", "Software Eng", "YouTube Shorts"]
thumb_styles = ["3D Neon", "Standard 2D"]

dates = pd.date_range("2026-01-05", periods=60, freq="5D")
rows = []
for i, dt in enumerate(dates):
    cat = categories[i % len(categories)]
    style = "3D Neon" if (i % 2 == 0) else "Standard 2D"
    # Base metrics by category
    cat_mult = {
        "AI & Agents": 1.45,
        "Data Analytics": 1.15,
        "Blender 3D": 1.25,
        "Software Eng": 1.05,
        "YouTube Shorts": 1.85,
    }[cat]
    style_ctr_boost = 1.9 if style == "3D Neon" else 0.0
    ctr = round(float(np.clip(rng.normal(6.2 + style_ctr_boost, 1.1), 3.1, 13.5)), 2)
    impressions = int(rng.integers(45_000, 190_000) * cat_mult * (1 + i * 0.012))
    views = int(impressions * (ctr / 100.0))
    avg_view_pct = round(float(np.clip(rng.normal(54 if cat != "YouTube Shorts" else 82, 8), 28, 96)), 1)
    duration_min = 0.8 if cat == "YouTube Shorts" else round(float(rng.uniform(7.5, 18.0)), 1)
    watch_hours = round(views * (duration_min * (avg_view_pct / 100.0)) / 60.0, 1)
    rpm_usd = 0.12 if cat == "YouTube Shorts" else round(float(rng.uniform(3.2, 6.8)), 2)
    revenue_usd = round((views / 1000.0) * rpm_usd, 2)
    subs_gained = int(views * rng.uniform(0.012, 0.028))

    rows.append({
        "video_id": f"VID-{i+1:03d}",
        "publish_date": dt.strftime("%Y-%m-%d"),
        "month": dt.strftime("%Y-%m"),
        "category": cat,
        "thumbnail_style": style,
        "impressions": impressions,
        "views": views,
        "ctr_pct": ctr,
        "duration_min": duration_min,
        "avg_view_pct": avg_view_pct,
        "watch_hours": watch_hours,
        "subs_gained": subs_gained,
        "rpm_usd": rpm_usd,
        "revenue_usd": revenue_usd,
    })

df = pd.DataFrame(rows)
csv_path = os.path.join(OUT_DIR, "creator_analytics.csv")
xlsx_path = os.path.join(OUT_DIR, "creator_analytics.xlsx")
df.to_csv(csv_path, index=False)
df.to_excel(xlsx_path, index=False, sheet_name="VideoMetrics")

# 1. Data Audit via Polars
pl_df = pl.read_csv(csv_path)
null_counts = {col: int(pl_df[col].null_count()) for col in pl_df.columns}
dup_rows = int(pl_df.is_duplicated().sum())

# 2. DuckDB SQL aggregations
cat_summary = duckdb.sql(f"""
    SELECT
        category,
        COUNT(*) AS videos,
        SUM(views) AS total_views,
        ROUND(AVG(ctr_pct), 2) AS avg_ctr,
        ROUND(AVG(avg_view_pct), 1) AS avg_retention,
        ROUND(SUM(watch_hours), 1) AS total_watch_hours,
        SUM(subs_gained) AS total_subs,
        ROUND(SUM(revenue_usd), 2) AS total_revenue
    FROM '{csv_path}'
    GROUP BY category
    ORDER BY total_revenue DESC
""").fetchdf()

monthly_summary = duckdb.sql(f"""
    SELECT
        month,
        COUNT(*) AS videos,
        SUM(views) AS views,
        ROUND(AVG(ctr_pct), 2) AS avg_ctr,
        SUM(subs_gained) AS subs,
        ROUND(SUM(revenue_usd), 2) AS revenue
    FROM '{csv_path}'
    GROUP BY month
    ORDER BY month
""").fetchdf()

# 3. Statistical A/B Test: 3D Neon vs Standard 2D Thumbnail CTR
ctr_3d = df[df["thumbnail_style"] == "3D Neon"]["ctr_pct"].values
ctr_2d = df[df["thumbnail_style"] == "Standard 2D"]["ctr_pct"].values
t_stat, p_val = stats.ttest_ind(ctr_3d, ctr_2d, equal_var=False)
lift_abs = float(np.mean(ctr_3d) - np.mean(ctr_2d))
lift_rel = float((lift_abs / np.mean(ctr_2d)) * 100.0)

# 4. Save clean JSON summary for dashboard
summary = {
    "audit": {
        "rows": len(df),
        "columns": len(df.columns),
        "missing_total": sum(null_counts.values()),
        "duplicates": dup_rows,
        "date_range": [df["publish_date"].min(), df["publish_date"].max()],
    },
    "kpis": {
        "total_views": int(df["views"].sum()),
        "total_revenue_usd": round(float(df["revenue_usd"].sum()), 2),
        "total_subs": int(df["subs_gained"].sum()),
        "total_watch_hours": round(float(df["watch_hours"].sum()), 1),
        "avg_ctr_pct": round(float(df["ctr_pct"].mean()), 2),
        "avg_retention_pct": round(float(df["avg_view_pct"].mean()), 1),
    },
    "ab_test_thumbnails": {
        "neon_3d_mean_ctr": round(float(np.mean(ctr_3d)), 2),
        "neon_3d_n": int(len(ctr_3d)),
        "standard_2d_mean_ctr": round(float(np.mean(ctr_2d)), 2),
        "standard_2d_n": int(len(ctr_2d)),
        "abs_lift_pp": round(lift_abs, 2),
        "rel_lift_pct": round(lift_rel, 1),
        "t_stat": round(float(t_stat), 3),
        "p_value": float(f"{p_val:.2e}"),
        "significant": bool(p_val < 0.05),
    },
    "by_category": cat_summary.to_dict(orient="records"),
    "by_month": monthly_summary.to_dict(orient="records"),
    "top_videos": df.sort_values("revenue_usd", ascending=False).head(8).to_dict(orient="records"),
}

summary_path = os.path.join(OUT_DIR, "kpi_summary.json")
with open(summary_path, "w") as f:
    json.dump(summary, f, indent=2)

# 5. Publication-grade static Matplotlib chart
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=200)
fig.patch.set_facecolor("#0f172a")
for ax in axes:
    ax.set_facecolor("#1e293b")
    ax.tick_params(colors="#cbd5e1", labelsize=9)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for spine in ["bottom", "left"]:
        ax.spines[spine].set_color("#475569")

# Chart 1: Revenue by Category
cats = cat_summary["category"][::-1]
revs = cat_summary["total_revenue"][::-1]
bars = axes[0].barh(cats, revs, color=["#38bdf8", "#818cf8", "#f472b6", "#2dd4bf", "#fbbf24"])
axes[0].set_title("AI & Blender 3D Drive Top Ad Revenue ($)", color="#f8fafc", fontsize=11, fontweight="bold", pad=10)
axes[0].set_xlabel("Total Revenue (USD)", color="#94a3b8", fontsize=9)
for bar, val in zip(bars, revs):
    axes[0].text(val + 30, bar.get_y() + bar.get_height()/2, f"${val:,.0f}", va="center", color="#f8fafc", fontsize=9, fontweight="bold")
axes[0].set_xlim(0, max(revs) * 1.22)

# Chart 2: A/B Test Thumbnail CTR
means = [summary["ab_test_thumbnails"]["standard_2d_mean_ctr"], summary["ab_test_thumbnails"]["neon_3d_mean_ctr"]]
labels = ["Standard 2D\n(n=30)", "3D Neon (Blender)\n(n=30)"]
b2 = axes[1].bar(labels, means, color=["#64748b", "#06b6d4"], width=0.5)
axes[1].set_title(f"3D Neon Thumbnails Boost CTR +{lift_rel:.1f}% (p={p_val:.1e})", color="#f8fafc", fontsize=11, fontweight="bold", pad=10)
axes[1].set_ylabel("Mean CTR (%)", color="#94a3b8", fontsize=9)
axes[1].set_ylim(0, max(means) * 1.28)
for bar, val in zip(b2, means):
    axes[1].text(bar.get_x() + bar.get_width()/2, val + 0.25, f"{val:.2f}%", ha="center", color="#f8fafc", fontsize=10, fontweight="bold")

plt.tight_layout(pad=2.0)
chart_path = os.path.join(OUT_DIR, "kpi_overview_chart.png")
plt.savefig(chart_path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()

print(json.dumps(summary["kpis"], indent=2))
print("AB TEST:", json.dumps(summary["ab_test_thumbnails"], indent=2))
print("FILES SAVED:", csv_path, xlsx_path, summary_path, chart_path)
