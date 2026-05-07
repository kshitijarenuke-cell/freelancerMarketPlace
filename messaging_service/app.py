"""
messaging_service/app.py — Standalone Messaging Microservice for FreelanceHub

Purpose:
  A separate, independently scalable Flask service that handles
  all real-time messaging for FreelanceHub.

  It runs on port 5010 (and can be load-balanced across 5010, 5011, etc.)
  The main backend on port 5001 proxies /api/messages/* to this service
  via Nginx (see infrastructure/nginx.conf upstream: messaging_backend).

Why separate?
  Messaging is the highest-traffic feature in a marketplace.
  By isolating it, we can:
    - Scale messaging horizontally without scaling the entire API
    - Tune its resources independently (more RAM for message history)
    - Restart/deploy messaging without affecting other features

Auth:
  Uses the same JWT_SECRET as the main backend for token verification.
  Completely stateless — validates JWT on every request.

Endpoints:
  POST /send                    → Send a message
  GET  /conversation/<user_id>  → Full conversation thread
  GET  /conversations           → All conversation summaries
  GET  /health                  → Service health check

Run:
  cd messaging_service
  pip install -r requirements.txt
  python app.py
  # → Running on http://localhost:5010

Scale:
  gunicorn -w 4 -b 0.0.0.0:5010 app:app
  gunicorn -w 4 -b 0.0.0.0:5011 app:app
"""

import os
import uuid
import jwt
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

# -------------------------------------------------------
# Configuration
# -------------------------------------------------------
MONGO_URI  = os.getenv("MONGO_URI",  "mongodb://localhost:27017")
DB_NAME    = os.getenv("DB_NAME",    "freelancehub")
JWT_SECRET = os.getenv("JWT_SECRET", "freelancehub_super_secret_jwt_key_2025")
PORT       = int(os.getenv("MSG_PORT", 5010))

# -------------------------------------------------------
# MongoDB connection (own connection pool for this service)
# -------------------------------------------------------
_client       = MongoClient(MONGO_URI)
_db           = _client[DB_NAME]
messages_col  = _db["messages"]
users_col     = _db["users"]

# Create indexes for fast conversation queries
messages_col.create_index([("sender_id", 1), ("receiver_id", 1), ("timestamp", -1)])
messages_col.create_index([("receiver_id", 1), ("sender_id", 1)])

# -------------------------------------------------------
# Flask app
# -------------------------------------------------------
app = Flask(__name__)
CORS(app)


# -------------------------------------------------------
# JWT Auth helper
# -------------------------------------------------------
def get_user_from_token():
    """Extract and verify JWT from Authorization header. Returns (user_id, None) or (None, error_response)."""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None, (jsonify({"error": "Missing token."}), 401)
    token = auth.split(" ")[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload["user_id"], None
    except jwt.ExpiredSignatureError:
        return None, (jsonify({"error": "Token expired."}), 401)
    except jwt.InvalidTokenError:
        return None, (jsonify({"error": "Invalid token."}), 401)


# -------------------------------------------------------
# POST /send — Send a message
# -------------------------------------------------------
@app.route("/send", methods=["POST"])
def send_message():
    """
    POST /send
    Body: { receiver_id, content }
    Sends a message from the authenticated user to receiver_id.
    """
    user_id, err = get_user_from_token()
    if err:
        return err

    data        = request.get_json()
    receiver_id = data.get("receiver_id")
    content     = data.get("content", "").strip()

    if not receiver_id or not content:
        return jsonify({"error": "receiver_id and content are required."}), 400

    if receiver_id == user_id:
        return jsonify({"error": "Cannot message yourself."}), 400

    # Verify receiver exists
    receiver = users_col.find_one({"user_id": receiver_id}, {"_id": 0, "name": 1})
    if not receiver:
        return jsonify({"error": "Receiver not found."}), 404

    message = {
        "message_id":  str(uuid.uuid4()),
        "sender_id":   user_id,
        "receiver_id": receiver_id,
        "content":     content,
        "timestamp":   datetime.now(timezone.utc).isoformat()
    }
    messages_col.insert_one(message)

    return jsonify({
        "message":    "Message sent!",
        "message_id": message["message_id"],
        "timestamp":  message["timestamp"]
    }), 201


# -------------------------------------------------------
# GET /conversation/<other_user_id> — Fetch thread
# -------------------------------------------------------
@app.route("/conversation/<other_user_id>", methods=["GET"])
def get_conversation(other_user_id):
    """
    GET /conversation/<other_user_id>
    Returns all messages between the authenticated user and other_user_id.
    Sorted chronologically (oldest first).
    """
    user_id, err = get_user_from_token()
    if err:
        return err

    other_user = users_col.find_one({"user_id": other_user_id}, {"_id": 0, "name": 1})
    if not other_user:
        return jsonify({"error": "User not found."}), 404

    messages = list(messages_col.find(
        {
            "$or": [
                {"sender_id": user_id,       "receiver_id": other_user_id},
                {"sender_id": other_user_id, "receiver_id": user_id}
            ]
        },
        {"_id": 0}
    ).sort("timestamp", 1))

    return jsonify({
        "conversation_with": other_user["name"],
        "messages":          messages,
        "count":             len(messages)
    }), 200


# -------------------------------------------------------
# GET /conversations — List all conversation threads
# -------------------------------------------------------
@app.route("/conversations", methods=["GET"])
def get_conversations():
    """
    GET /conversations
    Returns a de-duplicated list of users the authenticated user has
    messaged, with the most recent message in each thread.
    """
    user_id, err = get_user_from_token()
    if err:
        return err

    all_messages = list(messages_col.find(
        {"$or": [{"sender_id": user_id}, {"receiver_id": user_id}]},
        {"_id": 0}
    ).sort("timestamp", -1))

    seen = set()
    conversations = []
    for msg in all_messages:
        other_id = msg["receiver_id"] if msg["sender_id"] == user_id else msg["sender_id"]
        if other_id not in seen:
            seen.add(other_id)
            other = users_col.find_one({"user_id": other_id}, {"_id": 0, "name": 1, "role": 1})
            if other:
                conversations.append({
                    "user_id":      other_id,
                    "name":         other["name"],
                    "role":         other["role"],
                    "last_message": msg["content"],
                    "timestamp":    msg["timestamp"]
                })

    return jsonify({"conversations": conversations}), 200


# -------------------------------------------------------
# GET /health — Service health check
# -------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status":  "ok",
        "service": "FreelanceHub Messaging Service",
        "port":    PORT,
        "version": "1.0.0"
    }), 200


# -------------------------------------------------------
# Run
# -------------------------------------------------------
if __name__ == "__main__":
    print(f"💬 FreelanceHub Messaging Service running at http://localhost:{PORT}")
    print(f"   Health: http://localhost:{PORT}/health")
    app.run(debug=True, host="0.0.0.0", port=PORT)
