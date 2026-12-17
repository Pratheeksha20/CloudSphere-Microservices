"""
CloudSphere - Order Service
Manages customer orders and order statuses using in-memory sample data.
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "order-service"

# Simple in-memory sample orders
orders = [
    {
        "id": 5001,
        "user_id": 1,
        "items": [{"product_id": 101, "quantity": 1, "unit_price": 79.99}],
        "total_amount": 79.99,
        "status": "confirmed",
        "created_at": "2026-02-01T14:20:00Z",
    },
    {
        "id": 5002,
        "user_id": 2,
        "items": [{"product_id": 103, "quantity": 2, "unit_price": 24.00}],
        "total_amount": 48.00,
        "status": "pending",
        "created_at": "2026-02-02T10:05:00Z",
    },
]
next_order_id = 5003


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/orders", methods=["GET"])
def list_orders():
    """List orders, with optional ?user_id= or ?status= filters."""
    result = orders

    user_id = request.args.get("user_id")
    if user_id is not None:
        try:
            uid = int(user_id)
        except ValueError:
            return error_response("Query parameter 'user_id' must be an integer", 400)
        result = [o for o in result if o["user_id"] == uid]

    status = request.args.get("status")
    if status:
        result = [o for o in result if o["status"].lower() == status.lower()]

    return jsonify({"orders": result, "count": len(result)}), 200


@app.route("/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """Return a single order by order ID."""
    order = next((o for o in orders if o["id"] == order_id), None)
    if not order:
        return error_response(f"Order with id {order_id} not found", 404)
    return jsonify(order), 200


@app.route("/orders", methods=["POST"])
def create_order():
    """Create a new order from a JSON payload containing user_id and items."""
    global next_order_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    user_id = data.get("user_id")
    items = data.get("items")

    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        return error_response("Field 'user_id' must be a positive integer", 400)
    if not isinstance(items, list) or len(items) == 0:
        return error_response("Field 'items' must be a non-empty list", 400)

    validated_items = []
    calculated_total = 0.0

    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            return error_response(f"Item at index {idx} must be an object", 400)
        product_id = item.get("product_id")
        quantity = item.get("quantity")
        unit_price = item.get("unit_price")

        if not isinstance(product_id, int) or isinstance(product_id, bool) or product_id <= 0:
            return error_response(f"Item {idx}: 'product_id' must be a positive integer", 400)
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            return error_response(f"Item {idx}: 'quantity' must be a positive integer", 400)
        try:
            price = float(unit_price)
        except (TypeError, ValueError):
            return error_response(f"Item {idx}: 'unit_price' must be a valid number", 400)
        if price <= 0:
            return error_response(f"Item {idx}: 'unit_price' must be greater than 0", 400)

        validated_items.append(
            {
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": round(price, 2),
            }
        )
        calculated_total += price * quantity

    new_order = {
        "id": next_order_id,
        "user_id": user_id,
        "items": validated_items,
        "total_amount": round(calculated_total, 2),
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    orders.append(new_order)
    next_order_id += 1

    return jsonify({"message": "Order created successfully", "order": new_order}), 201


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
