from pydantic import BaseModel, Field


class RatingCreate(BaseModel):
    movie_id: int
    score: int = Field(..., ge=1, le=10, description="Rating score between 1 and 10")


class RatingOut(BaseModel):
    id: int
    user_id: int
    movie_id: int
    score: int

    class Config:
        from_attributes = True
