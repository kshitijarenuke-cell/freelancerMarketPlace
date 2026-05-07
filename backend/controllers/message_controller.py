"""
message_controller.py — Simple REST-based messaging between users.
Routes: POST /api/messages, GET /api/messages/<user_id>
"""

import uuid
from datetime import datetime, timezone
from flask import request, jsonify, g
from config.db import messages_col, users_col
from models.schemas import validate_message


def send_message():
    """
    POST /api/messages  [Protected]
    Body: { receiver_id, content }
    Sends a message from the logged-in user to another user.
    """
    data = request.get_json()

    # Validate
    is_valid, error = validate_message(data)
    if not is_valid:
        return jsonify({"error": error}), 400

    receiver_id = data["receiver_id"]

    # Verify receiver exists
    receiver = users_col.find_one({"user_id": receiver_id})
    if not receiver:
        return jsonify({"error": "Receiver not found."}), 404

    # Cannot message yourself
    if receiver_id == g.user_id:
        return jsonify({"error": "You cannot message yourself."}), 400

    # Create the message document
    message = {
        "message_id":  str(uuid.uuid4()),
        "sender_id":   g.user_id,
        "receiver_id": receiver_id,
        "content":     data["content"],
        "timestamp":   datetime.now(timezone.utc).isoformat()
    }

    messages_col.insert_one(message)

    return jsonify({
        "message": "Message sent!",
        "message_id": message["message_id"]
    }), 201


def get_conversation(other_user_id):
    """
    GET /api/messages/<other_user_id>  [Protected]
    Returns the full conversation thread between the logged-in user and another user.
    Messages are sorted chronologically (oldest first).
    """
    # Verify the other user exists
    other_user = users_col.find_one({"user_id": other_user_id}, {"_id": 0, "name": 1})
    if not other_user:
        return jsonify({"error": "User not found."}), 404

    # Fetch messages where sender/receiver are these two users (in either direction)
    messages = list(messages_col.find(
        {
            "$or": [
                {"sender_id": g.user_id,      "receiver_id": other_user_id},
                {"sender_id": other_user_id,  "receiver_id": g.user_id}
            ]
        },
        {"_id": 0}
    ).sort("timestamp", 1))  # Ascending order (oldest first)

    return jsonify({
        "conversation_with": other_user["name"],
        "messages": messages,
        "count": len(messages)
    }), 200


def get_my_conversations():
    """
    GET /api/conversations  [Protected]
    Returns a list of unique users the logged-in user has messaged.
    """
    # Find all messages involving the current user
    all_messages = list(messages_col.find(
        {"$or": [{"sender_id": g.user_id}, {"receiver_id": g.user_id}]},
        {"_id": 0}
    ).sort("timestamp", -1))

    # Build a set of unique other user IDs
    seen = set()
    conversations = []
    for msg in all_messages:
        other_id = msg["receiver_id"] if msg["sender_id"] == g.user_id else msg["sender_id"]
        if other_id not in seen:
            seen.add(other_id)
            user = users_col.find_one({"user_id": other_id}, {"_id": 0, "name": 1, "role": 1})
            if user:
                conversations.append({
                    "user_id":      other_id,
                    "name":         user["name"],
                    "role":         user["role"],
                    "last_message": msg["content"],
                    "timestamp":    msg["timestamp"]
                })

    return jsonify({"conversations": conversations}), 200
