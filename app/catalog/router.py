from typing import Annotated

from fastapi import APIRouter, Query

from app.catalog import service
from app.catalog.schemas import CardRead, CardSearchResult
from app.database import SessionDep

router = APIRouter(prefix="/cards", tags=["Cards"])


@router.get("/search")
def search_cards(
    session: SessionDep,
    name: str | None = None,
    archetype: str | None = None,
    attribute: str | None = None,
    race: str | None = None,
    card_type: str | None = None,
    atk: int | None = None,
    level: int | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CardSearchResult:
    cards = service.search_cards(
        session,
        name=name,
        archetype=archetype,
        attribute=attribute,
        race=race,
        card_type=card_type,
        atk=atk,
        level=level,
        limit=limit,
        offset=offset,
    )
    return CardSearchResult(
        count=len(cards),
        results=[CardRead.model_validate(card) for card in cards],
    )


@router.get("/{card_id}")
def get_card(card_id: int, session: SessionDep) -> CardRead:
    return CardRead.model_validate(service.get_card(session, card_id))
