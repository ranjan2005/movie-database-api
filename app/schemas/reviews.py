from pydantic import BaseModel


class ReviewCreate(BaseModel):
    movie_id: int
    review_text: str


class ReviewOut(BaseModel):
    id: int
    user_id: int
    movie_id: int
    review_text: str
    helpful_votes: int = 0

    class Config:
        from_attributes = True
