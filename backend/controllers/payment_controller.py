"""
payment_controller.py — Payments with escrow + async release notification.
"""

import uuid
from datetime import datetime, timezone
from flask import request, jsonify, g
from config.db import payments_col, contracts_col, projects_col
from models.schemas import validate_payment
from tasks.notifications import notify_payment_deposited, notify_payment_released


def deposit():
    """POST /api/payment/deposit — Client deposits into escrow."""
    data = request.get_json()
    is_valid, error = validate_payment(data, action="deposit")
    if not is_valid:
        return jsonify({"error": error}), 400

    contract_id = data["contract_id"]
    contract = contracts_col.find_one({"contract_id": contract_id})
    if not contract:
        return jsonify({"error": "Contract not found."}), 404
    if contract["client_id"] != g.user_id:
        return jsonify({"error": "Unauthorized. Only the project client can deposit."}), 403

    existing = payments_col.find_one({"contract_id": contract_id})
    if existing:
        return jsonify({"error": "Payment already deposited for this contract."}), 409

    payment = {
        "payment_id":    str(uuid.uuid4()),
        "contract_id":   contract_id,
        "client_id":     g.user_id,
        "freelancer_id": contract["freelancer_id"],
        "amount":        float(data["amount"]),
        "status":        "escrow",
        "created_at":    datetime.now(timezone.utc).isoformat()
    }
    payments_col.insert_one(payment)

    # --- Async notification to freelancer ---
    try:
        if hasattr(notify_payment_deposited, "delay"):
            notify_payment_deposited.delay(
                contract["freelancer_id"], payment["amount"], contract_id
            )
        else:
            notify_payment_deposited(
                contract["freelancer_id"], payment["amount"], contract_id
            )
    except Exception:
        pass

    return jsonify({
        "message": "Payment deposited into escrow successfully!",
        "payment_id": payment["payment_id"],
        "amount": payment["amount"],
        "status": "escrow"
    }), 201


def release():
    """POST /api/payment/release — Client releases escrow to freelancer."""
    data = request.get_json()
    is_valid, error = validate_payment(data, action="release")
    if not is_valid:
        return jsonify({"error": error}), 400

    payment_id = data["payment_id"]
    payment = payments_col.find_one({"payment_id": payment_id})
    if not payment:
        return jsonify({"error": "Payment not found."}), 404
    if payment["client_id"] != g.user_id:
        return jsonify({"error": "Unauthorized. Only the client can release payment."}), 403
    if payment["status"] != "escrow":
        return jsonify({"error": "Payment has already been released."}), 400

    payments_col.update_one(
        {"payment_id": payment_id},
        {"$set": {"status": "released", "released_at": datetime.now(timezone.utc).isoformat()}}
    )
    contracts_col.update_one({"contract_id": payment["contract_id"]}, {"$set": {"status": "completed"}})

    contract = contracts_col.find_one({"contract_id": payment["contract_id"]})
    project_title = "your project"
    if contract:
        proj = projects_col.find_one({"project_id": contract["project_id"]})
        if proj:
            project_title = proj["title"]
            projects_col.update_one({"project_id": proj["project_id"]}, {"$set": {"status": "completed"}})

    # --- Async notification to freelancer ---
    try:
        if hasattr(notify_payment_released, "delay"):
            notify_payment_released.delay(
                payment["freelancer_id"], payment["amount"], project_title
            )
        else:
            notify_payment_released(
                payment["freelancer_id"], payment["amount"], project_title
            )
    except Exception:
        pass

    return jsonify({
        "message": "Payment released to freelancer! Project marked as completed.",
        "payment_id": payment_id,
        "status": "released"
    }), 200


def get_my_payments():
    """GET /api/payments — view my payments"""
    payments = list(payments_col.find(
        {"$or": [{"client_id": g.user_id}, {"freelancer_id": g.user_id}]},
        {"_id": 0}
    ).sort("created_at", -1))
    return jsonify({"payments": payments, "count": len(payments)}), 200
