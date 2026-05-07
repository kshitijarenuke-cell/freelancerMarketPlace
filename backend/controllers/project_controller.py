"""
project_controller.py — CRUD for projects with Redis caching and Elasticsearch search.

Changes from v1:
  - get_all_projects()  → tries ES first, falls back to MongoDB
  - get_project()       → tries Redis cache first, falls back to MongoDB
  - create_project()    → indexes into ES + invalidates list cache
  - update_project()    → re-indexes ES + invalidates caches
  - delete_project()    → removes from ES + invalidates caches
"""

import uuid
from datetime import datetime, timezone
from flask import request, jsonify, g
from config.db import projects_col, users_col
from models.schemas import validate_project
from cache.redis_cache import (
    get_cached_project, set_cached_project, invalidate_project,
    get_cached_projects_list, set_cached_projects_list
)
from search.es_client import search_projects, index_project, delete_from_index


def create_project():
    """
    POST /api/projects  [Protected: client only]
    Creates project → saves to MongoDB → indexes in Elasticsearch → invalidates Redis list cache.
    """
    data = request.get_json()
    is_valid, error = validate_project(data)
    if not is_valid:
        return jsonify({"error": error}), 400

    project = {
        "project_id":  str(uuid.uuid4()),
        "client_id":   g.user_id,
        "title":       data["title"],
        "description": data["description"],
        "budget":      float(data["budget"]),
        "category":    data["category"],
        "deadline":    data["deadline"],
        "status":      "open",
        "created_at":  datetime.now(timezone.utc).isoformat()
    }

    # 1. Save to MongoDB (source of truth)
    projects_col.insert_one(project)

    # 2. Index into Elasticsearch for fast search
    index_project(project)

    # 3. Invalidate the project list cache so fresh data is served
    invalidate_project(project["project_id"])

    return jsonify({"message": "Project created successfully!", "project_id": project["project_id"]}), 201


def get_all_projects():
    """
    GET /api/projects  [Public]
    Search flow:
      1. Build cache key from query params
      2. Try Redis cache   → return if hit
      3. Try Elasticsearch → return + cache if available
      4. Fallback to MongoDB regex search
    """
    keyword    = request.args.get("q")
    category   = request.args.get("category")
    min_budget = request.args.get("min_budget")
    max_budget = request.args.get("max_budget")
    sort_by    = request.args.get("sort", "latest")

    # Build a deterministic cache key from all query params
    cache_key = f"q={keyword}&cat={category}&min={min_budget}&max={max_budget}&sort={sort_by}"

    # --- Step 1: Redis cache check ---
    cached = get_cached_projects_list(cache_key)
    if cached is not None:
        cached["_source"] = "redis_cache"
        return jsonify(cached), 200

    # --- Step 2: Elasticsearch search ---
    es_results = search_projects(
        keyword=keyword,
        category=category,
        min_budget=float(min_budget) if min_budget else None,
        max_budget=float(max_budget) if max_budget else None,
        sort=sort_by
    )

    if es_results is not None:
        # ES returned results — enrich with client names
        for p in es_results:
            client = users_col.find_one({"user_id": p["client_id"]}, {"_id": 0, "name": 1})
            p["client_name"] = client["name"] if client else "Unknown"

        result = {"projects": es_results, "count": len(es_results), "_source": "elasticsearch"}
        set_cached_projects_list(cache_key, result)
        return jsonify(result), 200

    # --- Step 3: MongoDB fallback ---
    query = {}
    if keyword:
        query["$or"] = [
            {"title":       {"$regex": keyword, "$options": "i"}},
            {"description": {"$regex": keyword, "$options": "i"}}
        ]
    if category:
        query["category"] = {"$regex": category, "$options": "i"}
    budget_filter = {}
    if min_budget:
        budget_filter["$gte"] = float(min_budget)
    if max_budget:
        budget_filter["$lte"] = float(max_budget)
    if budget_filter:
        query["budget"] = budget_filter

    sort_order = [("created_at", -1)] if sort_by != "budget" else [("budget", -1)]
    projects = list(projects_col.find(query, {"_id": 0}).sort(sort_order))

    for project in projects:
        client = users_col.find_one({"user_id": project["client_id"]}, {"_id": 0, "name": 1})
        project["client_name"] = client["name"] if client else "Unknown"

    result = {"projects": projects, "count": len(projects), "_source": "mongodb"}
    set_cached_projects_list(cache_key, result)
    return jsonify(result), 200


def get_project(project_id):
    """
    GET /api/projects/<project_id>  [Public]
    Flow: Redis cache → MongoDB
    """
    # --- Redis cache check ---
    cached = get_cached_project(project_id)
    if cached is not None:
        cached["_source"] = "redis_cache"
        return jsonify({"project": cached}), 200

    # --- MongoDB lookup ---
    project = projects_col.find_one({"project_id": project_id}, {"_id": 0})
    if not project:
        return jsonify({"error": "Project not found."}), 404

    client = users_col.find_one({"user_id": project["client_id"]}, {"_id": 0, "name": 1})
    project["client_name"] = client["name"] if client else "Unknown"
    project["_source"] = "mongodb"

    # Cache the result for next request
    set_cached_project(project_id, project)

    return jsonify({"project": project}), 200


def update_project(project_id):
    """
    PUT /api/projects/<project_id>  [Protected: owner only]
    After update: re-indexes in ES + invalidates Redis cache.
    """
    project = projects_col.find_one({"project_id": project_id})
    if not project:
        return jsonify({"error": "Project not found."}), 404
    if project["client_id"] != g.user_id:
        return jsonify({"error": "Unauthorized. You can only edit your own projects."}), 403
    if project["status"] != "open":
        return jsonify({"error": "Cannot edit a project that is already in progress."}), 400

    data = request.get_json()
    updates = {f: data[f] for f in ["title", "description", "budget", "category", "deadline"] if f in data}
    if not updates:
        return jsonify({"error": "No valid fields provided for update."}), 400

    projects_col.update_one({"project_id": project_id}, {"$set": updates})

    # Re-fetch updated document
    updated = projects_col.find_one({"project_id": project_id}, {"_id": 0})

    # Update Elasticsearch index
    index_project(updated)

    # Invalidate both the project cache and the list cache
    invalidate_project(project_id)

    return jsonify({"message": "Project updated successfully!"}), 200


def delete_project(project_id):
    """
    DELETE /api/projects/<project_id>  [Protected: owner only]
    After delete: removes from ES index + invalidates Redis cache.
    """
    project = projects_col.find_one({"project_id": project_id})
    if not project:
        return jsonify({"error": "Project not found."}), 404
    if project["client_id"] != g.user_id:
        return jsonify({"error": "Unauthorized. You can only delete your own projects."}), 403
    if project["status"] != "open":
        return jsonify({"error": "Cannot delete a project that is in progress or completed."}), 400

    projects_col.delete_one({"project_id": project_id})

    # Remove from Elasticsearch index
    delete_from_index(project_id)

    # Invalidate Redis caches
    invalidate_project(project_id)

    return jsonify({"message": "Project deleted successfully!"}), 200


def get_my_projects():
    """GET /api/projects/mine  [Protected: client only]"""
    projects = list(projects_col.find({"client_id": g.user_id}, {"_id": 0}).sort("created_at", -1))
    return jsonify({"projects": projects, "count": len(projects)}), 200
