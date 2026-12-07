"""
routes_extended.py
ShopSmart Retail - Extended API routes for Option A & D features.
Blueprint: api_ext  (prefix: /api)

RESPONSE CONTRACT (all endpoints):
  success:true  → { success:true, data:{...} }
  success:false → { success:false, message:"..." }

Frontend field mapping (what JS expects):
  /notifications          → { success, notifications:[...], total, unread_count }
  /notifications/unread-count → { success, count }
  /audit                  → { success, data:{ entries:[...], total } }
  /audit/summary          → { success, data:{ total, success_count, error_count, today_count } }
  /settings/all           → { success, settings:{...flat} }
  /reports/summary        → { success, data:{ overview:{...}, category_distribution, prediction_by_category } }
  /reports/export-history → { success, data:{ exports:[...] } }
  /quality/report         → { success, data:{ quality_score, quality_grade, total_products,
                                              completeness_score, duplicate_count, outlier_count,
                                              issues, warnings, column_stats, category_quality } }
  /compare/predict        → { success, data:{ product_a:{predicted_category, confidence, top_3},
                                              product_b:{...}, same_category } }
"""

import os
import sys
import json
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, Response

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logger = logging.getLogger(__name__)
api_ext = Blueprint("api_ext", __name__, url_prefix="/api")


# ── helpers ──────────────────────────────────────────────────────────────────

def _ok(payload=None, **extra):
    """Return JSON 200 with success:true."""
    body = {"success": True}
    if payload is not None:
        body.update(payload)
    body.update(extra)
    return jsonify(body), 200


def _err(msg, code=400):
    return jsonify({"success": False, "message": str(msg)}), code


# ═══════════════════════════════════════════════════════════════
# NOTIFICATIONS
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/notifications", methods=["GET"])
def get_notifications():
    try:
        from backend.notifications import get_notifications as _get
        limit       = int(request.args.get("limit", 100))
        page        = int(request.args.get("page", 1))
        unread_only = request.args.get("unread_only", "false").lower() == "true"
        category    = request.args.get("category", "").strip() or None
        result = _get(page=page, per_page=limit,
                      unread_only=unread_only, category=category)
        # Frontend expects: { success, notifications, total, unread_count }
        return _ok({
            "notifications": result["notifications"],
            "total":         result["total"],
            "unread_count":  result["unread_count"],
            "page":          result["page"],
            "total_pages":   result["total_pages"],
        })
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


@api_ext.route("/notifications/unread-count", methods=["GET"])
def notifications_unread_count():
    try:
        from backend.notifications import get_unread_count
        # Frontend expects: { success, count }
        return _ok({"count": get_unread_count()})
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


@api_ext.route("/notifications/<int:notif_id>/read", methods=["PUT"])
def mark_notification_read(notif_id):
    try:
        from backend.notifications import mark_read
        mark_read(notif_id)
        return _ok({"message": "Marked as read"})
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/notifications/read-all", methods=["PUT"])
def mark_all_read():
    try:
        from backend.notifications import mark_read
        mark_read()   # no arg = mark all
        return _ok({"message": "All notifications marked as read"})
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/notifications/<int:notif_id>", methods=["DELETE"])
def delete_notification(notif_id):
    try:
        from backend.notifications import delete_notification as _del
        _del(notif_id)
        return _ok({"message": "Deleted"})
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/notifications/clear", methods=["DELETE"])
def clear_notifications():
    try:
        from backend.notifications import clear_all_notifications
        count = clear_all_notifications()
        return _ok({"cleared": count})
    except Exception as e:
        return _err(str(e), 500)


# ═══════════════════════════════════════════════════════════════
# AUDIT LOG
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/audit", methods=["GET"])
def get_audit_logs():
    try:
        from backend.audit_log import get_audit_logs as _get
        page          = int(request.args.get("page", 1))
        limit         = int(request.args.get("limit", 25))
        action_filter = request.args.get("action", "").strip() or None
        search        = request.args.get("search", "").strip() or None
        date_from     = request.args.get("date_from", "").strip() or None
        date_to       = request.args.get("date_to", "").strip() or None
        status_filter = request.args.get("status", "").strip() or None

        result = _get(page, limit, action_filter, search,
                      date_from, date_to, status_filter)

        # Frontend expects: { success, data:{ entries:[...], total } }
        # audit_log.py returns key "logs" — rename to "entries"
        return _ok({"data": {
            "entries":     result["logs"],
            "total":       result["total"],
            "page":        result["page"],
            "per_page":    result["per_page"],
            "total_pages": result["total_pages"],
        }})
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


@api_ext.route("/audit/summary", methods=["GET"])
def audit_summary():
    try:
        from backend.audit_log import get_audit_summary
        raw = get_audit_summary()

        # Flatten for frontend: { total, success_count, error_count, today_count }
        total   = raw.get("total_actions", 0)
        today   = raw.get("today_actions", 0)
        # derive success / error from by_action dict
        success_count = sum(
            v.get("success", 0) for v in raw.get("by_action", {}).values()
        )
        error_count = total - success_count

        return _ok({"data": {
            "total":         total,
            "success_count": success_count,
            "error_count":   max(0, error_count),
            "today_count":   today,
            "by_action":     raw.get("by_action", {}),
            "recent":        raw.get("recent", []),
        }})
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


@api_ext.route("/audit/clear", methods=["DELETE"])
def clear_audit():
    try:
        from backend.audit_log import clear_audit_logs
        days  = request.args.get("days_older_than", type=int)
        count = clear_audit_logs(days)
        return _ok({"cleared": count})
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/audit/export", methods=["GET"])
def export_audit():
    try:
        from backend.export_manager import export_audit_csv
        from backend.audit_log import log_action, ACTION_EXPORT
        fname, csv_data = export_audit_csv()
        log_action(ACTION_EXPORT, f"Exported audit log: {fname}")
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'}
        )
    except Exception as e:
        return _err(str(e), 500)


# ═══════════════════════════════════════════════════════════════
# SETTINGS
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/settings", methods=["GET"])
def get_settings():
    try:
        from backend.settings_manager import get_settings_grouped
        return _ok({"data": get_settings_grouped()})
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/settings/all", methods=["GET"])
def get_all_settings():
    try:
        from backend.settings_manager import get_all_settings
        # Frontend expects: { success, settings:{...} }
        return _ok({"settings": get_all_settings()})
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/settings", methods=["POST"])
def save_settings():
    try:
        from backend.settings_manager import save_settings as _save
        from backend.audit_log import log_action, ACTION_SETTINGS
        data = request.get_json(silent=True) or {}
        if not data:
            return _err("No settings provided", 400)
        ok = _save(data)
        if ok:
            log_action(ACTION_SETTINGS, f"Settings updated: {list(data.keys())}", data)
            return _ok({"message": "Settings saved successfully"})
        return _err("Failed to save settings", 500)
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/settings/reset", methods=["POST"])
def reset_settings():
    try:
        from backend.settings_manager import reset_to_defaults
        from backend.audit_log import log_action, ACTION_SETTINGS
        reset_to_defaults()
        log_action(ACTION_SETTINGS, "Settings reset to factory defaults")
        return _ok({"message": "Settings reset to defaults"})
    except Exception as e:
        return _err(str(e), 500)


# ═══════════════════════════════════════════════════════════════
# REPORTS
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/reports/summary", methods=["GET"])
def reports_summary():
    try:
        from backend.export_manager import generate_summary_report
        from backend.audit_log import log_action, ACTION_EXPORT
        report = generate_summary_report()
        log_action(ACTION_EXPORT, "Summary report generated")
        # Frontend expects: { success, data:{ overview, category_distribution, prediction_by_category } }
        return _ok({"data": report})
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


@api_ext.route("/reports/export/<report_type>", methods=["GET"])
def export_report(report_type):
    try:
        from backend.export_manager import (
            export_products_csv, export_predictions_csv,
            export_products_json, export_predictions_json,
            export_model_report_json, export_full_excel,
        )
        from backend.audit_log import log_action, ACTION_EXPORT
        from backend.notifications import notify_export_ready

        if report_type == "products_csv":
            fname, data = export_products_csv()
            mime = "text/csv"
        elif report_type == "predictions_csv":
            fname, data = export_predictions_csv()
            mime = "text/csv"
        elif report_type == "products_json":
            fname, data = export_products_json()
            mime = "application/json"
            data = data.encode("utf-8")
        elif report_type == "predictions_json":
            fname, data = export_predictions_json()
            mime = "application/json"
            data = data.encode("utf-8")
        elif report_type == "model_report":
            fname, data = export_model_report_json()
            mime = "application/json"
            data = data.encode("utf-8")
        elif report_type == "full_excel":
            fname, data, fmt = export_full_excel()
            mime = (
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                if fmt == "excel" else "text/csv"
            )
        else:
            return _err(f"Unknown report type: {report_type}", 400)

        log_action(ACTION_EXPORT, f"Downloaded {report_type}: {fname}")
        notify_export_ready(report_type.replace("_", " ").title(), fname)

        return Response(
            data,
            mimetype=mime,
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


@api_ext.route("/reports/export-history", methods=["GET"])
def export_history_list():
    try:
        from backend.export_manager import get_export_history
        # Frontend expects: { success, data:{ exports:[...] } }
        return _ok({"data": {"exports": get_export_history()}})
    except Exception as e:
        return _err(str(e), 500)


# ═══════════════════════════════════════════════════════════════
# DATA QUALITY
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/quality/report", methods=["GET"])
def quality_report():
    """
    Returns quality report shaped exactly as the frontend expects:
    {
      success, data: {
        quality_score, quality_grade,
        total_products, completeness_score,
        duplicate_count, outlier_count,
        issues:[str], warnings:[str],
        column_stats:{ col: { dtype, non_null, null_pct, completeness, unique_count } },
        category_quality:{ cat: { count, avg_name_length, avg_desc_length, completeness } }
      }
    }
    """
    try:
        from backend.data_quality import analyze_quality
        raw = analyze_quality()

        total = raw.get("total_records", 0)

        # ── completeness_score ───────────────────────────────────────────────
        missing_total = raw.get("total_missing", 0)
        # number of cells = rows × columns (estimate from column_stats keys)
        col_count = max(1, len(raw.get("column_stats", {})) or 6)
        total_cells = max(1, total * col_count)
        completeness = max(0.0, 1.0 - missing_total / total_cells)

        # ── duplicate & outlier count ────────────────────────────────────────
        dup_count = raw.get("duplicate_records", 0)
        outlier_count = sum(
            s.get("outlier_count", 0)
            for s in raw.get("column_stats", {}).values()
            if isinstance(s, dict)
        )

        # ── normalise column_stats for frontend ──────────────────────────────
        col_stats_raw = raw.get("column_stats", {})
        col_stats = {}
        for col, s in col_stats_raw.items():
            if not isinstance(s, dict):
                continue
            if "mean" in s:          # numeric column (price / rating)
                null_count  = 0
                completeness_col = 1.0
                col_stats[col] = {
                    "dtype":        "numeric",
                    "non_null":     total,
                    "null_pct":     0.0,
                    "completeness": completeness_col,
                    "unique_count": "—",
                    "mean":  s.get("mean"),
                    "median": s.get("median"),
                    "outlier_count": s.get("outlier_count", 0),
                }
            else:                    # text column (title / description)
                empty  = s.get("empty_count", 0)
                null_p = round(empty / max(1, total), 4)
                col_stats[col] = {
                    "dtype":        "text",
                    "non_null":     total - empty,
                    "null_pct":     null_p,
                    "completeness": round(1.0 - null_p, 4),
                    "unique_count": "—",
                    "avg_length":   s.get("avg_length"),
                }

        # ── category_quality for frontend ────────────────────────────────────
        cat_quality = {}
        cat_stats_raw = raw.get("category_stats", {})
        dist = cat_stats_raw.get("distribution", {}) if isinstance(cat_stats_raw, dict) else {}

        # Try to get per-category detail from quality_trends too
        from backend.data_quality import get_quality_trends
        trends = get_quality_trends()
        trends_map = {t["category"]: t for t in trends}

        for cat, count in dist.items():
            t = trends_map.get(cat, {})
            cat_quality[cat] = {
                "count":           count,
                "avg_name_length": None,
                "avg_desc_length": None,
                "completeness":    round(
                    1.0 - (t.get("missing_title", 0) + t.get("missing_desc", 0)) / max(1, count * 2),
                    4
                ),
            }

        data = {
            "quality_score":     raw.get("quality_score", 0),
            "quality_grade":     raw.get("quality_grade", "D"),
            "total_products":    total,
            "completeness_score": round(completeness, 4),
            "duplicate_count":   dup_count,
            "outlier_count":     outlier_count,
            "issues":            raw.get("issues", []),
            "warnings":          raw.get("warnings", []),
            "column_stats":      col_stats,
            "category_quality":  cat_quality,
        }

        return _ok({"data": data})
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


@api_ext.route("/quality/trends", methods=["GET"])
def quality_trends():
    try:
        from backend.data_quality import get_quality_trends
        return _ok({"data": {"trends": get_quality_trends()}})
    except Exception as e:
        return _err(str(e), 500)


# ═══════════════════════════════════════════════════════════════
# COMPARISON — Side-by-side product prediction
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/compare/predict", methods=["POST"])
def compare_predict():
    """
    Expects:
      { product_a: { name, description, price, brand },
        product_b: { name, description, price, brand } }

    Returns:
      { success, data: { product_a: { predicted_category, confidence, top_3:[...] },
                         product_b: { ... }, same_category } }
    """
    try:
        from backend.prediction import make_prediction
        from backend.audit_log import log_action, ACTION_PREDICT

        data = request.get_json(silent=True) or {}
        pa   = data.get("product_a", {})
        pb   = data.get("product_b", {})

        # Accept "name" (frontend) or "product_title" (legacy)
        name_a = pa.get("name") or pa.get("product_title", "")
        name_b = pb.get("name") or pb.get("product_title", "")

        if not name_a or not name_b:
            return _err("Both product_a.name and product_b.name are required", 400)

        desc_a = pa.get("description", "")
        desc_b = pb.get("description", "")

        raw_a = make_prediction(name_a, desc_a, save=False)
        raw_b = make_prediction(name_b, desc_b, save=False)

        def _shape(raw):
            top_3 = raw.get("top_predictions", raw.get("top_3", []))
            # normalise to [{category, confidence}]
            shaped = []
            for item in top_3[:3]:
                if isinstance(item, dict):
                    shaped.append({
                        "category":   item.get("category", item.get("predicted_category", "")),
                        "confidence": item.get("confidence", 0.0),
                    })
            return {
                "predicted_category": raw.get("predicted_category", ""),
                "confidence":         raw.get("confidence", 0.0),
                "top_3":              shaped,
            }

        result_a = _shape(raw_a)
        result_b = _shape(raw_b)

        log_action(ACTION_PREDICT, "Comparison prediction", {
            "name_a": name_a, "name_b": name_b
        })

        return _ok({"data": {
            "product_a":     result_a,
            "product_b":     result_b,
            "same_category": result_a["predicted_category"] == result_b["predicted_category"],
        }})
    except Exception as e:
        logger.exception(e)
        return _err(str(e), 500)


# ═══════════════════════════════════════════════════════════════
# REAL-TIME — Server-Sent Events
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/realtime/stats", methods=["GET"])
def realtime_stats_sse():
    """SSE endpoint — pushes live dashboard stats every 10 s."""
    import time
    from flask import stream_with_context

    def generate():
        while True:
            try:
                from database.db import get_dashboard_stats
                from backend.notifications import get_unread_count
                stats = get_dashboard_stats()
                stats["unread_notifications"] = get_unread_count()
                yield f"data: {json.dumps(stats, default=str)}\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
            time.sleep(10)

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        },
    )


@api_ext.route("/realtime/predictions/latest", methods=["GET"])
def realtime_latest_predictions():
    try:
        from database.db import get_predictions
        result = get_predictions(page=1, per_page=5,
                                 sort_by="created_at", sort_order="desc")
        return _ok({"data": result})
    except Exception as e:
        return _err(str(e), 500)


# ═══════════════════════════════════════════════════════════════
# ADVANCED FILTERS
# ═══════════════════════════════════════════════════════════════

@api_ext.route("/products/advanced-filter", methods=["POST"])
def advanced_filter_products():
    try:
        from database.db import get_db
        d          = request.get_json(silent=True) or {}
        search     = d.get("search", "").strip()
        categories = d.get("categories", [])
        price_min  = d.get("price_min")
        price_max  = d.get("price_max")
        date_from  = d.get("date_from", "")
        date_to    = d.get("date_to", "")
        page       = int(d.get("page", 1))
        per_page   = int(d.get("per_page", 50))
        offset     = (page - 1) * per_page

        where, params = [], []
        if search:
            where.append("(product_title LIKE ? OR description LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        if categories:
            where.append(f"category IN ({','.join('?'*len(categories))})")
            params.extend(categories)
        if price_min is not None:
            where.append("price >= ?"); params.append(float(price_min))
        if price_max is not None:
            where.append("price <= ?"); params.append(float(price_max))
        if date_from:
            where.append("created_at >= ?"); params.append(date_from)
        if date_to:
            where.append("created_at <= ?"); params.append(date_to + " 23:59:59")

        wsql = ("WHERE " + " AND ".join(where)) if where else ""
        with get_db() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM products {wsql}", params).fetchone()[0]
            rows  = conn.execute(
                f"SELECT * FROM products {wsql} ORDER BY id DESC LIMIT ? OFFSET ?",
                params + [per_page, offset]
            ).fetchall()

        return _ok({"data": {
            "products":    [dict(r) for r in rows],
            "total":       total,
            "page":        page,
            "per_page":    per_page,
            "total_pages": max(1, (total + per_page - 1) // per_page),
        }})
    except Exception as e:
        return _err(str(e), 500)


@api_ext.route("/history/advanced-filter", methods=["POST"])
def advanced_filter_history():
    try:
        from database.db import get_db
        d          = request.get_json(silent=True) or {}
        search     = d.get("search", "").strip()
        categories = d.get("categories", [])
        conf_min   = d.get("confidence_min")
        conf_max   = d.get("confidence_max")
        date_from  = d.get("date_from", "")
        date_to    = d.get("date_to", "")
        page       = int(d.get("page", 1))
        per_page   = int(d.get("per_page", 50))
        offset     = (page - 1) * per_page

        where, params = [], []
        if search:
            where.append("(product_title LIKE ? OR description LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        if categories:
            where.append(f"predicted_category IN ({','.join('?'*len(categories))})")
            params.extend(categories)
        if conf_min is not None:
            where.append("confidence >= ?"); params.append(float(conf_min))
        if conf_max is not None:
            where.append("confidence <= ?"); params.append(float(conf_max))
        if date_from:
            where.append("created_at >= ?"); params.append(date_from)
        if date_to:
            where.append("created_at <= ?"); params.append(date_to + " 23:59:59")

        wsql = ("WHERE " + " AND ".join(where)) if where else ""
        with get_db() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM prediction_history {wsql}", params
            ).fetchone()[0]
            rows  = conn.execute(
                f"SELECT * FROM prediction_history {wsql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params + [per_page, offset]
            ).fetchall()

        import json as _j
        results = []
        for r in rows:
            rec = dict(r)
            try:
                rec["top_predictions"] = _j.loads(rec.get("top_predictions", "[]"))
            except Exception:
                rec["top_predictions"] = []
            results.append(rec)

        return _ok({"data": {
            "predictions": results,
            "total":       total,
            "page":        page,
            "per_page":    per_page,
            "total_pages": max(1, (total + per_page - 1) // per_page),
        }})
    except Exception as e:
        return _err(str(e), 500)
