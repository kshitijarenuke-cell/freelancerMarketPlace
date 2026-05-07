"""
app.py — Main Flask application entry point.
Now includes:
  - Redis cache init
  - Elasticsearch index setup
  - Notifications API
  - CDN file upload endpoint
  - All original blueprints
"""

import os
import uuid
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

load_dotenv()

# Import route blueprints
from routes.auth_routes    import auth_bp
from routes.project_routes import project_bp
from routes.bid_routes     import bid_bp
from routes.hire_routes    import hire_bp
from routes.message_routes import message_bp
from routes.payment_routes import payment_bp
from routes.review_routes  import review_bp

UPLOAD_FOLDER   = os.getenv("UPLOAD_FOLDER", "static/uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "pdf", "docx"}
CDN_BASE_URL    = os.getenv("CDN_BASE_URL", "http://localhost:5001/static")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def create_app():
    """Application factory."""
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload

    # Ensure upload directory exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # --- CORS: allow frontend on any port to call /api/* ---
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # --- Register all route blueprints ---
    app.register_blueprint(auth_bp,    url_prefix="/api")
    app.register_blueprint(project_bp, url_prefix="/api")
    app.register_blueprint(bid_bp,     url_prefix="/api")
    app.register_blueprint(hire_bp,    url_prefix="/api")
    app.register_blueprint(message_bp, url_prefix="/api")
    app.register_blueprint(payment_bp, url_prefix="/api")
    app.register_blueprint(review_bp,  url_prefix="/api")

    # -------------------------------------------------------
    # CDN — File Upload Endpoint
    # Serves profile images and attachments.
    # In production: swap CDN_BASE_URL to your CDN domain
    # (e.g. https://cdn.freelancehub.com) and upload to S3/GCS.
    # -------------------------------------------------------
    @app.route("/api/upload", methods=["POST"])
    def upload_file():
        """
        POST /api/upload
        Multipart form data: file=<file>
        Returns CDN URL for the uploaded file.
        """
        if "file" not in request.files:
            return jsonify({"error": "No file provided."}), 400

        f = request.files["file"]
        if f.filename == "":
            return jsonify({"error": "Empty filename."}), 400

        if not allowed_file(f.filename):
            return jsonify({"error": f"File type not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"}), 400

        # Create a unique filename to prevent overwrites
        ext          = f.filename.rsplit(".", 1)[1].lower()
        unique_name  = f"{uuid.uuid4().hex}.{ext}"
        safe_name    = secure_filename(unique_name)
        save_path    = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)

        f.save(save_path)

        # Return the CDN URL (in dev: localhost; in prod: your CDN domain)
        cdn_url = f"{CDN_BASE_URL}/uploads/{safe_name}"
        return jsonify({"message": "File uploaded successfully!", "url": cdn_url}), 201

    # -------------------------------------------------------
    # Notifications Endpoint
    # -------------------------------------------------------
    @app.route("/api/notifications", methods=["GET"])
    def get_notifications():
        """
        GET /api/notifications?user_id=<uid>
        Returns unread notifications for a user.
        """
        from middleware.auth import jwt_required
        from flask import g
        from config.db import db

        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            return jsonify({"error": "Token required."}), 401

        import jwt as pyjwt
        JWT_SECRET = os.getenv("JWT_SECRET", "fallback")
        try:
            payload = pyjwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            user_id = payload["user_id"]
        except Exception:
            return jsonify({"error": "Invalid token."}), 401

        notifications_col = db["notifications"]
        notifs = list(notifications_col.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("created_at", -1).limit(50))

        # Mark all as read
        notifications_col.update_many(
            {"user_id": user_id, "read": False},
            {"$set": {"read": True}}
        )

        unread_count = sum(1 for n in notifs if not n.get("read", True))
        return jsonify({"notifications": notifs, "unread_count": unread_count}), 200

    # -------------------------------------------------------
    # Health Check
    # -------------------------------------------------------
    @app.route("/api/health", methods=["GET"])
    def health():
        from cache.redis_cache import CACHE_ENABLED
        from search.es_client import ES_ENABLED
        return jsonify({
            "status":          "ok",
            "message":         "FreelanceHub API is running!",
            "version":         "2.0.0",
            "redis_cache":     "connected" if CACHE_ENABLED else "unavailable (using MongoDB direct)",
            "elasticsearch":   "connected" if ES_ENABLED else "unavailable (using MongoDB fallback)",
            "notifications":   "enabled"
        }), 200

    # -------------------------------------------------------
    # Global error handlers
    # -------------------------------------------------------
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Endpoint not found."}), 404

    @app.errorhandler(413)
    def file_too_large(e):
        return jsonify({"error": "File too large. Maximum size is 16 MB."}), 413

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Internal server error.", "details": str(e)}), 500

    return app


if __name__ == "__main__":
    app = create_app()

    # Initialise Elasticsearch index on startup
    try:
        from search.es_client import ensure_index
        ensure_index()
    except Exception:
        pass

    port = int(os.getenv("PORT", 5001))
    print(f"🚀 FreelanceHub API v2.0 running at http://localhost:{port}")
    print(f"📡 Health check: http://localhost:{port}/api/health")
    print(f"📁 CDN uploads:  http://localhost:{port}/static/uploads/")
    app.run(debug=True, host="0.0.0.0", port=port)
