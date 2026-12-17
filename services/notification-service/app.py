"""
CloudSphere - Notification Service
Manages in-app and push notification records using in-memory sample data.
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "notification-service"
ALLOWED_CHANNELS = {"in_app", "push", "sms"}

# Simple in-memory notification list
notifications = [
    {
        "id": 1,
        "user_id": 1,
        "channel": "in_app",
        "title": "Order Confirmed",
        "message": "Your order #5001 has been confirmed.",
        "read": False,
        "created_at": "2026-02-01T14:22:00Z",
    },
    {
        "id": 2,
        "user_id": 2,
        "channel": "push",
        "title": "Low Inventory Alert",
        "message": "Product #103 stock is running low.",
        "read": True,
        "created_at": "2026-02-02T08:45:00Z",
    },
]
next_notification_id = 3


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/notifications", methods=["GET"])
def list_notifications():
    """List notifications, optionally filtered by ?user_id=."""
    user_id = request.args.get("user_id")
    if user_id is not None:
        try:
            uid = int(user_id)
        except ValueError:
            return error_response("Query parameter 'user_id' must be an integer", 400)
        filtered = [n for n in notifications if n["user_id"] == uid]
        return jsonify({"notifications": filtered, "count": len(filtered)}), 200

    return jsonify({"notifications": notifications, "count": len(notifications)}), 200


@app.route("/notifications/<int:notification_id>", methods=["GET"])
def get_notification(notification_id):
    """Retrieve a single notification by ID."""
    item = next((n for n in notifications if n["id"] == notification_id), None)
    if not item:
        return error_response(f"Notification with id {notification_id} not found", 404)
    return jsonify(item), 200


@app.route("/notifications", methods=["POST"])
def create_notification():
    """Create and dispatch a simulated notification to a user."""
    global next_notification_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    user_id = data.get("user_id")
    title = str(data.get("title", "")).strip()
    message = str(data.get("message", "")).strip()
    channel = str(data.get("channel", "in_app")).strip().lower()

    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        return error_response("Field 'user_id' must be a positive integer", 400)
    if not title:
        return error_response("Field 'title' is required", 400)
    if not message:
        return error_response("Field 'message' is required", 400)
    if channel not in ALLOWED_CHANNELS:
        return error_response(
            f"Field 'channel' must be one of: {', '.join(sorted(ALLOWED_CHANNELS))}", 400
        )

    new_notification = {
        "id": next_notification_id,
        "user_id": user_id,
        "channel": channel,
        "title": title,
        "message": message,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    notifications.append(new_notification)
    next_notification_id += 1

    return (
        jsonify({"message": "Notification created successfully", "notification": new_notification}),
        201,
    )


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
