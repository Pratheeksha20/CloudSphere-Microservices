"""
CloudSphere - Report Service
Generates structured operational and business summary reports in memory.
"""

import os
import uuid
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "report-service"
ALLOWED_REPORT_TYPES = {"sales", "inventory", "user_activity"}

# Simple in-memory generated reports and template metrics
SAMPLE_REPORT_DATA = {
    "sales": {"total_orders": 2, "gross_revenue_usd": 127.99, "top_product_id": 101},
    "inventory": {"tracked_skus": 3, "total_available_units": 80, "low_stock_skus": 1},
    "user_activity": {"registered_users": 2, "active_sessions": 2, "events_logged": 3},
}

reports = [
    {
        "report_id": "rep_1001",
        "report_type": "sales",
        "period": "2026-02",
        "generated_at": "2026-02-05T12:00:00Z",
        "data": SAMPLE_REPORT_DATA["sales"],
    }
]


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/reports", methods=["GET"])
def list_reports():
    """List generated reports, optionally filtered by ?report_type=."""
    report_type = request.args.get("report_type")
    if report_type:
        filtered = [r for r in reports if r["report_type"].lower() == report_type.lower()]
        return jsonify({"reports": filtered, "count": len(filtered)}), 200

    return jsonify({"reports": reports, "count": len(reports)}), 200


@app.route("/reports/<report_id>", methods=["GET"])
def get_report(report_id):
    """Retrieve a generated report by its report_id."""
    report = next((r for r in reports if r["report_id"] == report_id), None)
    if not report:
        return error_response(f"Report '{report_id}' not found", 404)
    return jsonify(report), 200


@app.route("/reports/generate", methods=["POST"])
def generate_report():
    """Generate and store a new summary report in memory."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    report_type = str(data.get("report_type", "")).strip().lower()
    period = str(data.get("period", "2026-02")).strip() or "2026-02"

    if report_type not in ALLOWED_REPORT_TYPES:
        return error_response(
            f"Field 'report_type' must be one of: {', '.join(sorted(ALLOWED_REPORT_TYPES))}",
            400,
        )

    report = {
        "report_id": f"rep_{uuid.uuid4().hex[:8]}",
        "report_type": report_type,
        "period": period,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data": SAMPLE_REPORT_DATA[report_type],
    }
    reports.append(report)

    return jsonify({"message": "Report generated successfully", "report": report}), 201


@app.errorhandler(404)
def not_found(_error):
    return error_response("Endpoint not found", 404)


@app.errorhandler(405)
def method_not_allowed(_error):
    return error_response("HTTP method not allowed", 405)


@app.errorhandler(500)
def internal_error(_error):
    return error_response("Internal server error", 500)


if __name__ == "__main__":
    # Bind to 0.0.0.0 on port 5000 so the app is reachable inside containers
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
