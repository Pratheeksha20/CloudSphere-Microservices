"""
CloudSphere - Analytics Service
Tracks platform user/service events and provides aggregated summaries in memory.
"""

import os
from collections import Counter
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "analytics-service"

# Simple in-memory event log
events = [
    {
        "id": 1,
        "event_type": "page_view",
        "user_id": 1,
        "metadata": {"page": "/products"},
        "timestamp": "2026-02-01T14:10:00Z",
    },
    {
        "id": 2,
        "event_type": "order_placed",
        "user_id": 1,
        "metadata": {"order_id": 5001, "amount": 79.99},
        "timestamp": "2026-02-01T14:20:00Z",
    },
    {
        "id": 3,
        "event_type": "page_view",
        "user_id": 2,
        "metadata": {"page": "/search"},
        "timestamp": "2026-02-02T09:50:00Z",
    },
]
next_event_id = 4


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/analytics/events", methods=["GET"])
def list_events():
    """List recorded analytics events, optionally filtered by ?event_type=."""
    event_type = request.args.get("event_type")
    if event_type:
        filtered = [e for e in events if e["event_type"].lower() == event_type.lower()]
        return jsonify({"events": filtered, "count": len(filtered)}), 200

    return jsonify({"events": events, "count": len(events)}), 200


@app.route("/analytics/summary", methods=["GET"])
def get_summary():
    """Return aggregated counts of recorded events and unique active users."""
    counts_by_type = dict(Counter(e["event_type"] for e in events))
    unique_users = len({e["user_id"] for e in events})

    return (
        jsonify(
            {
                "total_events": len(events),
                "unique_users": unique_users,
                "events_by_type": counts_by_type,
            }
        ),
        200,
    )


@app.route("/analytics/events", methods=["POST"])
def track_event():
    """Record a new analytics event from JSON payload."""
    global next_event_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    event_type = str(data.get("event_type", "")).strip().lower()
    user_id = data.get("user_id")
    metadata = data.get("metadata", {})

    if not event_type:
        return error_response("Field 'event_type' is required", 400)
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        return error_response("Field 'user_id' must be a positive integer", 400)
    if not isinstance(metadata, dict):
        return error_response("Field 'metadata' must be a JSON object", 400)

    new_event = {
        "id": next_event_id,
        "event_type": event_type,
        "user_id": user_id,
        "metadata": metadata,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    events.append(new_event)
    next_event_id += 1

    return jsonify({"message": "Event recorded successfully", "event": new_event}), 201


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
