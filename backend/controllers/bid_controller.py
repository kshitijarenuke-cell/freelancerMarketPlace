"""
bid_controller.py — Bidding with async notification on submission.
"""

import uuid
from datetime import datetime, timezone
from flask import request, jsonify, g
from config.db import bids_col, projects_col, users_col
from models.schemas import validate_bid
from tasks.notifications import notify_bid_submitted


def submit_bid():
    """
    POST /api/bids  [Protected: freelancer only]
    After submitting: fires async Celery task to notify the client.
    """
    data = request.get_json()
    is_valid, error = validate_bid(data)
    if not is_valid:
        return jsonify({"error": error}), 400

    project_id = data["project_id"]
    project = projects_col.find_one({"project_id": project_id})
    if not project:
        return jsonify({"error": "Project not found."}), 404
    if project["status"] != "open":
        return jsonify({"error": "This project is not accepting bids."}), 400

    existing_bid = bids_col.find_one({"project_id": project_id, "freelancer_id": g.user_id})
    if existing_bid:
        return jsonify({"error": "You have already submitted a bid on this project."}), 409

    bid = {
        "bid_id":        str(uuid.uuid4()),
        "project_id":    project_id,
        "freelancer_id": g.user_id,
        "proposal_text": data["proposal_text"],
        "bid_amount":    float(data["bid_amount"]),
        "timeline":      data["timeline"],
        "status":        "pending",
        "created_at":    datetime.now(timezone.utc).isoformat()
    }
    bids_col.insert_one(bid)

    # --- Async notification to client ---
    freelancer = users_col.find_one({"user_id": g.user_id}, {"name": 1})
    freelancer_name = freelancer["name"] if freelancer else "A freelancer"
    try:
        if hasattr(notify_bid_submitted, "delay"):
            # Celery is available — queue the task asynchronously
            notify_bid_submitted.delay(
                project["client_id"], project["title"],
                freelancer_name, bid["bid_amount"]
            )
        else:
            # Synchronous fallback
            notify_bid_submitted(
                project["client_id"], project["title"],
                freelancer_name, bid["bid_amount"]
            )
    except Exception:
        pass  # Never block the API response for a notification failure

    return jsonify({"message": "Bid submitted successfully!", "bid_id": bid["bid_id"]}), 201


def get_bids_for_project(project_id):
    """GET /api/projects/<id>/bids — client (owner) only"""
    project = projects_col.find_one({"project_id": project_id})
    if not project:
        return jsonify({"error": "Project not found."}), 404
    if project["client_id"] != g.user_id:
        return jsonify({"error": "Unauthorized. Only the project owner can view bids."}), 403

    bids = list(bids_col.find({"project_id": project_id}, {"_id": 0}).sort("created_at", -1))
    for bid in bids:
        freelancer = users_col.find_one(
            {"user_id": bid["freelancer_id"]},
            {"_id": 0, "name": 1, "rating": 1, "skills": 1}
        )
        if freelancer:
            bid["freelancer_name"]   = freelancer["name"]
            bid["freelancer_rating"] = freelancer["rating"]
            bid["freelancer_skills"] = freelancer.get("skills", [])
        else:
            bid["freelancer_name"] = "Unknown"
            bid["freelancer_rating"] = 0
            bid["freelancer_skills"] = []

    return jsonify({"bids": bids, "count": len(bids)}), 200


def shortlist_bid(bid_id):
    """PUT /api/bids/<bid_id>/shortlist — client only"""
    bid = bids_col.find_one({"bid_id": bid_id})
    if not bid:
        return jsonify({"error": "Bid not found."}), 404
    project = projects_col.find_one({"project_id": bid["project_id"]})
    if not project or project["client_id"] != g.user_id:
        return jsonify({"error": "Unauthorized."}), 403
    bids_col.update_one({"bid_id": bid_id}, {"$set": {"status": "shortlisted"}})
    return jsonify({"message": "Bid shortlisted!"}), 200
