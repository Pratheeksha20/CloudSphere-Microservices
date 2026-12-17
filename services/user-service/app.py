"""
CloudSphere - User Service
Manages user profiles and basic account information using in-memory storage.
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "user-service"

# Simple in-memory sample data (no database yet)
users = [
    {
        "id": 1,
        "name": "Alice Johnson",
        "email": "alice@cloudsphere.local",
        "role": "customer",
        "created_at": "2026-01-10T09:00:00Z",
    },
    {
        "id": 2,
        "name": "Bob Smith",
        "email": "bob@cloudsphere.local",
        "role": "admin",
        "created_at": "2026-01-12T11:30:00Z",
    },
]
next_user_id = 3


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/users", methods=["GET"])
def list_users():
    """Return all users, with optional filtering by role (?role=customer)."""
    role_filter = request.args.get("role")
    if role_filter:
        filtered = [u for u in users if u["role"].lower() == role_filter.lower()]
        return jsonify({"users": filtered, "count": len(filtered)}), 200
    return jsonify({"users": users, "count": len(users)}), 200


@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """Return a single user by numeric ID."""
    user = next((u for u in users if u["id"] == user_id), None)
    if not user:
        return error_response(f"User with id {user_id} not found", 404)
    return jsonify(user), 200


@app.route("/users", methods=["POST"])
def create_user():
    """Create a new user from JSON payload."""
    global next_user_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    role = str(data.get("role", "customer")).strip().lower() or "customer"

    if not name:
        return error_response("Field 'name' is required", 400)
    if not email or "@" not in email:
        return error_response("A valid 'email' is required", 400)
    if any(u["email"] == email for u in users):
        return error_response("A user with this email already exists", 409)

    new_user = {
        "id": next_user_id,
        "name": name,
        "email": email,
        "role": role,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    users.append(new_user)
    next_user_id += 1

    return jsonify({"message": "User created successfully", "user": new_user}), 201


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
