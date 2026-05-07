"""
message_routes.py — Blueprint for messaging endpoints.
Prefix: /api
"""

from flask import Blueprint
from middleware.auth import jwt_required
from controllers.message_controller import send_message, get_conversation, get_my_conversations

message_bp = Blueprint("messages", __name__)

# POST /api/messages — Send a message
@message_bp.route("/messages", methods=["POST"])
@jwt_required
def send():
    return send_message()

# GET /api/messages/<user_id> — Get conversation with a specific user
@message_bp.route("/messages/<other_user_id>", methods=["GET"])
@jwt_required
def conversation(other_user_id):
    return get_conversation(other_user_id)

# GET /api/conversations — Get list of all conversations
@message_bp.route("/conversations", methods=["GET"])
@jwt_required
def conversations():
    return get_my_conversations()
