"""
review_routes.py — Blueprint for review/rating endpoints.
Prefix: /api
"""

from flask import Blueprint
from middleware.auth import jwt_required
from controllers.review_controller import post_review, get_reviews

review_bp = Blueprint("reviews", __name__)

# POST /api/reviews — Submit a review
@review_bp.route("/reviews", methods=["POST"])
@jwt_required
def create():
    return post_review()

# GET /api/reviews/<user_id> — Get reviews for a user (public)
@review_bp.route("/reviews/<user_id>", methods=["GET"])
def get(user_id):
    return get_reviews(user_id)
