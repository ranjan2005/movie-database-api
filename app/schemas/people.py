from typing import Optional
from pydantic import BaseModel, HttpUrl


class PersonCreate(BaseModel):
    name: str
    birth_year: Optional[int] = None
    bio: Optional[str] = None
    photo_url: Optional[str] = None


class PersonOut(BaseModel):
    id: int
    name: str
    birth_year: Optional[int] = None
    bio: Optional[str] = None
    photo_url: Optional[str] = None

    class Config:
        from_attributes = True
