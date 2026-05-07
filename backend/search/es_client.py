"""
es_client.py — Elasticsearch client for FreelanceHub project search.

Purpose:
  Replace MongoDB regex search with Elasticsearch for fast, scalable,
  full-text project discovery with relevance scoring.

Features:
  - Index projects to Elasticsearch when created or updated
  - Remove from index when deleted
  - Search by keyword (full-text across title + description)
  - Filter by category, budget range, status
  - Sort by date or budget
  - Graceful degradation — falls back to MongoDB if ES is down

Index: "projects"
"""

import os
from elasticsearch import Elasticsearch, NotFoundError
from dotenv import load_dotenv

load_dotenv()

ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")
ES_INDEX = "projects"

# -------------------------------------------------------
# Create Elasticsearch client
# -------------------------------------------------------
try:
    _es = Elasticsearch(ES_HOST, request_timeout=3)
    info = _es.info()
    ES_ENABLED = True
    print(f"✅ Elasticsearch connected: {ES_HOST} (v{info['version']['number']})")
except Exception as e:
    _es = None
    ES_ENABLED = False
    print(f"⚠️  Elasticsearch unavailable — search falls back to MongoDB: {e}")


# -------------------------------------------------------
# Index mapping — defines how fields are stored and searched
# -------------------------------------------------------
PROJECT_MAPPING = {
    "mappings": {
        "properties": {
            "project_id":  {"type": "keyword"},          # Exact match only
            "client_id":   {"type": "keyword"},
            "title":       {"type": "text", "analyzer": "english"},   # Full-text
            "description": {"type": "text", "analyzer": "english"},   # Full-text
            "budget":      {"type": "float"},
            "category":    {"type": "keyword"},           # Exact/filter
            "status":      {"type": "keyword"},
            "deadline":    {"type": "date"},
            "created_at":  {"type": "date"},
        }
    }
}


def ensure_index():
    """Create the 'projects' index with mapping if it doesn't exist yet."""
    if not ES_ENABLED:
        return
    try:
        if not _es.indices.exists(index=ES_INDEX):
            _es.indices.create(index=ES_INDEX, body=PROJECT_MAPPING)
            print(f"✅ Elasticsearch index '{ES_INDEX}' created.")
    except Exception as e:
        print(f"⚠️  Could not create ES index: {e}")


# -------------------------------------------------------
# Index a project (called on create or update)
# -------------------------------------------------------
def index_project(project: dict):
    """
    Add or update a project document in Elasticsearch.
    Called automatically when a project is created or updated.
    """
    if not ES_ENABLED:
        return
    try:
        doc = {k: v for k, v in project.items() if k != "_id"}
        _es.index(index=ES_INDEX, id=project["project_id"], document=doc)
    except Exception as e:
        print(f"⚠️  ES index failed for project {project.get('project_id')}: {e}")


# -------------------------------------------------------
# Remove a project from the index (called on delete)
# -------------------------------------------------------
def delete_from_index(project_id: str):
    """Remove a project from Elasticsearch when deleted from MongoDB."""
    if not ES_ENABLED:
        return
    try:
        _es.delete(index=ES_INDEX, id=project_id)
    except NotFoundError:
        pass   # Already not in index — fine
    except Exception as e:
        print(f"⚠️  ES delete failed for {project_id}: {e}")


# -------------------------------------------------------
# Search projects using Elasticsearch
# -------------------------------------------------------
def search_projects(
    keyword=None,
    category=None,
    min_budget=None,
    max_budget=None,
    sort="latest",
    status="open"
):
    """
    Full-text project search using Elasticsearch.

    Returns list of matching project dicts, or None if ES is unavailable
    (caller should fall back to MongoDB in that case).

    Query strategy:
      - Multi-match on title + description for keyword (boosts title matches)
      - Term filter for category and status
      - Range filter for budget
      - Sorted by created_at (latest) or budget (highest)
    """
    if not ES_ENABLED:
        return None  # Signal to caller: use MongoDB fallback

    try:
        must_clauses  = []
        filter_clauses = []

        # Full-text keyword search across title and description
        if keyword:
            must_clauses.append({
                "multi_match": {
                    "query": keyword,
                    "fields": ["title^3", "description"],  # Title gets 3x boost
                    "fuzziness": "AUTO"                    # Handle minor typos
                }
            })

        # Filter by status (default: only open projects)
        if status:
            filter_clauses.append({"term": {"status": status}})

        # Filter by category
        if category:
            filter_clauses.append({"term": {"category": category}})

        # Filter by budget range
        range_filter = {}
        if min_budget is not None:
            range_filter["gte"] = float(min_budget)
        if max_budget is not None:
            range_filter["lte"] = float(max_budget)
        if range_filter:
            filter_clauses.append({"range": {"budget": range_filter}})

        # Sorting
        sort_field = "created_at" if sort == "latest" else "budget"
        sort_order = "desc"

        # Build the complete query
        query = {
            "query": {
                "bool": {
                    "must":   must_clauses   or [{"match_all": {}}],
                    "filter": filter_clauses
                }
            },
            "sort": [{sort_field: {"order": sort_order}}],
            "size": 100   # Max results returned
        }

        response = _es.search(index=ES_INDEX, body=query)
        hits = response["hits"]["hits"]
        return [hit["_source"] for hit in hits]

    except Exception as e:
        print(f"⚠️  ES search error: {e}")
        return None  # Fall back to MongoDB
