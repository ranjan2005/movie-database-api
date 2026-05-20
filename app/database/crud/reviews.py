"""
CRUD operations for Reviews.

Business Rules Enforced
-----------------------
1. One review per user per movie — if exists, UPDATE it (upsert)
2. Review text cannot be empty

Functions
---------
upsert_review       — Create or update a review
get_movie_reviews   — Top N reviews sorted by helpful_votes
get_review          — Get a user's review for a movie
"""

from datetime import datetime

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.database.models import Review, Movie
from app.schemas.reviews import ReviewCreate


# ---------------------------------------------------------------------------
# Upsert Review
# ---------------------------------------------------------------------------
def upsert_review(db: Session, data: ReviewCreate, user_id: int) -> Review:
    """
    Create a new review or update an existing one (one per user per movie).

    Raises
    ------
    400 — Empty review text
    404 — Movie not found
    """
    if not data.review_text or not data.review_text.strip():
        raise HTTPException(status_code=400, detail="Review text cannot be empty")

    # Validate movie exists
    movie = db.query(Movie).filter(Movie.id == data.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail=f"Movie {data.movie_id} not found")

    # Check if review already exists for this user+movie
    existing = (
        db.query(Review)
        .filter(Review.user_id == user_id, Review.movie_id == data.movie_id)
        .first()
    )

    if existing:
        # UPDATE
        existing.review_text = data.review_text.strip()
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # INSERT
        review = Review(
            user_id=user_id,
            movie_id=data.movie_id,
            review_text=data.review_text.strip(),
        )
        db.add(review)
        db.commit()
        db.refresh(review)
        return review


# ---------------------------------------------------------------------------
# Get Movie Reviews — sorted by helpful_votes desc
# ---------------------------------------------------------------------------
def get_movie_reviews(db: Session, movie_id: int, limit: int = 5) -> list[Review]:
    """
    Get top N reviews for a movie sorted by helpful_votes descending.
    Default limit=5 for the movie detail page.
    """
    return (
        db.query(Review)
        .filter(Review.movie_id == movie_id)
        .order_by(Review.helpful_votes.desc())
        .limit(limit)
        .all()
    )


# ---------------------------------------------------------------------------
# Get a specific user's review for a movie
# ---------------------------------------------------------------------------
def get_review(db: Session, user_id: int, movie_id: int) -> Review | None:
    return (
        db.query(Review)
        .filter(Review.user_id == user_id, Review.movie_id == movie_id)
        .first()
    )


# ---------------------------------------------------------------------------
# Upvote a review (mark as helpful)
# ---------------------------------------------------------------------------
def upvote_review(db: Session, review_id: int) -> Review:
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    review.helpful_votes += 1
    db.commit()
    db.refresh(review)
    return review
