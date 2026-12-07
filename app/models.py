from typing import Optional
from sqlmodel import SQLModel, Field

class Card(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)

    name: str = Field(index=True)
    card_type: Optional[str] = None
    description: Optional[str] = None

    attribute: Optional[str] = Field(default=None, index=True)
    race: Optional[str] = Field(default=None, index=True)
    archetype: Optional[str] = Field(default=None, index=True)

    atk: Optional[int] = None
    defense: Optional[int] = None
    level: Optional[int] = None

    img_url: Optional[str] = None