"""
auth_routes.py — Blueprint for authentication endpoints.
Prefix: /api
"""

from flask import Blueprint
from controllers.auth_controller import register, login

# Create a Blueprint named 'auth'
auth_bp = Blueprint("auth", __name__)

# Register: POST /api/register
auth_bp.route("/register", methods=["POST"])(register)

# Login: POST /api/login
auth_bp.route("/login", methods=["POST"])(login)
