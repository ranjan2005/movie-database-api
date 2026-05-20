"""
CRUD operations for Movies.

Functions
---------
create_movie        — Insert a new movie record
get_movie           — Fetch a single movie by ID (raises 404 if missing)
get_movie_detail    — Full info: movie + cast/crew grouped by role + rating distribution + top 5 reviews
search_movies       — Partial title match with optional filters
get_top_rated       — Top 50 by Bayesian weighted average (min 10 ratings)
get_trending        — Most-rated movies in the last 7 days
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.database.models import Movie, Rating, Review, Credit, Person
from app.schemas.movies import MovieCreate


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
def create_movie(db: Session, data: MovieCreate) -> Movie:
    movie = Movie(
        title=data.title,
        release_year=data.release_year,
        genres=data.genres or [],
        plot_summary=data.plot_summary,
        runtime_minutes=data.runtime_minutes,
        language=data.language,
        certificate=data.certificate,
    )
    db.add(movie)
    db.commit()
    db.refresh(movie)
    return movie


# ---------------------------------------------------------------------------
# Read — single
# ---------------------------------------------------------------------------
def get_movie(db: Session, movie_id: int) -> Movie:
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail=f"Movie {movie_id} not found")
    return movie


# ---------------------------------------------------------------------------
# Read — full detail page
# ---------------------------------------------------------------------------
def get_movie_detail(db: Session, movie_id: int) -> dict:
    """
    Returns everything needed for the movie detail page:
    - Basic movie info
    - Cast & crew grouped by role
    - Average rating + rating distribution (count of 1s, 2s … 10s)
    - Top 5 reviews sorted by helpful_votes desc
    """
    movie = get_movie(db, movie_id)

    # --- Cast & crew grouped by role ---
    credit_rows = (
        db.query(Credit, Person)
        .join(Person, Credit.person_id == Person.id)
        .filter(Credit.movie_id == movie_id)
        .all()
    )
    cast_crew: dict[str, list] = {}
    for credit, person in credit_rows:
        role = credit.role
        if role not in cast_crew:
            cast_crew[role] = []
        entry = {"person_id": person.id, "name": person.name}
        if credit.character_name:
            entry["character_name"] = credit.character_name
        cast_crew[role].append(entry)

    # --- Rating distribution (count of each score 1-10) ---
    dist_rows = (
        db.query(Rating.score, func.count(Rating.id).label("cnt"))
        .filter(Rating.movie_id == movie_id)
        .group_by(Rating.score)
        .all()
    )
    rating_distribution = {score: 0 for score in range(1, 11)}
    for score, cnt in dist_rows:
        rating_distribution[score] = cnt

    # --- Top 5 reviews by helpful votes ---
    top_reviews = (
        db.query(Review)
        .filter(Review.movie_id == movie_id)
        .order_by(Review.helpful_votes.desc())
        .limit(5)
        .all()
    )

    return {
        "movie": movie,
        "cast_crew": cast_crew,
        "rating_distribution": rating_distribution,
        "top_reviews": top_reviews,
    }


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
def search_movies(
    db: Session,
    title: Optional[str] = None,
    genre: Optional[str] = None,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    min_rating: Optional[float] = None,
    certificate: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Movie]:
    """
    Search movies by:
    - title   : partial, case-insensitive match (ILIKE)
    - genre   : must be in the genres array
    - year_min / year_max : release year range
    - min_rating : minimum avg_rating
    - certificate : 'U', 'UA', or 'A'
    """
    q = db.query(Movie)

    if title:
        q = q.filter(Movie.title.ilike(f"%{title}%"))
    if genre:
        q = q.filter(Movie.genres.any(genre))
    if year_min:
        q = q.filter(Movie.release_year >= year_min)
    if year_max:
        q = q.filter(Movie.release_year <= year_max)
    if min_rating:
        q = q.filter(Movie.avg_rating >= min_rating)
    if certificate:
        q = q.filter(Movie.certificate == certificate)

    return q.order_by(Movie.avg_rating.desc()).offset(skip).limit(limit).all()


# ---------------------------------------------------------------------------
# Top Rated — Bayesian Weighted Average
# ---------------------------------------------------------------------------
def get_top_rated(db: Session, limit: int = 50) -> list[dict]:
    """
    Top 50 movies using Bayesian weighted average formula:
        score = (v / (v + m)) * R + (m / (v + m)) * C
    where:
        v = number of votes for the movie
        m = minimum votes required (10)
        R = average rating for the movie
        C = mean rating across ALL movies
    This prevents a movie with 12 ratings at 9.0 outranking
    one with 5000 ratings at 8.7.
    """
    MIN_VOTES = 10

    # Global mean rating across all movies that have at least MIN_VOTES
    global_mean_row = (
        db.query(func.avg(Movie.avg_rating))
        .filter(Movie.rating_count >= MIN_VOTES)
        .scalar()
    )
    C = float(global_mean_row or 0)

    # Fetch all movies with enough votes
    movies = (
        db.query(Movie)
        .filter(Movie.rating_count >= MIN_VOTES)
        .all()
    )

    results = []
    for movie in movies:
        v = movie.rating_count
        R = float(movie.avg_rating or 0)
        m = MIN_VOTES
        bayesian_score = (v / (v + m)) * R + (m / (v + m)) * C
        results.append({"movie": movie, "bayesian_score": round(bayesian_score, 4)})

    results.sort(key=lambda x: x["bayesian_score"], reverse=True)
    return results[:limit]


# ---------------------------------------------------------------------------
# Trending — most ratings in the last 7 days
# ---------------------------------------------------------------------------
def get_trending(db: Session, limit: int = 20) -> list[dict]:
    """
    Movies with the most NEW ratings in the last 7 days.
    Returns list of dicts: { movie, recent_rating_count }
    """
    seven_days_ago = datetime.utcnow() - timedelta(days=7)

    rows = (
        db.query(Rating.movie_id, func.count(Rating.id).label("recent_count"))
        .filter(Rating.created_at >= seven_days_ago)
        .group_by(Rating.movie_id)
        .order_by(func.count(Rating.id).desc())
        .limit(limit)
        .all()
    )

    results = []
    for movie_id, recent_count in rows:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if movie:
            results.append({"movie": movie, "recent_rating_count": recent_count})

    return results
