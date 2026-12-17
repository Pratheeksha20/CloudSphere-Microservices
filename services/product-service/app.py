"""
CloudSphere - Product Service
Manages the product catalog and pricing using in-memory sample data.
"""

import os
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "product-service"

# Simple in-memory product catalog
products = [
    {
        "id": 101,
        "name": "CloudSphere Wireless Keyboard",
        "category": "electronics",
        "price": 79.99,
        "currency": "USD",
        "description": "Compact mechanical wireless keyboard.",
    },
    {
        "id": 102,
        "name": "CloudSphere Ergonomic Mouse",
        "category": "electronics",
        "price": 49.50,
        "currency": "USD",
        "description": "Precision wireless mouse for all-day comfort.",
    },
    {
        "id": 103,
        "name": "DevOps Desk Mat",
        "category": "accessories",
        "price": 24.00,
        "currency": "USD",
        "description": "Large stitched desk pad with shortcut references.",
    },
]
next_product_id = 104


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/products", methods=["GET"])
def list_products():
    """List all products, optionally filtered by category (?category=electronics)."""
    category = request.args.get("category")
    if category:
        filtered = [p for p in products if p["category"].lower() == category.lower()]
        return jsonify({"products": filtered, "count": len(filtered)}), 200
    return jsonify({"products": products, "count": len(products)}), 200


@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    """Fetch a single product by its ID."""
    product = next((p for p in products if p["id"] == product_id), None)
    if not product:
        return error_response(f"Product with id {product_id} not found", 404)
    return jsonify(product), 200


@app.route("/products", methods=["POST"])
def create_product():
    """Add a new product to the in-memory catalog."""
    global next_product_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "")).strip().lower()
    description = str(data.get("description", "")).strip()
    currency = str(data.get("currency", "USD")).strip().upper() or "USD"

    if not name:
        return error_response("Field 'name' is required", 400)
    if not category:
        return error_response("Field 'category' is required", 400)

    try:
        price = float(data.get("price"))
    except (TypeError, ValueError):
        return error_response("Field 'price' must be a valid number", 400)

    if price <= 0:
        return error_response("Field 'price' must be greater than 0", 400)

    new_product = {
        "id": next_product_id,
        "name": name,
        "category": category,
        "price": round(price, 2),
        "currency": currency,
        "description": description,
    }
    products.append(new_product)
    next_product_id += 1

    return jsonify({"message": "Product created successfully", "product": new_product}), 201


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
