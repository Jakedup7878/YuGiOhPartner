from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select

from app.database import get_session
from app.models import Card

router = APIRouter(prefix="/cards", tags=["Cards"])


@router.get("/search")
def search_cards(
    name: Optional[str] = None,
    archetype: Optional[str] = None,
    attribute: Optional[str] = None,
    race: Optional[str] = None,
    card_type: Optional[str] = None,
    atk: Optional[int] = None,
    level: Optional[int] = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session)
):
    statement = select(Card)

    if name:
        statement = statement.where(
            Card.name.startswith(name)
        )

    if archetype:
        statement = statement.where(
            Card.archetype == archetype
        )

    if attribute:
        statement = statement.where(
            Card.attribute == attribute
        )

    if race:
        statement = statement.where(
            Card.race == race
        )

    if card_type:
        statement = statement.where(
            Card.card_type == card_type
        )

    if atk is not None:
        statement = statement.where(
            Card.atk == atk
        )

    if level is not None:
        statement = statement.where(
            Card.level == level
        )

    statement = (
        statement
        .order_by(Card.name)
        .offset(offset)
        .limit(limit)
    )

    results = session.exec(statement).all()

    return {
        "count": len(results),
        "results": results
    }


@router.get("/{card_id}")
def get_card(
    card_id: int,
    session: Session = Depends(get_session)
):
    return session.get(Card, card_id)