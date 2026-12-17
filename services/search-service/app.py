"""
CloudSphere - Search Service
Provides keyword and category search over an in-memory searchable catalog.
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "search-service"

# Simple in-memory search index and query history
search_index = [
    {
        "id": 101,
        "title": "CloudSphere Wireless Keyboard",
        "category": "electronics",
        "price": 79.99,
        "tags": ["keyboard", "wireless", "mechanical"],
    },
    {
        "id": 102,
        "title": "CloudSphere Ergonomic Mouse",
        "category": "electronics",
        "price": 49.50,
        "tags": ["mouse", "ergonomic", "wireless"],
    },
    {
        "id": 103,
        "title": "DevOps Desk Mat",
        "category": "accessories",
        "price": 24.00,
        "tags": ["desk", "mat", "devops"],
    },
]
search_history = []


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/search", methods=["GET"])
def search_items():
    """Search indexed items by keyword (?q=), ?category=, and ?max_price=."""
    query = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "").strip().lower()
    max_price_raw = request.args.get("max_price")

    max_price = None
    if max_price_raw is not None:
        try:
            max_price = float(max_price_raw)
        except ValueError:
            return error_response("Query parameter 'max_price' must be a valid number", 400)

    results = search_index
    if query:
        results = [
            item
            for item in results
            if query in item["title"].lower()
            or query in item["category"].lower()
            or any(query in tag.lower() for tag in item["tags"])
        ]
    if category:
        results = [item for item in results if item["category"].lower() == category]
    if max_price is not None:
        results = [item for item in results if item["price"] <= max_price]

    if query or category or max_price is not None:
        search_history.append(
            {
                "query": query,
                "category": category or None,
                "max_price": max_price,
                "result_count": len(results),
                "searched_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    return jsonify({"results": results, "count": len(results)}), 200


@app.route("/search/history", methods=["GET"])
def get_search_history():
    """Return recent search queries executed against this service."""
    return jsonify({"history": search_history, "count": len(search_history)}), 200


@app.route("/search/index", methods=["POST"])
def index_item():
    """Add or update a searchable item in the in-memory index."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    item_id = data.get("id")
    title = str(data.get("title", "")).strip()
    category = str(data.get("category", "")).strip().lower()
    tags = data.get("tags", [])

    if not isinstance(item_id, int) or isinstance(item_id, bool) or item_id <= 0:
        return error_response("Field 'id' must be a positive integer", 400)
    if not title:
        return error_response("Field 'title' is required", 400)
    if not category:
        return error_response("Field 'category' is required", 400)
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        return error_response("Field 'tags' must be a list of strings", 400)

    try:
        price = float(data.get("price"))
    except (TypeError, ValueError):
        return error_response("Field 'price' must be a valid number", 400)
    if price <= 0:
        return error_response("Field 'price' must be greater than 0", 400)

    new_item = {
        "id": item_id,
        "title": title,
        "category": category,
        "price": round(price, 2),
        "tags": [t.strip().lower() for t in tags if t.strip()],
    }

    existing_idx = next((i for i, x in enumerate(search_index) if x["id"] == item_id), None)
    if existing_idx is not None:
        search_index[existing_idx] = new_item
        message = "Item re-indexed successfully"
    else:
        search_index.append(new_item)
        message = "Item indexed successfully"

    return jsonify({"message": message, "item": new_item}), 201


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
