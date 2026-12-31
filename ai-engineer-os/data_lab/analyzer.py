"""Real Data Science & Analytics Engine powered by Pandas, DuckDB, and scikit-learn."""

from __future__ import annotations

import io
import re
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import accuracy_score, f1_score, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

_BLOCKED_SQL_RE = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|copy|export|import|install|load|pragma|call|read_csv|read_parquet|read_json)\b",
    re.IGNORECASE,
)

SAMPLE_CSV = """month,region,channel,ad_spend,leads,conversion_rate,revenue,churned
2026-01,North,YouTube,12000,320,0.14,148000,0
2026-01,South,Search,9000,210,0.11,105000,0
2026-02,North,YouTube,15000,410,0.15,198000,0
2026-02,West,Referral,4000,115,0.18,86000,0
2026-03,South,Search,11000,245,0.10,118000,1
2026-03,East,YouTube,18000,480,0.16,245000,0
2026-04,West,Search,8500,175,0.09,81000,1
2026-04,North,Referral,6000,190,0.19,142000,0
2026-05,East,YouTube,21000,560,0.17,295000,0
2026-05,South,Referral,5500,145,0.16,109000,0
2026-06,North,Search,14000,310,0.12,152000,1
2026-06,West,YouTube,24000,630,0.18,334000,0
2026-07,East,Search,13000,290,0.11,139000,1
2026-07,South,YouTube,19500,520,0.16,271000,0
2026-08,North,YouTube,26000,700,0.19,388000,0
2026-08,West,Search,10000,205,0.09,92000,1
2026-09,East,Referral,7200,220,0.20,168000,0
2026-09,South,Search,12500,260,0.10,121000,1
2026-10,North,YouTube,31000,820,0.20,462000,0
2026-10,West,Referral,6500,180,0.18,136000,0
"""


def _read_csv_df(csv_text: str) -> pd.DataFrame:
    if not csv_text.strip():
        raise ValueError("csv_text must not be empty")
    df = pd.read_csv(io.StringIO(csv_text))
    if df.empty or len(df.columns) == 0:
        raise ValueError("CSV contains no data rows or columns")
    if len(df) > 50_000:
        raise ValueError("CSV exceeds 50,000 row in-memory limit")
    return df


def profile_csv(csv_text: str) -> dict[str, Any]:
    """Audit schema, missing values, duplicates, numeric summaries, and IQR outliers."""
    df = _read_csv_df(csv_text)
    columns_info: list[dict[str, Any]] = []
    for col in df.columns:
        series = df[col]
        missing = int(series.isna().sum())
        info: dict[str, Any] = {
            "name": str(col),
            "dtype": str(series.dtype),
            "missing": missing,
            "missing_pct": round((missing / len(df)) * 100, 2),
            "unique": int(series.nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
            clean = series.dropna().astype(float)
            if not clean.empty:
                q1, q3 = float(np.percentile(clean, 25)), float(np.percentile(clean, 75))
                iqr = q3 - q1
                low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                outliers = int(((clean < low) | (clean > high)).sum())
                info.update(
                    {
                        "mean": round(float(clean.mean()), 4),
                        "median": round(float(clean.median()), 4),
                        "std": round(float(clean.std(ddof=1)), 4) if len(clean) > 1 else 0.0,
                        "min": round(float(clean.min()), 4),
                        "max": round(float(clean.max()), 4),
                        "iqr_outliers": outliers,
                    }
                )
        columns_info.append(info)

    return {
        "rows": len(df),
        "columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "column_profiles": columns_info,
        "preview": df.head(5).fillna("").to_dict(orient="records"),
    }


def query_csv_sql(csv_text: str, sql: str, max_rows: int = 200) -> dict[str, Any]:
    """Run a read-only DuckDB SQL query against the uploaded CSV registered as table `data`."""
    cleaned = sql.strip().rstrip(";")
    if not cleaned:
        raise ValueError("SQL query must not be empty")
    if ";" in cleaned:
        raise ValueError("Only a single SELECT/WITH query is allowed")
    if not re.match(r"^(select|with|describe|summarize)\b", cleaned, re.IGNORECASE):
        raise ValueError("Only read-only SELECT, WITH, DESCRIBE, or SUMMARIZE queries are allowed")
    if _BLOCKED_SQL_RE.search(cleaned):
        raise ValueError("Query contains a blocked keyword (write/file-access operations disabled)")

    df = _read_csv_df(csv_text)
    with duckdb.connect(":memory:") as con:
        con.register("data", df)
        rel = con.execute(cleaned)
        col_names = [desc[0] for desc in rel.description or []]
        rows = rel.fetchmany(max(1, min(max_rows, 500)))

    formatted = [
        {col: (val if isinstance(val, (int, float, bool, str)) or val is None else str(val)) for col, val in zip(col_names, row, strict=False)}
        for row in rows
    ]
    return {"columns": col_names, "row_count": len(formatted), "rows": formatted}


def train_baseline_model(csv_text: str, target_col: str) -> dict[str, Any]:
    """Train and evaluate a clean scikit-learn baseline model (regression or classification)."""
    df = _read_csv_df(csv_text)
    if target_col not in df.columns:
        raise ValueError(f"target_col '{target_col}' not found in columns: {list(df.columns)}")

    df = df.dropna(subset=[target_col])
    if len(df) < 8:
        raise ValueError("Need at least 8 non-null rows to train and evaluate a baseline model")

    y = df[target_col]
    x_df = df.drop(columns=[target_col])
    if x_df.empty:
        raise ValueError("Dataset must contain at least one feature column")

    num_cols = [c for c in x_df.columns if pd.api.types.is_numeric_dtype(x_df[c])]
    cat_cols = [c for c in x_df.columns if c not in num_cols]

    transformers = []
    if num_cols:
        transformers.append(
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols)
        )
    if cat_cols:
        transformers.append(
            (
                "cat",
                Pipeline(
                    [
                        ("imp", SimpleImputer(strategy="most_frequent")),
                        ("ohe", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                cat_cols,
            )
        )
    preprocessor = ColumnTransformer(transformers=transformers)

    is_classification = (not pd.api.types.is_numeric_dtype(y)) or (y.nunique() <= 5 and len(df) >= 12)
    task = "classification" if is_classification else "regression"

    x_train, x_test, y_train, y_test = train_test_split(
        x_df,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y if (is_classification and y.value_counts().min() >= 2) else None,
    )

    if is_classification:
        pipe = Pipeline([("prep", preprocessor), ("model", LogisticRegression(max_iter=500))])
        pipe.fit(x_train, y_train)
        preds = pipe.predict(x_test)
        metrics: dict[str, float] = {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "f1_weighted": round(float(f1_score(y_test, preds, average="weighted", zero_division=0)), 4),
        }
        model_name = "LogisticRegression"
    else:
        pipe = Pipeline([("prep", preprocessor), ("model", Ridge(alpha=1.0))])
        pipe.fit(x_train, y_train.astype(float))
        preds = pipe.predict(x_test)
        y_t = y_test.astype(float)
        metrics = {
            "rmse": round(float(np.sqrt(mean_squared_error(y_t, preds))), 4),
            "r2": round(float(r2_score(y_t, preds)), 4) if len(y_t) >= 2 else 0.0,
        }
        model_name = "Ridge"

    return {
        "task": task,
        "model": model_name,
        "target_col": target_col,
        "train_rows": len(x_train),
        "test_rows": len(x_test),
        "numeric_features": num_cols,
        "categorical_features": cat_cols,
        "metrics": metrics,
    }
