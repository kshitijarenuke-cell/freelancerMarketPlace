"""
seed.py — Populate MongoDB with sample data for testing.

Run with: python seed.py
This will clear existing data and insert fresh sample records.

Default test credentials:
  CLIENT:     alice@test.com / password123
  CLIENT:     bob@test.com / password123
  FREELANCER: charlie@test.com / password123
  FREELANCER: diana@test.com / password123
  FREELANCER: eve@test.com / password123
"""

import uuid
import bcrypt
from datetime import datetime, timezone, timedelta
from config.db import (
    users_col, projects_col, bids_col,
    contracts_col, payments_col, messages_col, reviews_col
)


def hash_pw(password):
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def seed():
    print("🌱 Seeding FreelanceHub database...")

    # ---- CLEAR EXISTING DATA ----
    users_col.delete_many({})
    projects_col.delete_many({})
    bids_col.delete_many({})
    contracts_col.delete_many({})
    payments_col.delete_many({})
    messages_col.delete_many({})
    reviews_col.delete_many({})
    print("✅ Cleared existing data.")

    # ---- USERS ----
    now = datetime.now(timezone.utc)

    # 2 Clients
    alice_id   = str(uuid.uuid4())
    bob_id     = str(uuid.uuid4())
    # 3 Freelancers
    charlie_id = str(uuid.uuid4())
    diana_id   = str(uuid.uuid4())
    eve_id     = str(uuid.uuid4())

    users = [
        {
            "user_id":    alice_id,
            "name":       "Alice Johnson",
            "email":      "alice@test.com",
            "password":   hash_pw("password123"),
            "role":       "client",
            "skills":     [],
            "experience": "5 years managing tech projects",
            "rating":     4.8,
            "portfolio":  "",
            "created_at": now.isoformat()
        },
        {
            "user_id":    bob_id,
            "name":       "Bob Smith",
            "email":      "bob@test.com",
            "password":   hash_pw("password123"),
            "role":       "client",
            "skills":     [],
            "experience": "Startup founder",
            "rating":     4.5,
            "portfolio":  "",
            "created_at": now.isoformat()
        },
        {
            "user_id":    charlie_id,
            "name":       "Charlie Dev",
            "email":      "charlie@test.com",
            "password":   hash_pw("password123"),
            "role":       "freelancer",
            "skills":     ["Python", "Flask", "MongoDB", "React"],
            "experience": "3 years full-stack development",
            "rating":     4.9,
            "portfolio":  "https://charliedev.portfolio.com",
            "created_at": now.isoformat()
        },
        {
            "user_id":    diana_id,
            "name":       "Diana Design",
            "email":      "diana@test.com",
            "password":   hash_pw("password123"),
            "role":       "freelancer",
            "skills":     ["UI/UX", "Figma", "CSS", "HTML"],
            "experience": "4 years UI/UX design",
            "rating":     4.7,
            "portfolio":  "https://dianadesign.com",
            "created_at": now.isoformat()
        },
        {
            "user_id":    eve_id,
            "name":       "Eve Analytics",
            "email":      "eve@test.com",
            "password":   hash_pw("password123"),
            "role":       "freelancer",
            "skills":     ["Data Science", "Python", "Machine Learning", "SQL"],
            "experience": "2 years data science",
            "rating":     4.6,
            "portfolio":  "",
            "created_at": now.isoformat()
        }
    ]
    users_col.insert_many(users)
    print(f"✅ Inserted {len(users)} users.")

    # ---- PROJECTS ----
    p1_id = str(uuid.uuid4())
    p2_id = str(uuid.uuid4())
    p3_id = str(uuid.uuid4())
    p4_id = str(uuid.uuid4())
    p5_id = str(uuid.uuid4())

    deadline = (now + timedelta(days=30)).isoformat()

    projects = [
        {
            "project_id":  p1_id,
            "client_id":   alice_id,
            "title":       "Build a REST API for E-commerce Platform",
            "description": "Need a scalable REST API using Flask and MongoDB for an e-commerce platform. Should include product management, cart, and order APIs.",
            "budget":      1500.0,
            "category":    "Web Development",
            "deadline":    deadline,
            "status":      "open",
            "created_at":  now.isoformat()
        },
        {
            "project_id":  p2_id,
            "client_id":   alice_id,
            "title":       "Design a Mobile App UI/UX for Fitness Tracker",
            "description": "Looking for a creative UI/UX designer to design a fitness tracking mobile app. Deliverables: wireframes, mockups, and a Figma prototype.",
            "budget":      800.0,
            "category":    "Design",
            "deadline":    deadline,
            "status":      "open",
            "created_at":  (now - timedelta(hours=2)).isoformat()
        },
        {
            "project_id":  p3_id,
            "client_id":   bob_id,
            "title":       "Machine Learning Model for Customer Churn Prediction",
            "description": "Build a ML model to predict customer churn using historical data. Prefer Python with sklearn or TensorFlow. Provide Jupyter notebook with analysis.",
            "budget":      2000.0,
            "category":    "Data Science",
            "deadline":    deadline,
            "status":      "in-progress",
            "created_at":  (now - timedelta(days=3)).isoformat()
        },
        {
            "project_id":  p4_id,
            "client_id":   bob_id,
            "title":       "WordPress Website for Local Restaurant",
            "description": "Create a professional WordPress website for a restaurant. Need menu management, online reservation system, and contact form.",
            "budget":      500.0,
            "category":    "Web Development",
            "deadline":    deadline,
            "status":      "open",
            "created_at":  (now - timedelta(hours=5)).isoformat()
        },
        {
            "project_id":  p5_id,
            "client_id":   alice_id,
            "title":       "Data Visualization Dashboard for Sales Analytics",
            "description": "Build an interactive dashboard using Python (Plotly/Dash) to visualize monthly sales data from CSV files. Should have filters and export options.",
            "budget":      1200.0,
            "category":    "Data Science",
            "deadline":    deadline,
            "status":      "completed",
            "created_at":  (now - timedelta(days=10)).isoformat()
        }
    ]
    projects_col.insert_many(projects)
    print(f"✅ Inserted {len(projects)} projects.")

    # ---- BIDS ----
    b1_id = str(uuid.uuid4())
    b2_id = str(uuid.uuid4())
    b3_id = str(uuid.uuid4())
    b4_id = str(uuid.uuid4())

    bids = [
        {
            "bid_id":        b1_id,
            "project_id":    p1_id,
            "freelancer_id": charlie_id,
            "proposal_text": "I have 3 years of experience with Flask and MongoDB. I can build a scalable REST API with proper documentation and unit tests. I'll use JWT for authentication and provide Postman collection.",
            "bid_amount":    1200.0,
            "timeline":      "14 days",
            "status":        "pending",
            "created_at":    now.isoformat()
        },
        {
            "bid_id":        b2_id,
            "project_id":    p1_id,
            "freelancer_id": diana_id,
            "proposal_text": "While my main skill is design, I also have backend experience. I can build the API and make sure the documentation is beautiful and clear.",
            "bid_amount":    1400.0,
            "timeline":      "21 days",
            "status":        "pending",
            "created_at":    (now - timedelta(hours=1)).isoformat()
        },
        {
            "bid_id":        b3_id,
            "project_id":    p2_id,
            "freelancer_id": diana_id,
            "proposal_text": "UI/UX design is my specialty! I'll create wireframes, high-fidelity mockups, and a fully interactive Figma prototype. I've designed 10+ mobile apps.",
            "bid_amount":    750.0,
            "timeline":      "10 days",
            "status":        "shortlisted",
            "created_at":    now.isoformat()
        },
        {
            "bid_id":        b4_id,
            "project_id":    p3_id,
            "freelancer_id": eve_id,
            "proposal_text": "Data science is my passion! I'll build a customer churn model with >85% accuracy using Python and sklearn, with full EDA and visualization.",
            "bid_amount":    1800.0,
            "timeline":      "21 days",
            "status":        "accepted",
            "created_at":    (now - timedelta(days=3)).isoformat()
        }
    ]
    bids_col.insert_many(bids)
    print(f"✅ Inserted {len(bids)} bids.")

    # ---- CONTRACT (for in-progress project p3) ----
    contract_id = str(uuid.uuid4())
    contracts_col.insert_one({
        "contract_id":   contract_id,
        "project_id":    p3_id,
        "client_id":     bob_id,
        "freelancer_id": eve_id,
        "bid_id":        b4_id,
        "agreed_amount": 1800.0,
        "status":        "active",
        "created_at":    (now - timedelta(days=3)).isoformat()
    })

    # Contract for completed project p5
    contract2_id = str(uuid.uuid4())
    contracts_col.insert_one({
        "contract_id":   contract2_id,
        "project_id":    p5_id,
        "client_id":     alice_id,
        "freelancer_id": charlie_id,
        "bid_id":        str(uuid.uuid4()),
        "agreed_amount": 1100.0,
        "status":        "completed",
        "created_at":    (now - timedelta(days=10)).isoformat()
    })
    print("✅ Inserted 2 contracts.")

    # ---- PAYMENT (escrow for active contract) ----
    payments_col.insert_one({
        "payment_id":    str(uuid.uuid4()),
        "contract_id":   contract_id,
        "client_id":     bob_id,
        "freelancer_id": eve_id,
        "amount":        1800.0,
        "status":        "escrow",
        "created_at":    (now - timedelta(days=2)).isoformat()
    })

    # Released payment for completed project
    payments_col.insert_one({
        "payment_id":    str(uuid.uuid4()),
        "contract_id":   contract2_id,
        "client_id":     alice_id,
        "freelancer_id": charlie_id,
        "amount":        1100.0,
        "status":        "released",
        "created_at":    (now - timedelta(days=5)).isoformat(),
        "released_at":   (now - timedelta(days=1)).isoformat()
    })
    print("✅ Inserted 2 payments.")

    # ---- MESSAGES ----
    messages_col.insert_many([
        {
            "message_id":  str(uuid.uuid4()),
            "sender_id":   alice_id,
            "receiver_id": charlie_id,
            "content":     "Hi Charlie! I saw your portfolio and I'm impressed. Can you tell me more about your Flask experience?",
            "timestamp":   (now - timedelta(hours=5)).isoformat()
        },
        {
            "message_id":  str(uuid.uuid4()),
            "sender_id":   charlie_id,
            "receiver_id": alice_id,
            "content":     "Hi Alice! Thanks for reaching out. I've been working with Flask for 3 years and have built multiple REST APIs with MongoDB. Would love to work on your project!",
            "timestamp":   (now - timedelta(hours=4)).isoformat()
        },
        {
            "message_id":  str(uuid.uuid4()),
            "sender_id":   alice_id,
            "receiver_id": charlie_id,
            "content":     "Great! I'll review your bid and get back to you soon.",
            "timestamp":   (now - timedelta(hours=3)).isoformat()
        },
        {
            "message_id":  str(uuid.uuid4()),
            "sender_id":   bob_id,
            "receiver_id": eve_id,
            "content":     "Eve, the dataset is ready. I'll share it with you shortly.",
            "timestamp":   (now - timedelta(hours=2)).isoformat()
        },
        {
            "message_id":  str(uuid.uuid4()),
            "sender_id":   eve_id,
            "receiver_id": bob_id,
            "content":     "Thanks Bob! I'll start the EDA right away and share a progress report by end of week.",
            "timestamp":   (now - timedelta(hours=1)).isoformat()
        }
    ])
    print("✅ Inserted 5 messages.")

    # ---- REVIEWS (for completed project) ----
    reviews_col.insert_many([
        {
            "review_id":   str(uuid.uuid4()),
            "contract_id": contract2_id,
            "reviewer_id": alice_id,
            "reviewee_id": charlie_id,
            "rating":      5.0,
            "review_text": "Charlie is an outstanding developer! Delivered ahead of schedule, wrote clean code with excellent documentation. Highly recommend!",
            "created_at":  (now - timedelta(days=1)).isoformat()
        },
        {
            "review_id":   str(uuid.uuid4()),
            "contract_id": contract2_id,
            "reviewer_id": charlie_id,
            "reviewee_id": alice_id,
            "rating":      4.8,
            "review_text": "Alice was a great client — clear requirements, prompt feedback, and professional communication throughout the project.",
            "created_at":  (now - timedelta(days=1)).isoformat()
        }
    ])
    print("✅ Inserted 2 reviews.")

    print("\n🎉 Database seeded successfully!")
    print("\n📋 TEST CREDENTIALS:")
    print("   CLIENT     → alice@test.com / password123")
    print("   CLIENT     → bob@test.com / password123")
    print("   FREELANCER → charlie@test.com / password123")
    print("   FREELANCER → diana@test.com / password123")
    print("   FREELANCER → eve@test.com / password123")


if __name__ == "__main__":
    seed()
