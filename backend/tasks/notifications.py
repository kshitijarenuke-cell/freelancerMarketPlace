"""
notifications.py — Celery async task queue for FreelanceHub notifications.

Purpose:
  Offload notification delivery from the main request/response cycle.
  When a bid is submitted, a freelancer hired, or payment released,
  the API responds immediately and a background Celery worker handles
  the notification asynchronously.

Architecture:
  Broker:  Redis (same instance as the cache)
  Backend: Redis (stores task results)
  Worker:  Run separately with:
           celery -A tasks.notifications worker --loglevel=info

Notification types:
  - bid_submitted    → notify client that someone bid on their project
  - freelancer_hired → notify freelancer they were selected
  - payment_deposited→ notify freelancer escrow is ready
  - payment_released → notify freelancer payment is released
  - review_posted    → notify user they received a review

Graceful degradation:
  If Celery/Redis is not running, notifications are simply logged to console
  and the main API continues working normally.
"""

import os
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

REDIS_URL    = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_ENABLED = False
celery_app   = None

# -------------------------------------------------------
# Try to initialise Celery (requires Redis + celery installed)
# -------------------------------------------------------
try:
    from celery import Celery

    celery_app = Celery(
        "freelancehub_notifications",
        broker=REDIS_URL,
        backend=REDIS_URL
    )

    # Configuration
    celery_app.conf.update(
        task_serializer      = "json",
        result_serializer    = "json",
        accept_content       = ["json"],
        timezone             = "Asia/Kolkata",
        enable_utc           = True,
        task_track_started   = True,
        worker_prefetch_multiplier = 1,   # Process one task at a time per worker
    )

    CELERY_ENABLED = True
    print("✅ Celery task queue configured (broker: Redis)")

except ImportError:
    print("⚠️  Celery not installed — async notifications disabled.")
except Exception as e:
    print(f"⚠️  Celery init failed — notifications will be logged only: {e}")


# -------------------------------------------------------
# Import MongoDB notifications collection
# -------------------------------------------------------
try:
    from config.db import db
    notifications_col = db["notifications"]
except Exception:
    notifications_col = None


# -------------------------------------------------------
# Helper — save notification to MongoDB
# -------------------------------------------------------
def _save_notification(user_id, type_, message, data=None):
    """Persist a notification record in the 'notifications' MongoDB collection."""
    if notifications_col is None:
        return
    try:
        notifications_col.insert_one({
            "user_id":    user_id,
            "type":       type_,
            "message":    message,
            "data":       data or {},
            "read":       False,
            "created_at": datetime.now(timezone.utc).isoformat()
        })
    except Exception as e:
        print(f"⚠️  Could not save notification: {e}")


# -------------------------------------------------------
# Celery task definitions
# Each task saves to MongoDB AND would send push/email in production
# -------------------------------------------------------

if CELERY_ENABLED and celery_app:

    @celery_app.task(name="notify.bid_submitted", bind=True, max_retries=3)
    def notify_bid_submitted(self, client_id, project_title, freelancer_name, bid_amount):
        """Async: Notify client that a new bid arrived on their project."""
        try:
            message = f"💰 {freelancer_name} submitted a bid of ₹{bid_amount:,.0f} on '{project_title}'"
            _save_notification(client_id, "bid_submitted", message, {
                "freelancer_name": freelancer_name,
                "bid_amount":      bid_amount
            })
            print(f"[NOTIFY] {message}")
        except Exception as exc:
            raise self.retry(exc=exc, countdown=30)

    @celery_app.task(name="notify.freelancer_hired", bind=True, max_retries=3)
    def notify_freelancer_hired(self, freelancer_id, project_title, agreed_amount):
        """Async: Notify freelancer they were hired."""
        try:
            message = f"🎉 Congratulations! You were hired for '{project_title}' at ₹{agreed_amount:,.0f}"
            _save_notification(freelancer_id, "freelancer_hired", message, {
                "project_title": project_title,
                "agreed_amount": agreed_amount
            })
            print(f"[NOTIFY] {message}")
        except Exception as exc:
            raise self.retry(exc=exc, countdown=30)

    @celery_app.task(name="notify.payment_deposited", bind=True, max_retries=3)
    def notify_payment_deposited(self, freelancer_id, amount, contract_id):
        """Async: Notify freelancer that escrow has been deposited — work can start."""
        try:
            message = f"✅ Escrow payment of ₹{amount:,.0f} deposited. You can start working!"
            _save_notification(freelancer_id, "payment_deposited", message, {
                "amount": amount, "contract_id": contract_id
            })
            print(f"[NOTIFY] {message}")
        except Exception as exc:
            raise self.retry(exc=exc, countdown=30)

    @celery_app.task(name="notify.payment_released", bind=True, max_retries=3)
    def notify_payment_released(self, freelancer_id, amount, project_title):
        """Async: Notify freelancer their payment has been released."""
        try:
            message = f"💸 Payment of ₹{amount:,.0f} released for '{project_title}'. Great work!"
            _save_notification(freelancer_id, "payment_released", message, {
                "amount": amount, "project_title": project_title
            })
            print(f"[NOTIFY] {message}")
        except Exception as exc:
            raise self.retry(exc=exc, countdown=30)

    @celery_app.task(name="notify.review_posted", bind=True, max_retries=3)
    def notify_review_posted(self, reviewee_id, reviewer_name, rating):
        """Async: Notify user that someone reviewed them."""
        try:
            message = f"⭐ {reviewer_name} gave you a {rating}/5 star review!"
            _save_notification(reviewee_id, "review_posted", message, {
                "reviewer_name": reviewer_name, "rating": rating
            })
            print(f"[NOTIFY] {message}")
        except Exception as exc:
            raise self.retry(exc=exc, countdown=30)

else:
    # ---------------------------------------------------
    # Fallback stubs — synchronous, logs only (no queue)
    # ---------------------------------------------------
    def notify_bid_submitted(client_id, project_title, freelancer_name, bid_amount):
        msg = f"[NOTIFY-SYNC] Bid of ₹{bid_amount:,.0f} by {freelancer_name} on '{project_title}'"
        _save_notification(client_id, "bid_submitted", msg)
        print(msg)

    def notify_freelancer_hired(freelancer_id, project_title, agreed_amount):
        msg = f"[NOTIFY-SYNC] {freelancer_id} hired for '{project_title}' at ₹{agreed_amount:,.0f}"
        _save_notification(freelancer_id, "freelancer_hired", msg)
        print(msg)

    def notify_payment_deposited(freelancer_id, amount, contract_id):
        msg = f"[NOTIFY-SYNC] Escrow ₹{amount:,.0f} deposited for contract {contract_id}"
        _save_notification(freelancer_id, "payment_deposited", msg)
        print(msg)

    def notify_payment_released(freelancer_id, amount, project_title):
        msg = f"[NOTIFY-SYNC] ₹{amount:,.0f} released for '{project_title}'"
        _save_notification(freelancer_id, "payment_released", msg)
        print(msg)

    def notify_review_posted(reviewee_id, reviewer_name, rating):
        msg = f"[NOTIFY-SYNC] {reviewer_name} gave {reviewee_id} a {rating}/5 review"
        _save_notification(reviewee_id, "review_posted", msg)
        print(msg)
