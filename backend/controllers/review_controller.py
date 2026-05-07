"""
review_controller.py — Post-completion review and rating system.
Routes: POST /api/reviews, GET /api/reviews/<user_id>
"""

import uuid
from datetime import datetime, timezone
from flask import request, jsonify, g
from config.db import reviews_col, contracts_col, projects_col, users_col
from models.schemas import validate_review


def post_review():
    """
    POST /api/reviews  [Protected]
    Body: { reviewee_id, rating, review_text, contract_id }
    
    After project completion:
    - Client can rate the freelancer
    - Freelancer can rate the client
    
    Rules:
    - Project must be 'completed'
    - Both parties must be involved in the contract
    - Cannot review the same person twice for the same contract
    """
    data = request.get_json()

    # Validate input
    is_valid, error = validate_review(data)
    if not is_valid:
        return jsonify({"error": error}), 400

    contract_id = data.get("contract_id")
    if not contract_id:
        return jsonify({"error": "contract_id is required."}), 400

    # Find the contract
    contract = contracts_col.find_one({"contract_id": contract_id})
    if not contract:
        return jsonify({"error": "Contract not found."}), 404

    # Both reviewer and reviewee must be involved in this contract
    involved_users = [contract["client_id"], contract["freelancer_id"]]
    if g.user_id not in involved_users:
        return jsonify({"error": "Unauthorized. You are not part of this contract."}), 403
    if data["reviewee_id"] not in involved_users:
        return jsonify({"error": "Reviewee must be part of this contract."}), 400

    # Cannot review yourself
    if data["reviewee_id"] == g.user_id:
        return jsonify({"error": "You cannot review yourself."}), 400

    # Contract must be completed before reviewing
    if contract["status"] != "completed":
        return jsonify({"error": "You can only review after the project is completed."}), 400

    # Prevent duplicate reviews for the same contract
    existing = reviews_col.find_one({
        "contract_id": contract_id,
        "reviewer_id": g.user_id
    })
    if existing:
        return jsonify({"error": "You have already submitted a review for this contract."}), 409

    # Create the review
    review = {
        "review_id":   str(uuid.uuid4()),
        "contract_id": contract_id,
        "reviewer_id": g.user_id,
        "reviewee_id": data["reviewee_id"],
        "rating":      float(data["rating"]),
        "review_text": data["review_text"],
        "created_at":  datetime.now(timezone.utc).isoformat()
    }

    reviews_col.insert_one(review)

    # Update the reviewee's average rating in the users collection
    _update_user_rating(data["reviewee_id"])

    return jsonify({
        "message": "Review submitted successfully!",
        "review_id": review["review_id"]
    }), 201


def get_reviews(user_id):
    """
    GET /api/reviews/<user_id>  [Public]
    Returns all reviews received by a specific user.
    """
    # Verify user exists
    user = users_col.find_one({"user_id": user_id}, {"_id": 0, "name": 1, "rating": 1})
    if not user:
        return jsonify({"error": "User not found."}), 404

    # Get all reviews for this user (as reviewee)
    reviews = list(reviews_col.find({"reviewee_id": user_id}, {"_id": 0}).sort("created_at", -1))

    # Enrich with reviewer names
    for review in reviews:
        reviewer = users_col.find_one({"user_id": review["reviewer_id"]}, {"_id": 0, "name": 1})
        review["reviewer_name"] = reviewer["name"] if reviewer else "Anonymous"

    return jsonify({
        "user": user,
        "reviews": reviews,
        "count": len(reviews)
    }), 200


def _update_user_rating(user_id):
    """
    Helper: Recalculates and updates a user's average rating.
    Called after every new review submission.
    """
    all_reviews = list(reviews_col.find({"reviewee_id": user_id}, {"rating": 1}))
    if not all_reviews:
        return

    # Calculate average rating
    avg_rating = sum(r["rating"] for r in all_reviews) / len(all_reviews)
    avg_rating = round(avg_rating, 1)

    users_col.update_one({"user_id": user_id}, {"$set": {"rating": avg_rating}})
