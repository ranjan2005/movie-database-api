"""
CRUD operations for Credits (Movie ↔ Person links).

Functions
---------
add_credit          — Link a person to a movie with a role
get_credits_by_movie — Get all cast & crew for a movie
"""

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException

from app.database.models import Credit, Movie, Person
from app.schemas.credits import CreditCreate


# ---------------------------------------------------------------------------
# Add Credit
# ---------------------------------------------------------------------------
def add_credit(db: Session, data: CreditCreate) -> Credit:
    """
    Link a person to a movie with a role.
    Validates that both movie and person exist before inserting.
    Raises 409 if the exact same credit (movie + person + role) already exists.
    """
    # Validate movie exists
    movie = db.query(Movie).filter(Movie.id == data.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail=f"Movie {data.movie_id} not found")

    # Validate person exists
    person = db.query(Person).filter(Person.id == data.person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail=f"Person {data.person_id} not found")

    credit = Credit(
        movie_id=data.movie_id,
        person_id=data.person_id,
        role=data.role,
        character_name=data.character_name,  # only for actors
    )
    db.add(credit)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"{person.name} already credited as {data.role} in this movie",
        )
    db.refresh(credit)
    return credit


# ---------------------------------------------------------------------------
# Get Credits by Movie
# ---------------------------------------------------------------------------
def get_credits_by_movie(db: Session, movie_id: int) -> list[dict]:
    """
    Returns all cast & crew for a movie with person details.
    """
    rows = (
        db.query(Credit, Person)
        .join(Person, Credit.person_id == Person.id)
        .filter(Credit.movie_id == movie_id)
        .all()
    )
    return [
        {
            "credit_id": credit.id,
            "person_id": person.id,
            "name": person.name,
            "role": credit.role,
            "character_name": credit.character_name,
        }
        for credit, person in rows
    ]
