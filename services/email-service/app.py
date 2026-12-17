"""
CloudSphere - Email Service (Simulation Only)
Simulates transactional email delivery without sending real emails or connecting to SMTP.
"""

import os
import uuid
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "email-service"

# Simple in-memory log of simulated emails
sent_emails = [
    {
        "email_id": "mail_sim_1001",
        "to": "alice@cloudsphere.local",
        "subject": "Welcome to CloudSphere",
        "body": "Your CloudSphere account is ready.",
        "status": "simulated_sent",
        "sent_at": "2026-01-10T09:05:00Z",
    }
]


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy", "mode": "simulation"}), 200


@app.route("/emails", methods=["GET"])
def list_emails():
    """List simulated sent emails, optionally filtered by recipient (?to=)."""
    recipient = request.args.get("to")
    if recipient:
        filtered = [e for e in sent_emails if e["to"].lower() == recipient.lower()]
        return jsonify({"emails": filtered, "count": len(filtered)}), 200

    return jsonify({"emails": sent_emails, "count": len(sent_emails)}), 200


@app.route("/emails/<email_id>", methods=["GET"])
def get_email(email_id):
    """Retrieve a simulated email record by email_id."""
    record = next((e for e in sent_emails if e["email_id"] == email_id), None)
    if not record:
        return error_response(f"Email '{email_id}' not found", 404)
    return jsonify(record), 200


@app.route("/emails/send", methods=["POST"])
def send_email():
    """Simulate sending an email and store the record in memory (no real SMTP)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    to_address = str(data.get("to", "")).strip().lower()
    subject = str(data.get("subject", "")).strip()
    body = str(data.get("body", "")).strip()

    if not to_address or "@" not in to_address:
        return error_response("A valid recipient 'to' email address is required", 400)
    if not subject:
        return error_response("Field 'subject' is required", 400)
    if not body:
        return error_response("Field 'body' is required", 400)

    record = {
        "email_id": f"mail_sim_{uuid.uuid4().hex[:8]}",
        "to": to_address,
        "subject": subject,
        "body": body,
        "status": "simulated_sent",
        "sent_at": datetime.now(timezone.utc).isoformat(),
    }
    sent_emails.append(record)

    return (
        jsonify(
            {
                "message": "Simulated email queued and logged successfully",
                "simulation": True,
                "email": record,
            }
        ),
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
