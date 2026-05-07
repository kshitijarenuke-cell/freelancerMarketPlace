"""
hire_controller.py — Hiring with async notification to freelancer.
"""

import uuid
from datetime import datetime, timezone
from flask import request, jsonify, g
from config.db import bids_col, projects_col, contracts_col
from tasks.notifications import notify_freelancer_hired


def hire_freelancer():
    """
    POST /api/hire  [Protected: client only]
    Creates contract, updates statuses, fires async hired notification.
    """
    data = request.get_json()
    bid_id = data.get("bid_id")
    if not bid_id:
        return jsonify({"error": "bid_id is required."}), 400

    bid = bids_col.find_one({"bid_id": bid_id})
    if not bid:
        return jsonify({"error": "Bid not found."}), 404

    project_id = bid["project_id"]
    project = projects_col.find_one({"project_id": project_id})
    if not project:
        return jsonify({"error": "Project not found."}), 404
    if project["client_id"] != g.user_id:
        return jsonify({"error": "Unauthorized. Only the project owner can hire."}), 403
    if project["status"] != "open":
        return jsonify({"error": "A freelancer has already been hired for this project."}), 400

    existing_contract = contracts_col.find_one({"project_id": project_id})
    if existing_contract:
        return jsonify({"error": "A contract already exists for this project."}), 400

    contract = {
        "contract_id":   str(uuid.uuid4()),
        "project_id":    project_id,
        "client_id":     g.user_id,
        "freelancer_id": bid["freelancer_id"],
        "bid_id":        bid_id,
        "agreed_amount": bid["bid_amount"],
        "status":        "active",
        "created_at":    datetime.now(timezone.utc).isoformat()
    }
    contracts_col.insert_one(contract)

    projects_col.update_one({"project_id": project_id}, {"$set": {"status": "in-progress"}})
    bids_col.update_one({"bid_id": bid_id}, {"$set": {"status": "accepted"}})
    bids_col.update_many(
        {"project_id": project_id, "bid_id": {"$ne": bid_id}},
        {"$set": {"status": "rejected"}}
    )

    # --- Async notification to hired freelancer ---
    try:
        if hasattr(notify_freelancer_hired, "delay"):
            notify_freelancer_hired.delay(
                bid["freelancer_id"], project["title"], bid["bid_amount"]
            )
        else:
            notify_freelancer_hired(
                bid["freelancer_id"], project["title"], bid["bid_amount"]
            )
    except Exception:
        pass

    return jsonify({"message": "Freelancer hired successfully! Contract created.", "contract_id": contract["contract_id"]}), 201


def get_contract(contract_id):
    """GET /api/contracts/<contract_id>"""
    contract = contracts_col.find_one({"contract_id": contract_id}, {"_id": 0})
    if not contract:
        return jsonify({"error": "Contract not found."}), 404
    if g.user_id not in [contract["client_id"], contract["freelancer_id"]]:
        return jsonify({"error": "Unauthorized."}), 403
    return jsonify({"contract": contract}), 200


def get_my_contracts():
    """GET /api/contracts"""
    contracts = list(contracts_col.find(
        {"$or": [{"client_id": g.user_id}, {"freelancer_id": g.user_id}]},
        {"_id": 0}
    ).sort("created_at", -1))
    return jsonify({"contracts": contracts, "count": len(contracts)}), 200
