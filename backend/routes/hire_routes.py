"""
hire_routes.py — Blueprint for hiring/contract endpoints.
Prefix: /api
"""

from flask import Blueprint
from middleware.auth import jwt_required, role_required
from controllers.hire_controller import hire_freelancer, get_contract, get_my_contracts

hire_bp = Blueprint("hire", __name__)

# POST /api/hire — Hire a freelancer (client only)
@hire_bp.route("/hire", methods=["POST"])
@jwt_required
@role_required("client")
def hire():
    return hire_freelancer()

# GET /api/contracts — List my contracts
@hire_bp.route("/contracts", methods=["GET"])
@jwt_required
def contracts():
    return get_my_contracts()

# GET /api/contracts/<contract_id> — Get contract details
@hire_bp.route("/contracts/<contract_id>", methods=["GET"])
@jwt_required
def contract(contract_id):
    return get_contract(contract_id)
