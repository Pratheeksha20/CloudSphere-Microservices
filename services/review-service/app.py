"""
CloudSphere - Review Service
Manages customer product ratings and text reviews in memory.
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "review-service"

# Simple in-memory product reviews
reviews = [
    {
        "id": 1,
        "product_id": 101,
        "user_id": 1,
        "rating": 5,
        "comment": "Great tactile switches and reliable wireless connection.",
        "created_at": "2026-02-03T16:10:00Z",
    },
    {
        "id": 2,
        "product_id": 102,
        "user_id": 2,
        "rating": 4,
        "comment": "Comfortable grip for long coding sessions.",
        "created_at": "2026-02-04T12:00:00Z",
    },
]
next_review_id = 3


def error_response(message, status_code):
    """Return a consistent JSON error payload."""
    return jsonify({"error": message, "service": SERVICE_NAME}), status_code


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker/Kubernetes probes."""
    return jsonify({"service": SERVICE_NAME, "status": "healthy"}), 200


@app.route("/reviews", methods=["GET"])
def list_reviews():
    """List reviews, optionally filtered by ?product_id=."""
    product_id = request.args.get("product_id")
    if product_id is not None:
        try:
            pid = int(product_id)
        except ValueError:
            return error_response("Query parameter 'product_id' must be an integer", 400)
        filtered = [r for r in reviews if r["product_id"] == pid]
        avg_rating = (
            round(sum(r["rating"] for r in filtered) / len(filtered), 2) if filtered else 0
        )
        return (
            jsonify(
                {
                    "reviews": filtered,
                    "count": len(filtered),
                    "average_rating": avg_rating,
                }
            ),
            200,
        )

    return jsonify({"reviews": reviews, "count": len(reviews)}), 200


@app.route("/reviews/<int:review_id>", methods=["GET"])
def get_review(review_id):
    """Retrieve a single review by ID."""
    review = next((r for r in reviews if r["id"] == review_id), None)
    if not review:
        return error_response(f"Review with id {review_id} not found", 404)
    return jsonify(review), 200


@app.route("/reviews", methods=["POST"])
def create_review():
    """Submit a new product review (rating 1-5)."""
    global next_review_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Request body must be valid JSON", 400)

    product_id = data.get("product_id")
    user_id = data.get("user_id")
    rating = data.get("rating")
    comment = str(data.get("comment", "")).strip()

    if not isinstance(product_id, int) or isinstance(product_id, bool) or product_id <= 0:
        return error_response("Field 'product_id' must be a positive integer", 400)
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        return error_response("Field 'user_id' must be a positive integer", 400)
    if not isinstance(rating, int) or isinstance(rating, bool) or not (1 <= rating <= 5):
        return error_response("Field 'rating' must be an integer between 1 and 5", 400)
    if not comment:
        return error_response("Field 'comment' is required", 400)

    new_review = {
        "id": next_review_id,
        "product_id": product_id,
        "user_id": user_id,
        "rating": rating,
        "comment": comment,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    reviews.append(new_review)
    next_review_id += 1

    return jsonify({"message": "Review submitted successfully", "review": new_review}), 201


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
