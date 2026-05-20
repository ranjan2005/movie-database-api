"""
SQLAlchemy ORM Models — maps Python classes to PostgreSQL tables.
All models inherit from Base (defined in connection.py).
"""

from sqlalchemy import (
    Column, Integer, String, Text, Numeric, ForeignKey,
    DateTime, CheckConstraint, UniqueConstraint, ARRAY
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.connection import Base


# ---------------------------------------------------------------------------
# Movie
# ---------------------------------------------------------------------------
class Movie(Base):
    __tablename__ = "movies"

    id              = Column(Integer, primary_key=True, index=True)
    title           = Column(String(255), nullable=False, index=True)
    release_year    = Column(Integer, nullable=False)
    genres          = Column(ARRAY(String), default=[])   # e.g. ['Action', 'Drama']
    plot_summary    = Column(Text)
    runtime_minutes = Column(Integer)
    language        = Column(String(100))
    certificate     = Column(String(10))                  # 'U', 'UA', 'A'
    avg_rating      = Column(Numeric(4, 2), default=0.0)  # running average
    rating_count    = Column(Integer, default=0)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    credits  = relationship("Credit",  back_populates="movie", cascade="all, delete-orphan")
    ratings  = relationship("Rating",  back_populates="movie", cascade="all, delete-orphan")
    reviews  = relationship("Review",  back_populates="movie", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("certificate IN ('U', 'UA', 'A')", name="ck_movie_certificate"),
    )

    def __repr__(self):
        return f"<Movie id={self.id} title={self.title!r} year={self.release_year}>"


# ---------------------------------------------------------------------------
# Person
# ---------------------------------------------------------------------------
class Person(Base):
    __tablename__ = "people"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(255), nullable=False, index=True)
    birth_year = Column(Integer)
    bio        = Column(Text)
    photo_url  = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    credits = relationship("Credit", back_populates="person", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Person id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------------
# Credit  (Movie ↔ Person join table with role info)
# ---------------------------------------------------------------------------
class Credit(Base):
    __tablename__ = "credits"

    id             = Column(Integer, primary_key=True, index=True)
    movie_id       = Column(Integer, ForeignKey("movies.id",  ondelete="CASCADE"), nullable=False)
    person_id      = Column(Integer, ForeignKey("people.id",  ondelete="CASCADE"), nullable=False)
    role           = Column(String(50), nullable=False)   # actor / director / writer / cinematographer / music_director
    character_name = Column(String(255))                  # only relevant for actors

    # Relationships
    movie  = relationship("Movie",  back_populates="credits")
    person = relationship("Person", back_populates="credits")

    __table_args__ = (
        # Prevent the same person from being credited in the same role twice
        UniqueConstraint("movie_id", "person_id", "role", name="uq_credit_movie_person_role"),
        CheckConstraint(
            "role IN ('actor','director','writer','cinematographer','music_director')",
            name="ck_credit_role"
        ),
    )

    def __repr__(self):
        return f"<Credit movie={self.movie_id} person={self.person_id} role={self.role!r}>"


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String(100), unique=True, nullable=False, index=True)
    email      = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    ratings = relationship("Rating", back_populates="user", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User id={self.id} username={self.username!r}>"


# ---------------------------------------------------------------------------
# Rating
# ---------------------------------------------------------------------------
class Rating(Base):
    __tablename__ = "ratings"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id",  ondelete="CASCADE"), nullable=False)
    movie_id   = Column(Integer, ForeignKey("movies.id", ondelete="CASCADE"), nullable=False, index=True)
    score      = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    user  = relationship("User",  back_populates="ratings")
    movie = relationship("Movie", back_populates="ratings")

    __table_args__ = (
        # One rating per user per movie — UPDATE is allowed, INSERT duplicate is not
        UniqueConstraint("user_id", "movie_id", name="uq_rating_user_movie"),
        CheckConstraint("score >= 1 AND score <= 10", name="ck_rating_score_range"),
    )

    def __repr__(self):
        return f"<Rating user={self.user_id} movie={self.movie_id} score={self.score}>"


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------
class Review(Base):
    __tablename__ = "reviews"

    id            = Column(Integer, primary_key=True, index=True)
    user_id       = Column(Integer, ForeignKey("users.id",  ondelete="CASCADE"), nullable=False)
    movie_id      = Column(Integer, ForeignKey("movies.id", ondelete="CASCADE"), nullable=False, index=True)
    review_text   = Column(Text, nullable=False)
    helpful_votes = Column(Integer, default=0)
    created_at    = Column(DateTime(timezone=True), server_default=func.now())
    updated_at    = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    user  = relationship("User",  back_populates="reviews")
    movie = relationship("Movie", back_populates="reviews")

    __table_args__ = (
        # One review per user per movie — UPDATE is allowed, INSERT duplicate is not
        UniqueConstraint("user_id", "movie_id", name="uq_review_user_movie"),
    )

    def __repr__(self):
        return f"<Review user={self.user_id} movie={self.movie_id}>"
