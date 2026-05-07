"""
schemas.py — Input validation helpers
Simple validation functions used in controllers to validate incoming request data.
Returns (is_valid: bool, error_message: str)
"""


def validate_register(data):
    """Validate user registration data."""
    required = ["name", "email", "password", "role"]
    for field in required:
        if not data.get(field):
            return False, f"'{field}' is required."

    if data["role"] not in ["client", "freelancer"]:
        return False, "Role must be either 'client' or 'freelancer'."

    if len(data["password"]) < 6:
        return False, "Password must be at least 6 characters."

    if "@" not in data["email"]:
        return False, "Invalid email address."

    return True, None


def validate_login(data):
    """Validate login data."""
    if not data.get("email") or not data.get("password"):
        return False, "Email and password are required."
    return True, None


def validate_project(data):
    """Validate project creation/update data."""
    required = ["title", "description", "budget", "category", "deadline"]
    for field in required:
        if not data.get(field):
            return False, f"'{field}' is required."

    if not isinstance(data["budget"], (int, float)) or data["budget"] <= 0:
        return False, "Budget must be a positive number."

    return True, None


def validate_bid(data):
    """Validate bid submission data."""
    required = ["project_id", "proposal_text", "bid_amount", "timeline"]
    for field in required:
        if not data.get(field):
            return False, f"'{field}' is required."

    if not isinstance(data["bid_amount"], (int, float)) or data["bid_amount"] <= 0:
        return False, "Bid amount must be a positive number."

    return True, None


def validate_message(data):
    """Validate message data."""
    if not data.get("receiver_id") or not data.get("content"):
        return False, "receiver_id and content are required."
    return True, None


def validate_review(data):
    """Validate review data."""
    required = ["reviewee_id", "rating", "review_text"]
    for field in required:
        if not data.get(field):
            return False, f"'{field}' is required."

    rating = data.get("rating")
    if not isinstance(rating, (int, float)) or not (1 <= rating <= 5):
        return False, "Rating must be a number between 1 and 5."

    return True, None


def validate_payment(data, action="deposit"):
    """Validate payment data."""
    if action == "deposit":
        if not data.get("contract_id") or not data.get("amount"):
            return False, "contract_id and amount are required."
        if not isinstance(data["amount"], (int, float)) or data["amount"] <= 0:
            return False, "Amount must be a positive number."
    elif action == "release":
        if not data.get("payment_id"):
            return False, "payment_id is required."
    return True, None
