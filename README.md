# URL Shortener API

A clean, production-ready URL shortener REST API built with **FastAPI** and **PostgreSQL**.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Setup & Running Locally](#setup--running-locally)
- [API Endpoints](#api-endpoints)
- [Design Decisions](#design-decisions)
- [Example Usage](#example-usage)

---

## Features

- **Shorten** any valid HTTP/HTTPS URL to a 6-character code
- **Redirect** instantly to the original URL via the short code
- **Click tracking** — each redirect atomically increments a counter
- **URL info** endpoint — inspect metadata without triggering a redirect
- **Auto table creation** on startup (no manual SQL required)
- **Interactive API docs** via Swagger UI and ReDoc
- **Health check** endpoint for container/load-balancer probes

---

## Tech Stack

| Layer       | Technology                        |
|-------------|-----------------------------------|
| Framework   | FastAPI 0.115                     |
| Database    | PostgreSQL (via asyncpg driver)   |
| ORM         | SQLAlchemy 2.x (async)            |
| Validation  | Pydantic v2                       |
| Server      | Uvicorn (ASGI)                    |
| Config      | pydantic-settings + `.env`        |

---

## Project Structure

```
urlShortner/
├── app/
│   ├── main.py        # FastAPI app, lifespan, middleware, health check
│   ├── config.py      # Settings loaded from .env via pydantic-settings
│   ├── database.py    # Async SQLAlchemy engine, session factory, get_db dependency
│   ├── models.py      # ORM model: URL (id, short_code, original_url, click_count, created_at)
│   ├── schemas.py     # Pydantic schemas: ShortenRequest, ShortenResponse, URLInfoResponse
│   ├── crud.py        # Repository layer: create_short_url, get_url_by_short_code, increment_click_count
│   ├── utils.py       # generate_short_code() — cryptographically secure base-62 random string
│   └── routers/
│       └── urls.py    # Route handlers for /shorten, /{short_code}, /info/{short_code}
├── .env.example       # Environment variable template
├── requirements.txt   # Python dependencies
└── README.md
```

---

## Prerequisites

- **Python 3.11+**
- **PostgreSQL 14+** running locally (or via Docker)

---

## Setup & Running Locally

### 1. Clone / navigate to the project directory

```bash
cd urlShortner
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create the PostgreSQL database

Connect to PostgreSQL and run:

```sql
CREATE DATABASE urlshortener;
```

### 5. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```env
DATABASE_URL=postgresql+asyncpg://postgres:yourpassword@localhost:5432/urlshortener
BASE_URL=http://localhost:8000
```

> **Note**: `DATABASE_URL` must use the `postgresql+asyncpg://` scheme (not `postgresql://`) because the application uses the async SQLAlchemy driver.

### 6. Run the server

```bash
uvicorn app.main:app --reload
```

The server starts at **http://localhost:8000**.  
Tables are created automatically on first startup — no migration step needed.

---

## API Endpoints

### `POST /shorten`

Accepts a long URL and returns a shortened URL.

**Request body** (`application/json`):

```json
{
  "url": "https://www.example.com/some/very/long/path?query=value"
}
```

**Response** `201 Created`:

```json
{
  "short_url": "http://localhost:8000/aB3xZ1",
  "short_code": "aB3xZ1",
  "original_url": "https://www.example.com/some/very/long/path?query=value"
}
```

---

### `GET /{short_code}`

Redirects to the original URL with a `307 Temporary Redirect` and increments the click counter.

**Response** `307 Temporary Redirect`:  
`Location: https://www.example.com/some/very/long/path?query=value`

**Response** `404 Not Found` (unknown code):

```json
{
  "detail": "Short code 'unknown' not found."
}
```

---

### `GET /info/{short_code}` *(bonus)*

Returns metadata without triggering a redirect.

**Response** `200 OK`:

```json
{
  "short_code": "aB3xZ1",
  "short_url": "http://localhost:8000/aB3xZ1",
  "original_url": "https://www.example.com/some/very/long/path?query=value",
  "click_count": 42,
  "created_at": "2026-08-19T12:34:56.789Z"
}
```

---

### `GET /health`

Simple liveness probe.

**Response** `200 OK`:

```json
{ "status": "ok" }
```

---

## Interactive Docs

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Design Decisions

### Short Code Generation

- **Algorithm**: 6 random characters from a base-62 alphabet (`a-z`, `A-Z`, `0-9`).
- **Space**: 62⁶ ≈ 56 billion unique codes — ample for any realistic workload.
- **Security**: Uses Python's `secrets.choice` (cryptographically secure RNG) rather than `random`.
- **Collision handling**: Retries up to 5 times if a generated code already exists (statistically negligible).

### Redirect Status Code

`307 Temporary Redirect` is used rather than `301 Permanent Redirect` because:
- `307` preserves the HTTP method on redirect (important for POST requests).
- `307` does not allow browsers/proxies to cache the destination, which is correct since short codes could theoretically be updated in the future.

### Async Architecture

All database operations use SQLAlchemy's async engine backed by `asyncpg`. This means database I/O never blocks FastAPI's event loop, enabling high concurrency under load.

### Atomic Click Counting

The click counter is incremented using a SQL `UPDATE ... SET click_count = click_count + 1` statement rather than a read-modify-write cycle in Python. This prevents race conditions under concurrent traffic.

### Layered Architecture

```
Request → Router (HTTP concerns)
              ↓
           CRUD (database concerns)
              ↓
           Models (ORM / schema)
```

This separation keeps route handlers thin and makes the codebase easy to test — the CRUD layer can be tested independently of HTTP.

---

## Example Usage (curl)

```bash
# Shorten a URL
curl -X POST http://localhost:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://fastapi.tiangolo.com/tutorial/"}'

# Follow the redirect (note: -L follows redirects)
curl -L http://localhost:8000/aB3xZ1

# Get metadata
curl http://localhost:8000/info/aB3xZ1
```
