"""Download every card from YGOPRODeck and replace the cards in cards.db.

Run it from the project root:

    uv run python -m scripts.import_cards
"""

from typing import Any

import httpx
from sqlmodel import Session, delete

from app.catalog.models import Card
from app.database import create_db, engine

API_URL = "https://db.ygoprodeck.com/api/v7/cardinfo.php"


def to_card(item: dict[str, Any]) -> Card:
    """Turn one card from the YGOPRODeck response into a Card row."""
    images = item.get("card_images", [])
    return Card(
        id=item["id"],
        name=item["name"],
        card_type=item.get("type"),
        description=item.get("desc"),
        attribute=item.get("attribute"),
        race=item.get("race"),
        archetype=item.get("archetype"),
        atk=item.get("atk"),
        defense=item.get("def"),
        level=item.get("level"),
        img_url=images[0]["image_url"] if images else None,
    )


def import_cards() -> None:
    print("Downloading Yu-Gi-Oh! cards...")

    response = httpx.get(API_URL, timeout=120)
    response.raise_for_status()

    cards_data = response.json()["data"]

    print(f"Found {len(cards_data)} cards")

    create_db()
    cards = [to_card(item) for item in cards_data]

    # Replace the existing dataset
    with Session(engine) as session:
        session.exec(delete(Card))
        session.add_all(cards)
        session.commit()

    print("Card database successfully imported!")


if __name__ == "__main__":
    import_cards()
