from sqlmodel import Field, SQLModel


class Card(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)

    name: str = Field(index=True)
    card_type: str | None = None
    description: str | None = None

    attribute: str | None = Field(default=None, index=True)
    race: str | None = Field(default=None, index=True)
    archetype: str | None = Field(default=None, index=True)

    atk: int | None = None
    defense: int | None = None
    level: int | None = None

    img_url: str | None = None
