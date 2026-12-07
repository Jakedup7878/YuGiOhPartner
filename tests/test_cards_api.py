from fastapi.testclient import TestClient
from sqlmodel import Session

from app.catalog.models import Card


def add_cards(session: Session) -> None:
    # Inserted out of name order on purpose, so the sort is really tested.
    session.add_all(
        [
            Card(
                id=38033121,
                name="Dark Magician Girl",
                card_type="Effect Monster",
                description="Gains 300 ATK for every Dark Magician in the GYs.",
                attribute="DARK",
                race="Spellcaster",
                archetype="Dark Magician",
                atk=2000,
                defense=1700,
                level=6,
                img_url="https://images.ygoprodeck.com/images/cards/38033121.jpg",
            ),
            Card(
                id=46986414,
                name="Dark Magician",
                card_type="Normal Monster",
                description="The ultimate wizard in terms of attack and defense.",
                attribute="DARK",
                race="Spellcaster",
                archetype="Dark Magician",
                atk=2500,
                defense=2100,
                level=7,
                img_url="https://images.ygoprodeck.com/images/cards/46986414.jpg",
            ),
            Card(
                id=35191415,
                name="Magician of Dark Illusion",
                card_type="Effect Monster",
                description="Its name is treated as Dark Magician.",
                attribute="DARK",
                race="Spellcaster",
                archetype="Dark Magician",
                atk=2100,
                defense=2500,
                level=7,
            ),
            Card(
                id=89631139,
                name="Blue-Eyes White Dragon",
                card_type="Normal Monster",
                description="This legendary dragon is a powerful engine of destruction.",
                attribute="LIGHT",
                race="Dragon",
                archetype="Blue-Eyes",
                atk=3000,
                defense=2500,
                level=8,
            ),
            Card(
                id=55144522,
                name="Pot of Greed",
                card_type="Spell Card",
                description="Draw 2 cards.",
                race="Normal",
            ),
            Card(
                id=44095762,
                name="Mirror Force",
                card_type="Trap Card",
                description="When an opponent's monster declares an attack: Destroy all your opponent's Attack Position monsters.",
                race="Normal",
            ),
        ]
    )
    session.commit()


def names(body: dict) -> list[str]:
    return [card["name"] for card in body["results"]]


def test_get_card_returns_every_field(client: TestClient, session: Session) -> None:
    add_cards(session)

    response = client.get("/cards/46986414")

    assert response.status_code == 200
    assert response.json() == {
        "id": 46986414,
        "name": "Dark Magician",
        "card_type": "Normal Monster",
        "description": "The ultimate wizard in terms of attack and defense.",
        "attribute": "DARK",
        "race": "Spellcaster",
        "archetype": "Dark Magician",
        "atk": 2500,
        "defense": 2100,
        "level": 7,
        "img_url": "https://images.ygoprodeck.com/images/cards/46986414.jpg",
    }


def test_get_unknown_card_is_404(client: TestClient) -> None:
    response = client.get("/cards/1")

    assert response.status_code == 404
    assert response.json() == {"detail": "Card 1 not found"}


def test_search_by_name_matches_the_start_of_the_name_in_name_order(
    client: TestClient, session: Session
) -> None:
    add_cards(session)

    response = client.get("/cards/search", params={"name": "Dark"})

    assert response.status_code == 200
    body = response.json()
    # "Magician of Dark Illusion" contains "Dark" but doesn't start with it.
    assert names(body) == ["Dark Magician", "Dark Magician Girl"]
    assert body["count"] == 2


def test_search_combines_filters(client: TestClient, session: Session) -> None:
    add_cards(session)

    response = client.get("/cards/search", params={"attribute": "DARK", "level": 7})

    assert names(response.json()) == ["Dark Magician", "Magician of Dark Illusion"]


def test_search_pages_with_limit_and_offset(
    client: TestClient, session: Session
) -> None:
    add_cards(session)

    response = client.get("/cards/search", params={"limit": 2, "offset": 2})

    # Full name order: Blue-Eyes, Dark Magician, Dark Magician Girl,
    # Magician of Dark Illusion, Mirror Force, Pot of Greed.
    assert names(response.json()) == ["Dark Magician Girl", "Magician of Dark Illusion"]


def test_search_limit_above_100_is_422(client: TestClient) -> None:
    response = client.get("/cards/search", params={"limit": 101})

    assert response.status_code == 422
