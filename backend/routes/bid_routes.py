"""
bid_routes.py — Blueprint for bidding endpoints.
Prefix: /api
"""

from flask import Blueprint
from middleware.auth import jwt_required, role_required
from controllers.bid_controller import submit_bid, get_bids_for_project, shortlist_bid

bid_bp = Blueprint("bids", __name__)

# POST /api/bids — Submit a bid (freelancers only)
@bid_bp.route("/bids", methods=["POST"])
@jwt_required
@role_required("freelancer")
def create():
    return submit_bid()

# GET /api/projects/<id>/bids — View bids on a project (project owner only)
@bid_bp.route("/projects/<project_id>/bids", methods=["GET"])
@jwt_required
@role_required("client")
def get_bids(project_id):
    return get_bids_for_project(project_id)

# PUT /api/bids/<bid_id>/shortlist — Shortlist a bid (client only)
@bid_bp.route("/bids/<bid_id>/shortlist", methods=["PUT"])
@jwt_required
@role_required("client")
def shortlist(bid_id):
    return shortlist_bid(bid_id)
