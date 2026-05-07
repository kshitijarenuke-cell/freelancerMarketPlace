"""
auth.py — JWT Authentication Middleware
Provides a decorator @jwt_required that protects routes.
Injects g.user_id and g.role into Flask's application context.
"""

import os
import jwt
from functools import wraps
from flask import request, jsonify, g
from dotenv import load_dotenv

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "fallback_secret_key")

def jwt_required(f):
    """
    Decorator that checks for a valid JWT token in the Authorization header.
    Usage: @jwt_required on any route function.
    
    Expected header format: Authorization: Bearer <token>
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = None

        # Check if Authorization header exists
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]  # Extract token after "Bearer "

        if not token:
            return jsonify({"error": "Token is missing. Please login first."}), 401

        try:
            # Decode and verify the JWT token
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            # Store user info in Flask's g object (available in the request context)
            g.user_id = payload["user_id"]
            g.role    = payload["role"]
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token has expired. Please login again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token. Please login again."}), 401

        return f(*args, **kwargs)

    return decorated_function


def role_required(required_role):
    """
    Decorator that restricts access to a specific role (client or freelancer).
    Must be used AFTER @jwt_required.
    
    Usage:
        @jwt_required
        @role_required("client")
        def my_route():
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if g.role != required_role:
                return jsonify({
                    "error": f"Access denied. Only {required_role}s can perform this action."
                }), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator
