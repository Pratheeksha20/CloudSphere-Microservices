"""
CloudSphere - Inventory Service
Tracks product stock quantities, reservations, and restocking in memory.
"""

import os
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "inventory-service"

# Simple in-memory inventory mapped by product_id
inventory = {
    101: {"product_id": 101, "sku": "CS-KEY-101", "available_qty": 25, "reserved_qty": 2},
    102: {"product_id": 102, "sku": "CS-MOU-102", "available_qty": 40, "reserved_qty": 0},
    103: {"product_id": 103, "sku": "CS-MAT-103", "available_qty": 15, "reserved_qty": 1},
}


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/inventory", methods=["GET"])
def list_inventory():
    """Return stock levels for all tracked products."""
    items = list(inventory.values())
    return jsonify({"inventory": items, "count": len(items)}), 200


@app.route("/inventory/<int:product_id>", methods=["GET"])
def get_inventory_item(product_id):
    """Return stock levels for a single product ID."""
    item = inventory.get(product_id)
    if not item:
        return error_response(f"Inventory record for product {product_id} not found", 404)
    return jsonify(item), 200


@app.route("/inventory/reserve", methods=["POST"])
def reserve_stock():
    """Reserve a requested quantity of a product if sufficient stock is available."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    product_id = data.get("product_id")
    quantity = data.get("quantity")

    if not isinstance(product_id, int) or isinstance(product_id, bool) or product_id <= 0:
        return error_response("Field 'product_id' must be a positive integer", 400)
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        return error_response("Field 'quantity' must be a positive integer", 400)

    item = inventory.get(product_id)
    if not item:
        return error_response(f"Inventory record for product {product_id} not found", 404)

    if item["available_qty"] < quantity:
        return error_response(
            f"Insufficient stock for product {product_id}. Available: {item['available_qty']}",
            409,
        )

    item["available_qty"] -= quantity
    item["reserved_qty"] += quantity

    return jsonify({"message": "Stock reserved successfully", "inventory": item}), 200


@app.route("/inventory/restock", methods=["POST"])
def restock_item():
    """Increase available stock for an existing or new product."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    product_id = data.get("product_id")
    quantity = data.get("quantity")
    sku = str(data.get("sku", "")).strip()

    if not isinstance(product_id, int) or isinstance(product_id, bool) or product_id <= 0:
        return error_response("Field 'product_id' must be a positive integer", 400)
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        return error_response("Field 'quantity' must be a positive integer", 400)

    if product_id in inventory:
        inventory[product_id]["available_qty"] += quantity
    else:
        inventory[product_id] = {
            "product_id": product_id,
            "sku": sku or f"CS-SKU-{product_id}",
            "available_qty": quantity,
            "reserved_qty": 0,
        }

    return jsonify({"message": "Inventory restocked successfully", "inventory": inventory[product_id]}), 200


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
