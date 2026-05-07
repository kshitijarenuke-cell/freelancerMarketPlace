"""
auth_controller.py — Handles user registration and login.
Routes: POST /api/register, POST /api/login
"""

import os
import uuid
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from flask import request, jsonify
from config.db import users_col
from models.schemas import validate_register, validate_login
from dotenv import load_dotenv

load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET", "fallback_secret_key")


def generate_token(user_id, role):
    """Generate a JWT token valid for 7 days."""
    payload = {
        "user_id": user_id,
        "role": role,
        # Token expires in 7 days
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def register():
    """
    POST /api/register
    Body: { name, email, password, role, skills (optional), experience (optional) }
    Creates a new user account. Returns JWT token.
    """
    data = request.get_json()

    # Validate input fields
    is_valid, error = validate_register(data)
    if not is_valid:
        return jsonify({"error": error}), 400

    # Check if email already exists
    if users_col.find_one({"email": data["email"]}):
        return jsonify({"error": "Email already registered. Please login."}), 409

    # Hash the password using bcrypt (never store plain text passwords)
    hashed_pw = bcrypt.hashpw(data["password"].encode("utf-8"), bcrypt.gensalt())

    # Build the user document
    user = {
        "user_id":    str(uuid.uuid4()),          # Unique ID
        "name":       data["name"],
        "email":      data["email"],
        "password":   hashed_pw.decode("utf-8"),  # Store as string
        "role":       data["role"],               # "client" or "freelancer"
        "skills":     data.get("skills", []),     # Array of skill strings
        "experience": data.get("experience", ""),
        "rating":     0,                          # Default rating
        "portfolio":  data.get("portfolio", ""),
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    users_col.insert_one(user)

    # Generate JWT token for immediate login after registration
    token = generate_token(user["user_id"], user["role"])

    return jsonify({
        "message": "Registration successful!",
        "token": token,
        "user": {
            "user_id": user["user_id"],
            "name":    user["name"],
            "email":   user["email"],
            "role":    user["role"]
        }
    }), 201


def login():
    """
    POST /api/login
    Body: { email, password }
    Verifies credentials and returns a JWT token.
    """
    data = request.get_json()

    # Validate input
    is_valid, error = validate_login(data)
    if not is_valid:
        return jsonify({"error": error}), 400

    # Find user by email
    user = users_col.find_one({"email": data["email"]})
    if not user:
        return jsonify({"error": "No account found with this email."}), 404

    # Verify the password against the stored bcrypt hash
    password_matches = bcrypt.checkpw(
        data["password"].encode("utf-8"),
        user["password"].encode("utf-8")
    )
    if not password_matches:
        return jsonify({"error": "Incorrect password."}), 401

    # Generate JWT token
    token = generate_token(user["user_id"], user["role"])

    return jsonify({
        "message": "Login successful!",
        "token": token,
        "user": {
            "user_id": user["user_id"],
            "name":    user["name"],
            "email":   user["email"],
            "role":    user["role"]
        }
    }), 200
