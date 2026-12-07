import httpx

from sqlmodel import Session, SQLModel
from app.database import engine
from app.models import Card

API_URL = (
    
    "https://db.ygoprodeck.com/api/v7/cardinfo.php"
)

def import_cards():
    print("Downloading Yu-Gi-Oh! cards...")

    response = httpx.get(API_URL, timeout=120)
    response.raise_for_status()

    cards_data = response.json()["data"]

    print(f"Found {len(cards_data)} cards")

    SQLModel.metadata.create_all(engine)

    cards = []

    for item in cards_data:
        images = item.get("card_images", [])

        card = Card(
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
            image_url=(
                images[0]["image_url"]
                if images else None
            )
        )

        cards.append(card)

    # Replace the existing dataset
    with Session(engine) as session:
        session.exec(
            __import__("sqlmodel").delete(Card)
        )

        session.add_all(cards)
        session.commit()

    print("Card database successfully imported!")


if __name__ == "__main__":
    import_cards()