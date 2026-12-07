from pydantic import BaseModel, ConfigDict


class CardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    card_type: str | None
    description: str | None
    attribute: str | None
    race: str | None
    archetype: str | None
    atk: int | None
    defense: int | None
    level: int | None
    img_url: str | None


class CardSearchResult(BaseModel):
    count: int
    results: list[CardRead]
