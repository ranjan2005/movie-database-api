from typing import Optional, Literal
from pydantic import BaseModel


VALID_ROLES = Literal["actor", "director", "writer", "cinematographer", "music_director"]


class CreditCreate(BaseModel):
    movie_id: int
    person_id: int
    role: VALID_ROLES
    character_name: Optional[str] = None   # only for actors


class CreditOut(BaseModel):
    id: int
    movie_id: int
    person_id: int
    role: str
    character_name: Optional[str] = None

    class Config:
        from_attributes = True
