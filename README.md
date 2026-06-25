# 🚀 SnapURL

> Production-ready URL Shortener built with **Flask, PostgreSQL, Redis, Celery, SQLAlchemy and Docker**.

---

## Overview

SnapURL is a backend URL shortening service designed to demonstrate modern backend engineering concepts including:

- Flask Application Factory
- PostgreSQL persistence
- Redis Cache-Aside pattern
- Celery background processing
- URL expiry
- Rate limiting
- Docker Compose
- REST API design

The application creates short URLs, redirects users efficiently using Redis caching, and records analytics asynchronously using Celery.

---

# Features

- ✅ Base62 URL shortening
- ✅ PostgreSQL database
- ✅ Redis caching
- ✅ Cache-Aside Pattern
- ✅ Celery background jobs
- ✅ URL Expiry
- ✅ Rate Limiting
- ✅ Health Check API
- ✅ Docker Compose
- ✅ SQLAlchemy ORM

---

# Architecture

```text
                Client
                   │
                   ▼
             Flask Application
          ┌────────┴────────┐
          ▼                 ▼
      Redis Cache      PostgreSQL
          │                 │
          └────────┬────────┘
                   ▼
             Celery Worker
                   │
                   ▼
             Click Analytics
```

---

# Request Flow

## Create URL

Client
↓
Validate URL
↓
Save to PostgreSQL
↓
Generate Base62 Code
↓
Store in Redis
↓
Return Short URL

## Redirect

Client
↓
Redis Cache
↓
Cache Hit?
↓
Yes → Redirect
↓
No
↓
PostgreSQL
↓
Update Redis
↓
Celery Analytics
↓
Redirect

---

# Tech Stack

| Component       | Technology     |
| --------------- | -------------- |
| Backend         | Flask          |
| Language        | Python         |
| Database        | PostgreSQL     |
| ORM             | SQLAlchemy     |
| Cache           | Redis          |
| Async           | Celery         |
| Containers      | Docker Compose |
| Version Control | Git & GitHub   |

---

# Project Structure

```text
snapurl/
│
├── app/
│   ├── __init__.py
│   ├── cache.py
│   ├── models.py
│   ├── routes.py
│   ├── tasks.py
│   └── utils.py
│
├── docker-compose.yml
├── requirements.txt
├── run.py
├── DECISIONS.md
├── README.md
└── .gitignore
```

---

# API

## Health Check

GET /health

Returns application, database and cache status.

---

## Create Short URL

POST /shorten

Request

```json
{
  "long_url": "https://example.com"
}
```

Response

```json
{
  "code": "abc123",
  "short_url": "http://localhost:5000/abc123"
}
```

---

## Redirect

GET /<code>

Returns HTTP 301 redirect.

---

## Analytics

GET /analytics/<code>

Returns click count and metadata.

---

# Installation (Windows)

```powershell
git clone https://github.com/rawoolshital-91/snapurl.git

cd snapurl

python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt

docker-compose up -d

flask run
```

Start Celery

```powershell
celery -A app.tasks worker --pool=solo --loglevel=info
```

---

# Docker

Services

- PostgreSQL
- Redis

Start

```powershell
docker-compose up -d
```

Stop

```powershell
docker-compose down
```

---

# Design Decisions

## Base62

Chosen because it generates compact human-friendly URLs.

## Redis

Used for Cache-Aside pattern to reduce database queries.

## Celery

Analytics are processed asynchronously so redirects remain fast.

## PostgreSQL

Acts as the source of truth.

## HTTP 301

Permanent redirects improve browser caching.

---

# Performance

| Operation    | Expected  |
| ------------ | --------- |
| Cache Hit    | <2 ms     |
| Cache Miss   | 15–20 ms  |
| URL Creation | 50–100 ms |

---

# Security

- URL validation
- Rate limiting
- Input validation
- Background processing
- Docker isolation

---

# Future Enhancements

- User Authentication
- Custom Alias
- QR Code Generation
- Dashboard
- JWT Authentication
- CI/CD Pipeline
- Kubernetes Deployment

---

# Interview Highlights

This project demonstrates:

- Flask Application Factory
- SQLAlchemy ORM
- Redis Cache-Aside Pattern
- Celery Background Tasks
- REST APIs
- Docker Compose
- Rate Limiting
- URL Expiry
- Base62 Encoding

---

# Author

**Shital Rawool**

GitHub:
https://github.com/rawoolshital-91

LinkedIn:
(https://www.linkedin.com/in/shitalrawool/)

---
