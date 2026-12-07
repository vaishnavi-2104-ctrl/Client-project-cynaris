"""
data_quality.py
ShopSmart Retail - Data quality analysis engine.
"""

import os
import sys
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logger = logging.getLogger(__name__)


def analyze_quality(df=None) -> dict:
    """
    Full data quality analysis.
    Returns a dict consumed DIRECTLY by routes_extended /quality/report.
    Keys returned:
      total_records, quality_score, quality_grade,
      issues:[str], warnings:[str],
      total_missing, duplicate_records,
      column_stats:{ col: {...} },
      category_stats:{ distribution:{cat:count}, ... }
    """
    try:
        import pandas as pd
        import numpy as np
    except ImportError:
        return _fallback_quality()

    if df is None:
        df = _load_from_db()

    if df is None or len(df) == 0:
        return {"error": "No data available", "quality_score": 0,
                "quality_grade": "D", "total_records": 0,
                "issues": ["No products in database"],
                "warnings": [], "total_missing": 0,
                "duplicate_records": 0, "column_stats": {},
                "category_stats": {}}

    total   = len(df)
    issues  = []
    warnings = []
    report  = {
        "generated_at":    datetime.now().isoformat(),
        "total_records":   total,
        "column_stats":    {},
        "category_stats":  {},
    }

    # ── Missing values ────────────────────────────────────────────────────────
    missing_total = 0
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        if null_count > 0:
            missing_total += null_count
            pct = null_count / total
            if pct > 0.10:
                issues.append(f"Column '{col}' has {pct:.1%} missing values ({null_count} rows)")
            else:
                warnings.append(f"Column '{col}' has {null_count} missing values ({pct:.1%})")
    report["total_missing"] = missing_total

    # ── Duplicates ────────────────────────────────────────────────────────────
    dup_cols = [c for c in ["product_title", "description"] if c in df.columns]
    dup_count = int(df.duplicated(subset=dup_cols).sum()) if dup_cols else 0
    report["duplicate_records"] = dup_count
    if dup_count > 0:
        severity = "issues" if dup_count / total > 0.05 else "warnings"
        (issues if severity == "issues" else warnings).append(
            f"{dup_count} duplicate records found ({dup_count/total:.1%})"
        )

    # ── Text column stats ─────────────────────────────────────────────────────
    for col in ["product_title", "description"]:
        if col not in df.columns:
            continue
        lengths = df[col].fillna("").str.len()
        empty   = int((lengths == 0).sum())
        short   = int((lengths < (5 if col == "product_title" else 10)).sum())
        report["column_stats"][col] = {
            "avg_length":    round(float(lengths.mean()), 1),
            "min_length":    int(lengths.min()),
            "max_length":    int(lengths.max()),
            "empty_count":   empty,
            "short_count":   short,
        }
        if empty > 0:
            issues.append(f"{empty} products have empty {col.replace('_', ' ')}")
        elif short > 0:
            warnings.append(f"{short} products have very short {col.replace('_', ' ')} (< min length)")

    # ── Numeric column stats (price, rating) ──────────────────────────────────
    for col in ["price", "rating"]:
        if col not in df.columns:
            continue
        try:
            vals = df[col].apply(pd.to_numeric, errors="coerce").dropna()
            if len(vals) < 5:
                continue
            q1, q3 = float(vals.quantile(0.25)), float(vals.quantile(0.75))
            iqr     = q3 - q1
            outliers = int(((vals < q1 - 1.5 * iqr) | (vals > q3 + 1.5 * iqr)).sum())
            report["column_stats"][col] = {
                "mean":          round(float(vals.mean()), 2),
                "median":        round(float(vals.median()), 2),
                "std":           round(float(vals.std()), 2),
                "min":           round(float(vals.min()), 2),
                "max":           round(float(vals.max()), 2),
                "outlier_count": outliers,
            }
            if outliers > 0:
                warnings.append(f"{outliers} outliers detected in '{col}'")
        except Exception:
            pass

    # ── Category distribution ─────────────────────────────────────────────────
    if "category" in df.columns:
        cat_counts   = df["category"].value_counts()
        total_cats   = len(cat_counts)
        small_cats   = cat_counts[cat_counts < 5].to_dict()
        imbalance    = float(cat_counts.max() / max(1, cat_counts.min()))
        report["category_stats"] = {
            "total_categories": total_cats,
            "distribution":     {str(k): int(v) for k, v in cat_counts.items()},
            "most_common":  {"name": str(cat_counts.index[0]), "count": int(cat_counts.iloc[0])},
            "least_common": {"name": str(cat_counts.index[-1]), "count": int(cat_counts.iloc[-1])},
            "imbalance_ratio":  round(imbalance, 2),
            "small_categories": {str(k): int(v) for k, v in small_cats.items()},
        }
        if small_cats:
            warnings.append(f"{len(small_cats)} categories have < 5 samples")
        if imbalance > 10:
            issues.append(f"Severe class imbalance (ratio {imbalance:.1f}×)")
        elif imbalance > 5:
            warnings.append(f"Moderate class imbalance (ratio {imbalance:.1f}×)")

    # ── Quality score ─────────────────────────────────────────────────────────
    score = 100
    score -= min(30, len(issues) * 10)
    score -= min(20, len(warnings) * 4)
    if total > 0:
        miss_pct = missing_total / max(1, total * max(1, len(df.columns)))
        score   -= int(miss_pct * 30)
    score -= min(10, (dup_count / max(1, total)) * 20)
    score  = max(0, min(100, score))

    report["issues"]         = issues
    report["warnings"]       = warnings
    report["quality_score"]  = score
    report["quality_grade"]  = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D"
    report["total_issues"]   = len(issues)
    report["total_warnings"] = len(warnings)

    return report


def _load_from_db():
    """Load all products from DB into a DataFrame."""
    try:
        import pandas as pd
        from database.db import get_db
        with get_db() as conn:
            rows = conn.execute("SELECT * FROM products").fetchall()
        if not rows:
            return None
        return pd.DataFrame([dict(r) for r in rows])
    except Exception as e:
        logger.error(f"Quality DB load failed: {e}")
        return None


def _fallback_quality() -> dict:
    """Minimal quality report when pandas is not available."""
    try:
        from database.db import get_db
        with get_db() as conn:
            total = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            dupes = conn.execute(
                "SELECT COUNT(*) FROM (SELECT product_title FROM products GROUP BY product_title HAVING COUNT(*)>1)"
            ).fetchone()[0]
            cat_rows = conn.execute(
                "SELECT category, COUNT(*) as cnt FROM products GROUP BY category"
            ).fetchall()
        dist = {r["category"]: r["cnt"] for r in cat_rows}
        score = 80 if total > 100 else 60
        return {
            "total_records":    total,
            "quality_score":    score,
            "quality_grade":    "B" if score >= 75 else "C",
            "issues":           [],
            "warnings":         [f"{dupes} duplicate titles found"] if dupes else [],
            "total_missing":    0,
            "duplicate_records": dupes,
            "column_stats":     {},
            "category_stats":   {"distribution": dist, "total_categories": len(dist)},
        }
    except Exception as e:
        return {
            "total_records": 0, "quality_score": 0, "quality_grade": "D",
            "issues": [str(e)], "warnings": [], "total_missing": 0,
            "duplicate_records": 0, "column_stats": {}, "category_stats": {},
        }


def get_quality_trends() -> list:
    """Return per-category quality metrics for the category table."""
    try:
        import pandas as pd
        df = _load_from_db()
        if df is None:
            return []

        results = []
        if "category" in df.columns:
            for cat, group in df.groupby("category"):
                miss_title = int(group["product_title"].isna().sum()) if "product_title" in group else 0
                miss_desc  = int(group["description"].isna().sum())   if "description"  in group else 0
                dups       = int(group.duplicated(subset=["product_title"]).sum())
                score      = max(0, 100 - min(50, (miss_title + miss_desc + dups) * 5))
                avg_name   = round(group["product_title"].fillna("").str.len().mean(), 1) if "product_title" in group else None
                avg_desc   = round(group["description"].fillna("").str.len().mean(), 1)   if "description"  in group else None
                results.append({
                    "category":      str(cat),
                    "count":         len(group),
                    "missing_title": miss_title,
                    "missing_desc":  miss_desc,
                    "duplicates":    dups,
                    "quality_score": score,
                    "avg_name_length": avg_name,
                    "avg_desc_length": avg_desc,
                })
        return sorted(results, key=lambda x: x["quality_score"])
    except Exception as e:
        logger.error(f"Quality trends failed: {e}")
        return []
