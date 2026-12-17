"""
CloudSphere - Authentication Service
Handles simulated user registration, login, and token verification in memory.
"""

import os
import secrets
from datetime import datetime, timezone
from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

SERVICE_NAME = "authentication-service"

# Simple in-memory credential store and active token map
accounts = {
    "alice@cloudsphere.local": {
        "user_id": 1,
        "email": "alice@cloudsphere.local",
        "password_hash": generate_password_hash("password123"),
        "role": "customer",
    },
    "bob@cloudsphere.local": {
        "user_id": 2,
        "email": "bob@cloudsphere.local",
        "password_hash": generate_password_hash("admin123"),
        "role": "admin",
    },
}
active_tokens = {}
next_user_id = 3


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/auth/sessions", methods=["GET"])
def list_sessions():
    """Return active simulated login sessions (without exposing raw tokens)."""
    sessions = [
        {
            "token_preview": f"{token[:8]}...",
            "email": info["email"],
            "role": info["role"],
            "issued_at": info["issued_at"],
        }
        for token, info in active_tokens.items()
    ]
    return jsonify({"active_sessions": sessions, "count": len(sessions)}), 200


@app.route("/auth/register", methods=["POST"])
def register():
    """Register a new account with hashed password in memory."""
    global next_user_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "customer")).strip().lower() or "customer"

    if not email or "@" not in email:
        return error_response("A valid 'email' is required", 400)
    if len(password) < 6:
        return error_response("Password must be at least 6 characters", 400)
    if email in accounts:
        return error_response("Account with this email already exists", 409)

    account = {
        "user_id": next_user_id,
        "email": email,
        "password_hash": generate_password_hash(password),
        "role": role,
    }
    accounts[email] = account
    next_user_id += 1

    return (
        jsonify(
            {
                "message": "Account registered successfully",
                "account": {"user_id": account["user_id"], "email": email, "role": role},
            }
        ),
        201,
    )


@app.route("/auth/login", methods=["POST"])
def login():
    """Authenticate user credentials and issue a simulated bearer token."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return error_response("Both 'email' and 'password' are required", 400)

    account = accounts.get(email)
    if not account or not check_password_hash(account["password_hash"], password):
        return error_response("Invalid email or password", 401)

    token = secrets.token_hex(24)
    active_tokens[token] = {
        "user_id": account["user_id"],
        "email": account["email"],
        "role": account["role"],
        "issued_at": datetime.now(timezone.utc).isoformat(),
    }

    return (
        jsonify(
            {
                "message": "Login successful",
                "token": token,
                "user": {
                    "user_id": account["user_id"],
                    "email": account["email"],
                    "role": account["role"],
                },
            }
        ),
        200,
    )


@app.route("/auth/verify", methods=["POST"])
def verify_token():
    """Verify whether a simulated token is currently active."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    token = str(data.get("token", "")).strip()
    if not token:
        return error_response("Field 'token' is required", 400)

    session = active_tokens.get(token)
    if not session:
        return error_response("Token is invalid or expired", 401)

    return jsonify({"valid": True, "session": session}), 200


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
