from typing import Optional, List
from pydantic import BaseModel, Field


class MovieCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    release_year: int = Field(..., ge=1888)         # first film ever made: 1888
    genres: Optional[List[str]] = []
    plot_summary: Optional[str] = None
    runtime_minutes: Optional[int] = Field(None, ge=1)
    language: Optional[str] = None
    certificate: Optional[str] = Field(None, pattern="^(U|UA|A)$")


class MovieOut(BaseModel):
    id: int
    title: str
    release_year: int
    genres: Optional[List[str]] = []
    plot_summary: Optional[str] = None
    runtime_minutes: Optional[int] = None
    language: Optional[str] = None
    certificate: Optional[str] = None
    avg_rating: float = 0.0
    rating_count: int = 0

    class Config:
        from_attributes = True
