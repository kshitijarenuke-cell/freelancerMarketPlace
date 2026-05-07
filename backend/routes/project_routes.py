"""
project_routes.py — Blueprint for project endpoints.
Prefix: /api
"""

from flask import Blueprint
from middleware.auth import jwt_required, role_required
from controllers.project_controller import (
    create_project, get_all_projects, get_project,
    update_project, delete_project, get_my_projects
)

project_bp = Blueprint("projects", __name__)

# POST /api/projects — Create a project (clients only)
@project_bp.route("/projects", methods=["POST"])
@jwt_required
@role_required("client")
def create():
    return create_project()

# GET /api/projects — List all projects with search/filter (public)
@project_bp.route("/projects", methods=["GET"])
def list_all():
    return get_all_projects()

# GET /api/projects/mine — My projects (clients only)
@project_bp.route("/projects/mine", methods=["GET"])
@jwt_required
@role_required("client")
def my_projects():
    return get_my_projects()

# GET /api/projects/<id> — Get single project (public)
@project_bp.route("/projects/<project_id>", methods=["GET"])
def get_one(project_id):
    return get_project(project_id)

# PUT /api/projects/<id> — Update project (owner only)
@project_bp.route("/projects/<project_id>", methods=["PUT"])
@jwt_required
@role_required("client")
def update(project_id):
    return update_project(project_id)

# DELETE /api/projects/<id> — Delete project (owner only)
@project_bp.route("/projects/<project_id>", methods=["DELETE"])
@jwt_required
@role_required("client")
def delete(project_id):
    return delete_project(project_id)
