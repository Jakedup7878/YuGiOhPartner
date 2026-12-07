from sqlmodel import Session, select

from app.catalog.models import Card


class CardNotFoundError(Exception):
    def __init__(self, card_id: int) -> None:
        super().__init__(f"Card {card_id} not found")
        self.card_id = card_id


def get_card(session: Session, card_id: int) -> Card:
    card = session.get(Card, card_id)
    if card is None:
        raise CardNotFoundError(card_id)
    return card


def search_cards(
    session: Session,
    *,
    name: str | None = None,
    archetype: str | None = None,
    attribute: str | None = None,
    race: str | None = None,
    card_type: str | None = None,
    atk: int | None = None,
    level: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Card]:
    statement = select(Card)

    if name:
        statement = statement.where(Card.name.startswith(name))
    if archetype:
        statement = statement.where(Card.archetype == archetype)
    if attribute:
        statement = statement.where(Card.attribute == attribute)
    if race:
        statement = statement.where(Card.race == race)
    if card_type:
        statement = statement.where(Card.card_type == card_type)
    if atk is not None:
        statement = statement.where(Card.atk == atk)
    if level is not None:
        statement = statement.where(Card.level == level)

    statement = statement.order_by(Card.name).offset(offset).limit(limit)
    return list(session.exec(statement).all())
