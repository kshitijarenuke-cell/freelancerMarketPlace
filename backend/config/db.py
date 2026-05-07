"""
db.py — MongoDB connection configuration
Reads MONGO_URI and DB_NAME from .env file
"""

import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# MongoDB connection URI (defaults to local MongoDB)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "freelancehub")

# Create a single MongoClient instance (reused across the app)
client = MongoClient(MONGO_URI)

# Get the database
db = client[DB_NAME]

# --- Collection references ---
# These are the 7 MongoDB collections for our marketplace
users_col      = db["users"]       # User accounts (clients & freelancers)
projects_col   = db["projects"]    # Projects posted by clients
bids_col       = db["bids"]        # Bids submitted by freelancers
contracts_col  = db["contracts"]   # Contracts created when a freelancer is hired
payments_col   = db["payments"]    # Mock escrow payments
messages_col   = db["messages"]    # Messages between users
reviews_col    = db["reviews"]     # Reviews/ratings after project completion

def get_db():
    """Helper function to return the database instance."""
    return db
