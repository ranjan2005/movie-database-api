# IMDB-Style Movie Database — Database Implementation Plan (FastAPI + PostgreSQL)

## Project Overview

This is a hackathon project: **IMDB-Style Movie Database REST API** built with **FastAPI (Python)** and **PostgreSQL**, containerized with Docker and deployed on a local Kubernetes (Minikube/kind) cluster.

You are responsible for the **Database Part**. This document covers everything you need to implement.

---

## What You Need to Build (Database Part)

### Your Responsibilities

| Area | What To Do |
|------|-----------|
| **Schema Design** | Design PostgreSQL tables for all entities |
| **Models** | SQLAlchemy ORM models (Python classes that map to tables) |
| **Migrations** | Alembic migration scripts to create/alter tables |
| **CRUD Layer** | Database query functions used by API endpoints |
| **DB Config** | Database connection, session management |
| **Constraints** | Enforce business rules at the DB level |

---

## Database Schema Design

### Tables You Need to Create

#### 1. `movies`
```sql
CREATE TABLE movies (
    id              SERIAL PRIMARY KEY,
    title           VARCHAR(255) NOT NULL,
    release_year    INTEGER NOT NULL,
    genres          TEXT[],              -- array of genres e.g. ['Action', 'Drama']
    plot_summary    TEXT,
    runtime_minutes INTEGER,
    language        VARCHAR(100),
    certificate     VARCHAR(10),         -- 'U', 'UA', 'A'
    avg_rating      NUMERIC(4,2) DEFAULT 0.0,  -- running average (auto-updated)
    rating_count    INTEGER DEFAULT 0,
    created_at      TIMESTAMP DEFAULT NOW()
);
```

#### 2. `people`
```sql
CREATE TABLE people (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    birth_year  INTEGER,
    bio         TEXT,
    photo_url   TEXT,
    created_at  TIMESTAMP DEFAULT NOW()
);
```

#### 3. `credits` (links People ↔ Movies)
```sql
CREATE TABLE credits (
    id             SERIAL PRIMARY KEY,
    movie_id       INTEGER REFERENCES movies(id) ON DELETE CASCADE,
    person_id      INTEGER REFERENCES people(id) ON DELETE CASCADE,
    role           VARCHAR(50) NOT NULL,   -- 'actor', 'director', 'writer', 'cinematographer', 'music_director'
    character_name VARCHAR(255),           -- only for actors
    UNIQUE(movie_id, person_id, role)      -- prevent duplicate credits
);
```

#### 4. `users`
```sql
CREATE TABLE users (
    id         SERIAL PRIMARY KEY,
    username   VARCHAR(100) UNIQUE NOT NULL,
    email      VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### 5. `ratings`
```sql
CREATE TABLE ratings (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER REFERENCES users(id) ON DELETE CASCADE,
    movie_id   INTEGER REFERENCES movies(id) ON DELETE CASCADE,
    score      INTEGER NOT NULL CHECK (score >= 1 AND score <= 10),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, movie_id)              -- one rating per user per movie
);
```

#### 6. `reviews`
```sql
CREATE TABLE reviews (
    id           SERIAL PRIMARY KEY,
    user_id      INTEGER REFERENCES users(id) ON DELETE CASCADE,
    movie_id     INTEGER REFERENCES movies(id) ON DELETE CASCADE,
    review_text  TEXT NOT NULL,
    helpful_votes INTEGER DEFAULT 0,
    created_at   TIMESTAMP DEFAULT NOW(),
    updated_at   TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, movie_id)              -- one review per user per movie
);
```

---

## ER Diagram (Relationships)

```
users ────┬──── ratings (user_id, movie_id) ────┐
          │                                       │
          └──── reviews (user_id, movie_id) ──── movies ──── credits ──── people
```

---

## File Structure You Need to Create

```
project/
├── app/
│   ├── __init__.py
│   ├── main.py                  ← (done by API team)
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py        ← YOU: DB engine + session setup
│   │   ├── models.py            ← YOU: SQLAlchemy ORM models
│   │   └── crud/
│   │       ├── __init__.py
│   │       ├── movies.py        ← YOU: movie CRUD functions
│   │       ├── people.py        ← YOU: people CRUD functions
│   │       ├── credits.py       ← YOU: credits CRUD functions
│   │       ├── ratings.py       ← YOU: ratings CRUD functions + avg update
│   │       └── reviews.py       ← YOU: reviews CRUD functions
│   └── schemas/
│       ├── __init__.py
│       └── *.py                 ← Pydantic schemas (shared with API team)
├── alembic/
│   ├── alembic.ini
│   └── versions/
│       └── 001_initial_schema.py  ← YOU: migration file
├── requirements.txt
└── docker-compose.yml           ← PostgreSQL container config
```

---

## Step-by-Step Implementation

### Step 1: Install Dependencies
```bash
pip install fastapi uvicorn sqlalchemy psycopg2-binary alembic python-dotenv
```

Add to `requirements.txt`:
```
fastapi
uvicorn
sqlalchemy
psycopg2-binary
alembic
python-dotenv
```

---

### Step 2: Database Connection (`app/database/connection.py`)
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/moviedb")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# FastAPI dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

### Step 3: ORM Models (`app/database/models.py`)
Create Python classes using SQLAlchemy that represent each table.

---

### Step 4: Alembic Migrations
```bash
alembic init alembic
alembic revision --autogenerate -m "initial schema"
alembic upgrade head    # creates all tables
```

---

### Step 5: CRUD Functions

#### Key CRUD functions you must write:

| File | Functions |
|------|-----------|
| `crud/movies.py` | `create_movie()`, `get_movie()`, `search_movies()`, `get_top_rated()`, `get_trending()` |
| `crud/people.py` | `create_person()`, `get_person()`, `get_filmography()` |
| `crud/credits.py` | `add_credit()`, `get_movie_credits()` |
| `crud/ratings.py` | `upsert_rating()`, `update_movie_avg_rating()` |
| `crud/reviews.py` | `upsert_review()`, `get_movie_reviews()` |

#### Critical Business Logic in CRUD:

**Rating Update** — When a rating is submitted/updated, recalculate `avg_rating` in the `movies` table:
```python
def update_movie_avg_rating(db, movie_id):
    result = db.query(func.avg(Rating.score), func.count(Rating.id))\
               .filter(Rating.movie_id == movie_id).first()
    db.query(Movie).filter(Movie.id == movie_id).update({
        "avg_rating": result[0],
        "rating_count": result[1]
    })
    db.commit()
```

**Reject ratings for unreleased movies:**
```python
from datetime import datetime
if movie.release_year > datetime.now().year:
    raise HTTPException(400, "Cannot rate unreleased movies")
```

**Top Rated — Bayesian Average:**
```python
# Bayesian weighted average so 12 ratings at 9.0 doesn't outrank 5000 ratings at 8.7
# Formula: (v/(v+m)) * R + (m/(v+m)) * C
# v = number of votes, m = minimum votes threshold, R = average, C = mean across all movies
```

**Trending** — Movies with most ratings in last 7 days:
```python
from datetime import datetime, timedelta
seven_days_ago = datetime.now() - timedelta(days=7)
db.query(Rating.movie_id, func.count(Rating.id))\
  .filter(Rating.created_at >= seven_days_ago)\
  .group_by(Rating.movie_id)\
  .order_by(func.count(Rating.id).desc())
```

**Six Degrees** — BFS/graph traversal through shared movies between two people.

---

### Step 6: Docker PostgreSQL Setup

In `docker-compose.yml`:
```yaml
version: '3.8'
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: moviedb
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

---

## Business Rules You Must Enforce (Constraints)

| Rule | How to Enforce |
|------|---------------|
| 1 rating per user per movie | `UNIQUE(user_id, movie_id)` in ratings table |
| 1 review per user per movie | `UNIQUE(user_id, movie_id)` in reviews table |
| Rating must be 1–10 | `CHECK (score >= 1 AND score <= 10)` constraint |
| No rating for unreleased movie | Logic in CRUD layer (check release_year) |
| Running avg updates on each rating | Update `avg_rating` in `movies` after each rating |
| Certificate only U/UA/A | Enum constraint or CHECK in DB |

---

## API Endpoints That Depend on Your DB Layer

| Endpoint | Your CRUD function |
|----------|--------------------|
| `POST /movies` | `crud.movies.create_movie()` |
| `POST /people` | `crud.people.create_person()` |
| `POST /credits` | `crud.credits.add_credit()` |
| `POST /movies/{id}/rate` | `crud.ratings.upsert_rating()` |
| `POST /movies/{id}/review` | `crud.reviews.upsert_review()` |
| `GET /movies/{id}` | `crud.movies.get_movie_detail()` |
| `GET /people/{id}/filmography` | `crud.people.get_filmography()` |
| `GET /movies/search` | `crud.movies.search_movies()` |
| `GET /movies/top-rated` | `crud.movies.get_top_rated()` (Bayesian avg) |
| `GET /movies/trending` | `crud.movies.get_trending()` (last 7 days) |
| `GET /people/{id}/known-for` | `crud.people.get_known_for()` (top 4 movies) |
| `GET /six-degrees` | Graph BFS through credits |

---

## Summary: Your TODO List

- [ ] Create `app/database/connection.py` — engine, session, `get_db()`
- [ ] Create `app/database/models.py` — all 6 SQLAlchemy ORM models
- [ ] Setup Alembic and write migration
- [ ] Create `crud/movies.py` — create, get, search, top-rated, trending
- [ ] Create `crud/people.py` — create, get, filmography, known-for
- [ ] Create `crud/credits.py` — add credit, get by movie
- [ ] Create `crud/ratings.py` — upsert rating + update avg_rating
- [ ] Create `crud/reviews.py` — upsert review, get top 5 by helpful votes
- [ ] Setup `docker-compose.yml` for PostgreSQL
- [ ] Test each CRUD function works with actual DB

