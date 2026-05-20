"""
CRUD operations for People.

Functions
---------
create_person       — Insert a new person
get_person          — Fetch single person by ID
get_filmography     — All movies grouped by role (As Actor, As Director …) sorted by year
get_known_for       — Top 4 highest-rated movies the person is credited in
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.database.models import Person, Credit, Movie
from app.schemas.people import PersonCreate


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
def create_person(db: Session, data: PersonCreate) -> Person:
    person = Person(
        name=data.name,
        birth_year=data.birth_year,
        bio=data.bio,
        photo_url=data.photo_url,
    )
    db.add(person)
    db.commit()
    db.refresh(person)
    return person


# ---------------------------------------------------------------------------
# Read — single
# ---------------------------------------------------------------------------
def get_person(db: Session, person_id: int) -> Person:
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail=f"Person {person_id} not found")
    return person


# ---------------------------------------------------------------------------
# Filmography — grouped by role, sorted by year
# ---------------------------------------------------------------------------
def get_filmography(db: Session, person_id: int) -> dict:
    """
    Returns all movies the person is credited in, grouped by role.
    Example output:
    {
        "As Actor": [ {movie, character_name}, ... ],
        "As Director": [ {movie}, ... ],
    }
    Each group is sorted by release_year descending (newest first).
    """
    person = get_person(db, person_id)

    rows = (
        db.query(Credit, Movie)
        .join(Movie, Credit.movie_id == Movie.id)
        .filter(Credit.person_id == person_id)
        .order_by(Movie.release_year.desc())
        .all()
    )

    filmography: dict[str, list] = {}
    for credit, movie in rows:
        role_label = f"As {credit.role.replace('_', ' ').title()}"
        if role_label not in filmography:
            filmography[role_label] = []
        entry = {
            "movie_id": movie.id,
            "title": movie.title,
            "release_year": movie.release_year,
            "avg_rating": float(movie.avg_rating or 0),
        }
        if credit.character_name:
            entry["character_name"] = credit.character_name
        filmography[role_label].append(entry)

    return {"person": person, "filmography": filmography}


# ---------------------------------------------------------------------------
# Known For — top 4 highest-rated movies
# ---------------------------------------------------------------------------
def get_known_for(db: Session, person_id: int) -> dict:
    """
    Returns the top 4 highest-rated movies a person is credited in.
    Used for the 'Known For' section on a person's profile page.
    """
    person = get_person(db, person_id)

    rows = (
        db.query(Movie)
        .join(Credit, Credit.movie_id == Movie.id)
        .filter(Credit.person_id == person_id)
        .order_by(Movie.avg_rating.desc())
        .limit(4)
        .all()
    )

    return {
        "person": person,
        "known_for": [
            {
                "movie_id": m.id,
                "title": m.title,
                "release_year": m.release_year,
                "avg_rating": float(m.avg_rating or 0),
            }
            for m in rows
        ],
    }
