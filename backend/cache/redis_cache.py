"""
redis_cache.py — Redis caching layer for FreelanceHub.

Purpose:
  Cache frequently accessed, read-heavy data (projects, user profiles)
  so MongoDB is not hit on every request.

Strategy:
  - Cache individual project by project_id  (TTL: 5 min)
  - Cache all-projects listing              (TTL: 2 min)
  - Cache user profile by user_id           (TTL: 10 min)
  - Invalidate (delete) cache on any write operation

Graceful degradation:
  If Redis is not running, all cache calls silently fall back
  to MongoDB — the app continues working normally.
"""

import os
import json
import redis
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# TTL constants (seconds)
TTL_PROJECT        = 300   # 5 minutes — single project detail
TTL_PROJECTS_LIST  = 120   # 2 minutes — full project listing
TTL_USER_PROFILE   = 600   # 10 minutes — user profile

# -------------------------------------------------------
# Create Redis client with connection pool for efficiency
# -------------------------------------------------------
try:
    _redis_client = redis.Redis.from_url(
        REDIS_URL,
        decode_responses=True,          # Return strings, not bytes
        socket_connect_timeout=2,       # Fail fast if Redis is down
        socket_timeout=2
    )
    _redis_client.ping()                # Test connection on startup
    CACHE_ENABLED = True
    print("✅ Redis cache connected:", REDIS_URL)
except Exception as e:
    _redis_client = None
    CACHE_ENABLED = False
    print(f"⚠️  Redis unavailable — running without cache: {e}")


# -------------------------------------------------------
# Key builders — centralise all cache key naming
# -------------------------------------------------------
def _key_project(project_id):
    return f"project:{project_id}"

def _key_projects_list(params=""):
    """Key for project list; include query params so different filters don't collide."""
    return f"projects:list:{params}"

def _key_user(user_id):
    return f"user:{user_id}"


# -------------------------------------------------------
# Core cache helpers
# -------------------------------------------------------
def cache_get(key):
    """Retrieve a value from cache. Returns None if miss or Redis is down."""
    if not CACHE_ENABLED:
        return None
    try:
        raw = _redis_client.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


def cache_set(key, value, ttl):
    """Store a value in cache with TTL. Silently skips if Redis is down."""
    if not CACHE_ENABLED:
        return
    try:
        _redis_client.setex(key, ttl, json.dumps(value, default=str))
    except Exception:
        pass


def cache_delete(key):
    """Delete a specific cache key."""
    if not CACHE_ENABLED:
        return
    try:
        _redis_client.delete(key)
    except Exception:
        pass


def cache_delete_pattern(pattern):
    """Delete all cache keys matching a pattern (e.g. 'projects:list:*')."""
    if not CACHE_ENABLED:
        return
    try:
        keys = _redis_client.keys(pattern)
        if keys:
            _redis_client.delete(*keys)
    except Exception:
        pass


# -------------------------------------------------------
# High-level domain helpers used in controllers
# -------------------------------------------------------
def get_cached_project(project_id):
    return cache_get(_key_project(project_id))

def set_cached_project(project_id, project_data):
    cache_set(_key_project(project_id), project_data, TTL_PROJECT)

def invalidate_project(project_id):
    """Call after any write on a project — clears both the project and list caches."""
    cache_delete(_key_project(project_id))
    cache_delete_pattern("projects:list:*")

def get_cached_projects_list(params_str):
    return cache_get(_key_projects_list(params_str))

def set_cached_projects_list(params_str, data):
    cache_set(_key_projects_list(params_str), data, TTL_PROJECTS_LIST)

def get_cached_user(user_id):
    return cache_get(_key_user(user_id))

def set_cached_user(user_id, user_data):
    cache_set(_key_user(user_id), user_data, TTL_USER_PROFILE)

def invalidate_user(user_id):
    cache_delete(_key_user(user_id))
