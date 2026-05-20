"""
main.py — FastAPI application entry point.

The API team will add routers here. The database team's job
is complete when all imports below work and /health returns 200.
"""

from fastapi import FastAPI
from app.database.connection import engine
from app.database import models

# Create all tables (for development without Alembic)
# In production, use: alembic upgrade head
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="IMDB-Style Movie Database API",
    description="Movie information platform with ratings, reviews, and rankings",
    version="1.0.0",
)


@app.get("/health", tags=["Health"])
def health_check():
    """Verify the API and database connection are up."""
    return {"status": "ok"}


# ─── Routers (API team will add these) ────────────────────────────────────────
# from app.routers import movies, people, credits, ratings, reviews
# app.include_router(movies.router,  prefix="/movies",  tags=["Movies"])
# app.include_router(people.router,  prefix="/people",  tags=["People"])
# app.include_router(credits.router, prefix="/credits", tags=["Credits"])
# app.include_router(ratings.router, prefix="/ratings", tags=["Ratings"])
# app.include_router(reviews.router, prefix="/reviews", tags=["Reviews"])
