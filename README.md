# 🚀 FreelanceHub — Full-Stack Freelance Marketplace (v2.0)

> A production-grade, two-sided freelance marketplace with advanced infrastructure:
> **Redis caching · Elasticsearch · Load balancing · Message queues · DB sharding · CDN · Separate messaging service**

---

## 📌 Table of Contents

1. [Project Overview](#-project-overview)
2. [Architecture Diagram](#-architecture-diagram)
3. [Tech Stack](#-tech-stack)
4. [Languages Used](#-languages-used)
5. [Infrastructure Features](#-infrastructure-features)
6. [Features (Application)](#-features-application)
7. [User Roles](#-user-roles)
8. [Project Structure](#-project-structure)
9. [Database — MongoDB Collections & Sharding](#-database--mongodb-collections--sharding)
10. [API Endpoints](#-api-endpoints)
11. [Project Lifecycle Flow](#-project-lifecycle-flow)
12. [Security Implementation](#-security-implementation)
13. [Frontend Pages](#-frontend-pages)
14. [How to Run (Development)](#-how-to-run-development)
15. [How to Run (Production / Scaled)](#-how-to-run-production--scaled)
16. [Demo Credentials](#-demo-credentials)
17. [Environment Variables](#-environment-variables)

---

## 🧭 Project Overview

**FreelanceHub** is a fully functional freelance marketplace built as a comprehensive full-stack project demonstrating both application logic and production-level infrastructure design. It is a two-sided platform where:

- **Clients** post projects, review bids, hire freelancers, manage mock escrow payments, and leave reviews.
- **Freelancers** browse and search projects, submit bids, communicate, receive payments, and get reviewed.

**v2.0 adds production-scale infrastructure:**
- ⚡ Redis caching for fast repeated reads (cache-aside pattern)
- 🔍 Elasticsearch for full-text, relevance-scored project discovery
- ⚖️ Nginx load balancer distributing traffic across Flask workers
- 📬 Celery + Redis async task queue for notifications
- 🗄️ MongoDB sharding strategy for horizontal DB scaling
- 📁 CDN server (Nginx) for static assets with 30-day cache headers
- 💬 Separate messaging microservice scaled independently

---

## 🏗️ Architecture Diagram

```
                        ┌─────────────────────────────────────────────┐
                        │              CLIENT (Browser)                │
                        │         http://localhost:3000                │
                        └────────────────────┬────────────────────────┘
                                             │
                        ┌────────────────────▼────────────────────────┐
                        │            NGINX (Port 80)                   │
                        │   Load Balancer + Static File Server         │
                        │   infrastructure/nginx.conf                  │
                        └──────┬──────────────────┬────────────────────┘
                               │ /api/*            │ /api/messages/*
               ┌───────────────▼──────┐  ┌────────▼──────────────────┐
               │   Flask Backend Pool  │  │  Messaging Microservice    │
               │   Port 5001/5002/5003 │  │  Port 5010/5011            │
               │   (Gunicorn workers)  │  │  messaging_service/app.py  │
               └──────┬───────────────┘  └────────┬──────────────────┘
                      │                            │
      ┌───────────────┼────────────────────────────┤
      │               │                            │
┌─────▼─────┐  ┌──────▼──────┐  ┌─────────────────▼──────┐
│   Redis    │  │  Elasticsearch│  │    MongoDB (Sharded)    │
│  Port 6379 │  │  Port 9200   │  │    Port 27017           │
│  • Cache   │  │  • Project   │  │  7 sharded collections  │
│  • Celery  │  │    index     │  └────────────────────────┘
│    broker  │  └──────────────┘
└─────┬──────┘
      │
┌─────▼──────────────┐         ┌──────────────────────────┐
│  Celery Workers     │         │  Nginx CDN (Port 8080)    │
│  Async Notifications│         │  infrastructure/          │
│  (bid, hire, pay,   │         │  cdn_nginx.conf           │
│   review events)   │         │  Serves: images, files    │
└────────────────────┘         └──────────────────────────┘
```

---

## 🛠️ Tech Stack

### Backend Core
| Tool | Version | Purpose |
|---|---|---|
| **Python** | 3.8+ | Core backend language |
| **Flask** | 3.0.3 | REST API framework (MVC architecture) |
| **Flask-CORS** | 4.0.1 | Cross-origin resource sharing |
| **PyMongo** | 4.7.2 | MongoDB driver |
| **PyJWT** | 2.8.0 | JWT token generation and verification |
| **bcrypt** | 4.1.3 | Password hashing |
| **python-dotenv** | 1.0.1 | Environment variable management |
| **Werkzeug** | 3.1.3 | File upload utilities |

### Infrastructure / Scaling
| Tool | Version | Purpose |
|---|---|---|
| **Redis** | 5.0.4 (client) | Cache storage + Celery message broker |
| **Celery** | 5.3.6 | Async task queue for notifications |
| **Elasticsearch** | 8.13.0 (client) | Full-text project search indexing |
| **Nginx** | (system) | Load balancer + CDN static file server |
| **Gunicorn** | 22.0.0 | Production WSGI server (multi-worker) |

### Database
| Tool | Purpose |
|---|---|
| **MongoDB** | Primary NoSQL database (7 collections, sharding-ready) |

### Frontend
| Tool | Purpose |
|---|---|
| **HTML5** | Page structure |
| **CSS3 (Vanilla)** | Dark glassmorphism design system |
| **JavaScript (ES6+)** | All interactivity + API calls |
| **Google Fonts (Inter)** | Typography |
| **Fetch API** | HTTP requests to backend |

---

## 💻 Languages Used

| Language | Location | Purpose |
|---|---|---|
| **Python** | `backend/`, `messaging_service/` | All server-side logic, infrastructure modules |
| **JavaScript** | `frontend/js/`, `infrastructure/mongo_shard.js` | Frontend logic + MongoDB sharding script |
| **HTML** | `frontend/pages/`, `frontend/index.html` | Page structure and layout |
| **CSS** | `frontend/css/style.css` | Design system, animations, responsiveness |
| **Nginx Config** | `infrastructure/nginx.conf`, `cdn_nginx.conf` | Load balancer + CDN server configuration |
| **JSON** | API bodies | Data exchange format |
| **Markdown** | `README.md` | Documentation |

---

## 🏭 Infrastructure Features

### 1. 🔴 Redis Caching (`backend/cache/redis_cache.py`)

**Pattern:** Cache-aside (lazy loading)

| Cache Key | TTL | What's Cached |
|---|---|---|
| `project:<id>` | 5 min | Individual project detail |
| `projects:list:<params>` | 2 min | Project search results (per query) |
| `user:<id>` | 10 min | User profile |

**Flow:**
```
GET /api/projects/:id
  → Check Redis → HIT: return cached data (⚡ fast)
  → MISS: query MongoDB → store in Redis → return
```

**Invalidation:**
- Any write on a project (create/update/delete) clears both `project:<id>` and all `projects:list:*` keys
- **Graceful fallback**: if Redis is down, all requests go directly to MongoDB — app continues working

---

### 2. 🔍 Elasticsearch (`backend/search/es_client.py`)

**Index:** `projects`

**Fields indexed:**
- `title` — full-text, English analyzer, 3× relevance boost
- `description` — full-text, English analyzer
- `category`, `status` — keyword (exact filter)
- `budget` — float (range filter)
- `created_at` — date (sort)

**Search flow:**
```
GET /api/projects?q=react&category=Web Development&min_budget=50000
  → Try Elasticsearch (multi_match + fuzzy + filters)
  → ES unavailable → fall back to MongoDB regex
  → Cache result in Redis
```

**Auto-sync:** Projects are indexed/updated/deleted in ES on every write operation.

---

### 3. ⚖️ Nginx Load Balancer (`infrastructure/nginx.conf`)

- **Algorithm:** `least_conn` — routes to the server with fewest active connections
- **Backend pool:** `5001, 5002, 5003` (Flask/Gunicorn workers)
- **Messaging pool:** `5010, 5011` (separate messaging service)
- **Features:**
  - Rate limiting: 30 req/s general, 5 req/s on auth endpoints
  - Gzip compression on all responses
  - Keepalive connections to backend
  - Static frontend files served directly by Nginx (faster than Flask)
  - Health check routing bypasses rate limiting

---

### 4. 📬 Celery Message Queue (`backend/tasks/notifications.py`)

**Broker:** Redis (`redis://localhost:6379/0`)

**Tasks (async):**
| Task | Trigger | Notifies |
|---|---|---|
| `notify_bid_submitted` | Freelancer submits a bid | Client (new bid arrived) |
| `notify_freelancer_hired` | Client hires | Hired freelancer |
| `notify_payment_deposited` | Client deposits escrow | Freelancer (can start work) |
| `notify_payment_released` | Client releases payment | Freelancer (payment sent) |
| `notify_review_posted` | Review submitted | Reviewee |

**Benefits:**
- API responds instantly — notification is sent in background
- 3 automatic retries on failure (30s countdown)
- Notifications persisted to MongoDB `notifications` collection
- **Graceful fallback:** if Celery/Redis is unavailable, notifications are processed synchronously in-request

**To run worker:**
```bash
cd backend
source venv/bin/activate
celery -A tasks.notifications worker --loglevel=info
```

---

### 5. 🗄️ MongoDB Sharding (`infrastructure/mongo_shard.js`)

| Collection | Shard Key | Strategy | Reason |
|---|---|---|---|
| `users` | `user_id` | Hashed | Even distribution, prevent hotspots |
| `projects` | `project_id` | Hashed | Even distribution |
| `bids` | `project_id` | Range | Co-locate bids with parent project |
| `messages` | `sender_id` | Hashed | Max write distribution (high traffic) |
| `contracts` | `client_id` | Hashed | Even distribution |
| `payments` | `contract_id` | Hashed | Even distribution |
| `reviews` | `reviewee_id` | Hashed | Even distribution |

**Why hashed?** UUIDs are random — hashed sharding ensures perfectly even distribution across shards.

**Why range for bids?** Bids are always queried by `project_id` — range sharding co-locates all bids for one project on the same shard, reducing cross-shard queries.

---

### 6. 📁 CDN for Static Assets (`infrastructure/cdn_nginx.conf`)

- Runs on port **8080**
- Serves: profile images, project attachments, frontend CSS/JS
- **Cache headers:** Images cached for **30 days** in browser
- **CORS headers:** All origins allowed for asset loading
- **Gzip:** Enabled for CSS and JavaScript
- In production: swap `CDN_BASE_URL` to AWS CloudFront / Cloudflare URL

**Upload endpoint:** `POST /api/upload` — saves to `backend/static/uploads/` and returns CDN URL.

---

### 7. 💬 Standalone Messaging Service (`messaging_service/`)

A completely **separate Flask application** for messaging:

| Detail | Value |
|---|---|
| Port | `5010` (configurable via `MSG_PORT`) |
| File | `messaging_service/app.py` |
| Auth | Same JWT secret as main backend |
| DB | Direct MongoDB connection (own connection pool) |
| Endpoints | `/send`, `/conversation/<id>`, `/conversations`, `/health` |

**Scale independently:**
```bash
# Run 2 messaging workers behind Nginx
gunicorn -w 4 -b 0.0.0.0:5010 app:app
gunicorn -w 4 -b 0.0.0.0:5011 app:app
```

---

## ✅ Features (Application)

- **Authentication**: JWT + bcrypt, 7-day tokens, role-based access
- **Projects**: CRUD, search/filter/sort, status lifecycle
- **Bidding**: Submit, shortlist, accept/reject, duplicate prevention
- **Hiring**: Contract creation, atomic status transitions
- **Messaging**: Direct messages, conversation threads, separate microservice
- **Payments**: Mock escrow deposit → release flow
- **Reviews**: Post-completion ratings, auto-calculated averages
- **Notifications**: Async events for all major actions (via Celery)
- **File Upload**: CDN-backed profile images and attachments
- **Dashboard**: Role-aware stats, contracts, payment modal

---

## 👤 User Roles

| Permission | Client | Freelancer |
|---|---|---|
| Post / edit / delete project | ✅ | ❌ |
| View bids on own project | ✅ | ❌ |
| Hire freelancer | ✅ | ❌ |
| Deposit / release escrow | ✅ | ❌ |
| Submit bids | ❌ | ✅ |
| Browse & search projects | ✅ | ✅ |
| Send messages | ✅ | ✅ |
| Leave reviews | ✅ | ✅ |
| Upload files | ✅ | ✅ |

---

## 📁 Project Structure

```
freelancer/
│
├── README.md
│
├── backend/                          ← Main Flask REST API
│   ├── app.py                        ← App factory + CDN upload + notifications
│   ├── seed.py                       ← Database seeder
│   ├── requirements.txt              ← All Python dependencies
│   ├── .env                          ← Environment variables
│   │
│   ├── cache/
│   │   └── redis_cache.py            ← Redis cache-aside layer (projects + profiles)
│   │
│   ├── search/
│   │   └── es_client.py              ← Elasticsearch client (index, search, delete)
│   │
│   ├── tasks/
│   │   └── notifications.py          ← Celery async notification tasks
│   │
│   ├── config/db.py                  ← MongoDB connection, all collections
│   ├── middleware/auth.py            ← JWT + role decorators
│   ├── models/schemas.py             ← Input validation
│   │
│   ├── controllers/                  ← Business logic (7 controllers)
│   │   ├── auth_controller.py
│   │   ├── project_controller.py     ← Now uses Redis cache + Elasticsearch
│   │   ├── bid_controller.py         ← Now fires async notification
│   │   ├── hire_controller.py        ← Now fires async notification
│   │   ├── message_controller.py
│   │   ├── payment_controller.py     ← Now fires async notifications
│   │   └── review_controller.py
│   │
│   ├── routes/                       ← Flask Blueprints (7 route files)
│   ├── static/uploads/               ← CDN-served uploaded files
│   └── venv/                         ← Python virtual environment
│
├── messaging_service/                ← Standalone messaging microservice
│   ├── app.py                        ← Independent Flask app (port 5010)
│   ├── requirements.txt
│   └── .env
│
├── infrastructure/
│   ├── nginx.conf                    ← Nginx load balancer config
│   ├── cdn_nginx.conf                ← Nginx CDN config for static assets
│   └── mongo_shard.js                ← MongoDB sharding setup script
│
└── frontend/                         ← Vanilla HTML/CSS/JS
    ├── index.html
    ├── css/style.css
    ├── js/api.js, utils.js
    └── pages/ (7 HTML pages)
```

---

## 🗄️ Database — MongoDB Collections & Sharding

Database: `freelancehub` | 8 collections (7 + notifications)

| Collection | Shard Key | Documents |
|---|---|---|
| `users` | `user_id` (hashed) | Clients + freelancers |
| `projects` | `project_id` (hashed) | All marketplace projects |
| `bids` | `project_id` (range) | Freelancer bids |
| `contracts` | `client_id` (hashed) | Hire agreements |
| `payments` | `contract_id` (hashed) | Escrow transactions |
| `messages` | `sender_id` (hashed) | Direct messages |
| `reviews` | `reviewee_id` (hashed) | Post-completion ratings |
| `notifications` | `user_id` | Async notification records |

---

## 📡 API Endpoints

Base URL: `http://localhost:5001/api`

### Auth
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/register` | ❌ | Register new user |
| POST | `/login` | ❌ | Login, returns JWT |

### Projects (with caching + ES)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/projects` | Client | Create project (indexes to ES, clears cache) |
| GET | `/projects` | ❌ | Search (ES → MongoDB fallback, Redis cached) |
| GET | `/projects/mine` | Client | My projects |
| GET | `/projects/<id>` | ❌ | Detail (Redis cached, 5 min TTL) |
| PUT | `/projects/<id>` | Client | Update (re-indexes ES, clears cache) |
| DELETE | `/projects/<id>` | Client | Delete (removes from ES, clears cache) |

### Bids (with async notifications)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/bids` | Freelancer | Submit bid (fires notify_bid_submitted) |
| GET | `/projects/<id>/bids` | Client | View bids |
| PUT | `/bids/<id>/shortlist` | Client | Shortlist bid |

### Hiring & Contracts (with async notifications)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/hire` | Client | Hire (fires notify_freelancer_hired) |
| GET | `/contracts` | Any | My contracts |
| GET | `/contracts/<id>` | Involved | Contract detail |

### Messages (via Messaging Service on port 5010)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/send` | Any | Send message |
| GET | `/conversation/<id>` | Any | Thread with user |
| GET | `/conversations` | Any | All threads |

### Payments (with async notifications)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/payment/deposit` | Client | Deposit escrow (fires notify_payment_deposited) |
| POST | `/payment/release` | Client | Release payment (fires notify_payment_released) |
| GET | `/payments` | Any | My payment history |

### Reviews
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/reviews` | Any | Submit review |
| GET | `/reviews/<user_id>` | ❌ | User's reviews |

### Other
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/upload` | Any | Upload file → CDN URL |
| GET | `/notifications` | Any | My notifications (marks read) |
| GET | `/health` | ❌ | Service status (Redis, ES, version) |

---

## 🔄 Project Lifecycle Flow

```
1. CLIENT registers → logs in → JWT token issued

2. CLIENT posts project
   ├── Saved to MongoDB
   ├── Indexed in Elasticsearch
   └── Redis list cache invalidated

3. FREELANCER searches projects
   ├── Elasticsearch query (full-text + filters)
   ├── Results cached in Redis (2 min)
   └── Falls back to MongoDB if ES unavailable

4. FREELANCER submits bid
   └── Async: Celery notifies CLIENT

5. CLIENT reviews bids → shortlists → hires one
   └── Async: Celery notifies hired FREELANCER

6. CLIENT deposits escrow payment
   └── Async: Celery notifies FREELANCER to start work

7. CLIENT & FREELANCER message each other
   └── Handled by messaging_service (port 5010)

8. FREELANCER completes work → CLIENT releases payment
   ├── Project → completed, Contract → completed
   └── Async: Celery notifies FREELANCER (payment sent)

9. Both leave reviews → ratings auto-recalculated
```

---

## 🔐 Security Implementation

| Measure | Implementation |
|---|---|
| Password hashing | bcrypt with random salt |
| JWT auth | PyJWT, 7-day expiry, HS256 |
| Role-based access | `@role_required` decorator |
| Ownership checks | Project/contract owner verified |
| Duplicate prevention | Bids, deposits, reviews all checked |
| Input validation | `models/schemas.py` validates all inputs |
| Rate limiting | Nginx: 30 req/s API, 5 req/s auth |
| File type validation | Allowlist: png, jpg, jpeg, gif, pdf, docx |
| Max upload size | 16 MB per file |

---

## 🖥️ Frontend Pages

| Page | URL | Features |
|---|---|---|
| Landing | `/index.html` | Hero, feature showcase, demo credentials |
| Login | `/pages/login.html` | Tabbed login+register, quick demo fill |
| Dashboard | `/pages/dashboard.html` | Role-aware stats, contracts, payment modal |
| Browse Projects | `/pages/projects.html` | ES-powered search, filters, bid modal |
| Project Detail | `/pages/project-detail.html` | Full info, bid form, hire + shortlist |
| Post Project | `/pages/post-project.html` | Create form, my projects list |
| Messages | `/pages/messages.html` | Conversation list, chat (3s polling) |
| Profile | `/pages/profile.html` | User info, reviews, star rating, payments |

---

## ▶️ How to Run (Development)

### Prerequisites
- Python 3.8+
- MongoDB running locally (`mongod`)
- A modern browser

### Start Backend
```bash
cd backend
source venv/bin/activate
pip install -r requirements.txt
python seed.py        # Reset + seed database
python app.py         # → http://localhost:5001
```

### Start Frontend
```bash
cd frontend
python3 -m http.server 3000
# → http://localhost:3000
```

### (Optional) Start Messaging Microservice
```bash
cd messaging_service
pip install -r requirements.txt
python app.py         # → http://localhost:5010
```

### (Optional) Start Celery Worker
```bash
cd backend
source venv/bin/activate
celery -A tasks.notifications worker --loglevel=info
```

---

## 🚀 How to Run (Production / Scaled)

### 1. Start Multiple Flask Workers (Gunicorn)
```bash
cd backend
source venv/bin/activate

# Worker 1
gunicorn -w 4 -b 0.0.0.0:5001 "app:create_app()" &

# Worker 2
gunicorn -w 4 -b 0.0.0.0:5002 "app:create_app()" &

# Worker 3
gunicorn -w 4 -b 0.0.0.0:5003 "app:create_app()" &
```

### 2. Start Multiple Messaging Workers
```bash
cd messaging_service
gunicorn -w 4 -b 0.0.0.0:5010 app:app &
gunicorn -w 4 -b 0.0.0.0:5011 app:app &
```

### 3. Start Nginx Load Balancer
```bash
sudo nginx -c /path/to/freelancer/infrastructure/nginx.conf
```

### 4. Start Nginx CDN
```bash
nginx -c /path/to/freelancer/infrastructure/cdn_nginx.conf
```

### 5. Start Celery Workers
```bash
cd backend
source venv/bin/activate
celery -A tasks.notifications worker --loglevel=info --concurrency=4
```

### 6. Shard MongoDB (one-time setup)
```bash
# Connect to your mongos router
mongosh --host mongos:27017 infrastructure/mongo_shard.js
```

---

## 🔑 Demo Credentials

Password for all: **`password123`**

| Role | Name | Email |
|---|---|---|
| 👔 Client | Alice Johnson | alice@test.com |
| 👔 Client | Bob Smith | bob@test.com |
| 💻 Freelancer | Charlie Dev | charlie@test.com |
| 💻 Freelancer | Diana Design | diana@test.com |
| 💻 Freelancer | Eve Analytics | eve@test.com |

---

## ⚙️ Environment Variables

### `backend/.env`
```env
MONGO_URI=mongodb://localhost:27017
DB_NAME=freelancehub
JWT_SECRET=freelancehub_super_secret_jwt_key_2025
PORT=5001
REDIS_URL=redis://localhost:6379/0
ES_HOST=http://localhost:9200
CDN_BASE_URL=http://localhost:5001/static
UPLOAD_FOLDER=static/uploads
```

### `messaging_service/.env`
```env
MONGO_URI=mongodb://localhost:27017
DB_NAME=freelancehub
JWT_SECRET=freelancehub_super_secret_jwt_key_2025
MSG_PORT=5010
```

---

## 📦 All Dependencies

### Backend (`backend/requirements.txt`)
```
flask==3.0.3           Web framework
flask-cors==4.0.1      Cross-origin resource sharing
pymongo==4.7.2         MongoDB driver
python-dotenv==1.0.1   Environment variables
bcrypt==4.1.3          Password hashing
PyJWT==2.8.0           JWT tokens
redis==5.0.4           Redis client (cache + Celery broker)
celery==5.3.6          Async task queue
elasticsearch==8.13.0  Elasticsearch client
Werkzeug==3.1.3        File upload handling
```

### Messaging Service (`messaging_service/requirements.txt`)
```
flask==3.0.3           Web framework
flask-cors==4.0.1      CORS
pymongo==4.7.2         MongoDB driver
PyJWT==2.8.0           JWT verification
python-dotenv==1.0.1   Environment variables
gunicorn==22.0.0       Production WSGI server
```

---

## 🎨 Design System

Dark glassmorphism UI built entirely in vanilla CSS:
- **Colors**: Deep navy backgrounds, purple accents (`#6c63ff`), glass cards with `rgba` transparency
- **Typography**: Google Fonts Inter (300–800 weight)
- **Components**: Cards, modals, badges, toast notifications, skeleton loaders, star ratings
- **Currency**: Indian Rupees ₹ with `en-IN` locale formatting
- **Responsive**: CSS Grid `auto-fill` + media queries

---

*FreelanceHub v2.0 — Built with Flask · MongoDB · Redis · Elasticsearch · Celery · Nginx · Vanilla JS*
