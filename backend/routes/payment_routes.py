"""
payment_routes.py — Blueprint for payment/escrow endpoints.
Prefix: /api
"""

from flask import Blueprint
from middleware.auth import jwt_required, role_required
from controllers.payment_controller import deposit, release, get_my_payments

payment_bp = Blueprint("payments", __name__)

# POST /api/payment/deposit — Client deposits into escrow
@payment_bp.route("/payment/deposit", methods=["POST"])
@jwt_required
@role_required("client")
def make_deposit():
    return deposit()

# POST /api/payment/release — Client releases escrow payment
@payment_bp.route("/payment/release", methods=["POST"])
@jwt_required
@role_required("client")
def make_release():
    return release()

# GET /api/payments — View my payments
@payment_bp.route("/payments", methods=["GET"])
@jwt_required
def payments():
    return get_my_payments()
