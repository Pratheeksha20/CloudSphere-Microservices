"""
CloudSphere - Payment Service (Simulation Only)
Simulates payment processing without integrating any real payment gateway.
"""

import os
import uuid
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "payment-service"
ALLOWED_METHODS = {"card", "upi", "wallet", "netbanking"}

# Simple in-memory simulated payment records
payments = [
    {
        "payment_id": "pay_sim_1001",
        "order_id": 5001,
        "amount": 79.99,
        "currency": "USD",
        "method": "card",
        "status": "simulated_completed",
        "created_at": "2026-02-01T14:21:00Z",
    }
]


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy", "mode": "simulation"}), 200


@app.route("/payments", methods=["GET"])
def list_payments():
    """List simulated payments, optionally filtered by ?order_id=."""
    order_id = request.args.get("order_id")
    if order_id is not None:
        try:
            oid = int(order_id)
        except ValueError:
            return error_response("Query parameter 'order_id' must be an integer", 400)
        filtered = [p for p in payments if p["order_id"] == oid]
        return jsonify({"payments": filtered, "count": len(filtered)}), 200

    return jsonify({"payments": payments, "count": len(payments)}), 200


@app.route("/payments/<payment_id>", methods=["GET"])
def get_payment(payment_id):
    """Retrieve a simulated payment record by its payment_id."""
    payment = next((p for p in payments if p["payment_id"] == payment_id), None)
    if not payment:
        return error_response(f"Payment '{payment_id}' not found", 404)
    return jsonify(payment), 200


@app.route("/payments", methods=["POST"])
def process_payment():
    """Simulate a payment transaction in memory (no real gateway calls)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    order_id = data.get("order_id")
    method = str(data.get("method", "card")).strip().lower()
    currency = str(data.get("currency", "USD")).strip().upper() or "USD"
    simulate_failure = bool(data.get("simulate_failure", False))

    if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
        return error_response("Field 'order_id' must be a positive integer", 400)
    if method not in ALLOWED_METHODS:
        return error_response(
            f"Field 'method' must be one of: {', '.join(sorted(ALLOWED_METHODS))}", 400
        )

    try:
        amount = float(data.get("amount"))
    except (TypeError, ValueError):
        return error_response("Field 'amount' must be a valid number", 400)

    if amount <= 0:
        return error_response("Field 'amount' must be greater than 0", 400)

    status = "simulated_failed" if simulate_failure else "simulated_completed"
    record = {
        "payment_id": f"pay_sim_{uuid.uuid4().hex[:8]}",
        "order_id": order_id,
        "amount": round(amount, 2),
        "currency": currency,
        "method": method,
        "status": status,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    payments.append(record)

    http_status = 402 if simulate_failure else 201
    return (
        jsonify(
            {
                "message": "Simulated payment processed",
                "simulation": True,
                "payment": record,
            }
        ),
        http_status,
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
