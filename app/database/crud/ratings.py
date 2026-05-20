"""
CRUD operations for Ratings.

Business Rules Enforced
-----------------------
1. Score must be 1–10 (also enforced by DB CHECK constraint)
2. Cannot rate a movie with release_year > current year
3. One rating per user per movie — if exists, UPDATE it (upsert)
4. After every insert/update, recalculate avg_rating and rating_count on the movie

Functions
---------
upsert_rating           — Create or update a rating
get_rating              — Get a user's rating for a movie
update_movie_avg_rating — Recalculate and persist avg_rating on the Movie row
"""

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.database.models import Rating, Movie
from app.schemas.ratings import RatingCreate


# ---------------------------------------------------------------------------
# Internal helper — recalculate avg_rating on movie
# ---------------------------------------------------------------------------
def _recalculate_avg(db: Session, movie_id: int) -> None:
    """
    Called after every rating insert/update.
    Queries the actual ratings table for fresh numbers and writes them back
    to movies.avg_rating and movies.rating_count.
    """
    result = (
        db.query(
            func.avg(Rating.score).label("avg"),
            func.count(Rating.id).label("cnt"),
        )
        .filter(Rating.movie_id == movie_id)
        .first()
    )

    avg = float(result.avg) if result.avg else 0.0
    cnt = result.cnt or 0

    db.query(Movie).filter(Movie.id == movie_id).update(
        {"avg_rating": round(avg, 2), "rating_count": cnt},
        synchronize_session=False,
    )
    db.commit()


# ---------------------------------------------------------------------------
# Upsert Rating
# ---------------------------------------------------------------------------
def upsert_rating(db: Session, data: RatingCreate, user_id: int) -> Rating:
    """
    Create a new rating or update an existing one (one per user per movie).

    Raises
    ------
    400 — Score out of range (1-10)
    404 — Movie not found
    400 — Movie not yet released (release_year > current year)
    """
    # Validate score range
    if not (1 <= data.score <= 10):
        raise HTTPException(status_code=400, detail="Score must be between 1 and 10")

    # Validate movie exists
    movie = db.query(Movie).filter(Movie.id == data.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail=f"Movie {data.movie_id} not found")

    # Business rule: cannot rate unreleased movies
    current_year = datetime.utcnow().year
    if movie.release_year > current_year:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot rate '{movie.title}' — it has not been released yet",
        )

    # Check if rating already exists for this user+movie
    existing = (
        db.query(Rating)
        .filter(Rating.user_id == user_id, Rating.movie_id == data.movie_id)
        .first()
    )

    if existing:
        # UPDATE existing rating
        existing.score = data.score
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        rating = existing
    else:
        # INSERT new rating
        rating = Rating(
            user_id=user_id,
            movie_id=data.movie_id,
            score=data.score,
        )
        db.add(rating)
        db.commit()
        db.refresh(rating)

    # Always recalculate the movie's running average
    _recalculate_avg(db, data.movie_id)

    return rating


# ---------------------------------------------------------------------------
# Get a user's rating for a specific movie
# ---------------------------------------------------------------------------
def get_rating(db: Session, user_id: int, movie_id: int) -> Rating | None:
    return (
        db.query(Rating)
        .filter(Rating.user_id == user_id, Rating.movie_id == movie_id)
        .first()
    )
