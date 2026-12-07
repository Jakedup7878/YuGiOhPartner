from scripts.import_cards import to_card

# Real YGOPRODeck responses (December 2026), cut down to one set and price entry.
DARK_MAGICIAN = {
    "id": 46986414,
    "name": "Dark Magician",
    "typeline": ["Spellcaster", "Normal"],
    "type": "Normal Monster",
    "humanReadableCardType": "Normal Monster",
    "frameType": "normal",
    "desc": "''The ultimate wizard in terms of attack and defense.''",
    "race": "Spellcaster",
    "atk": 2500,
    "def": 2100,
    "level": 7,
    "attribute": "DARK",
    "archetype": "Dark Magician",
    "ygoprodeck_url": "https://ygoprodeck.com/card/dark-magician-4003",
    "card_sets": [
        {
            "set_name": "2016 Mega-Tins",
            "set_code": "CT13-EN003",
            "set_rarity": "Ultra Rare",
            "set_rarity_code": "(UR)",
            "set_price": "6.97",
        }
    ],
    "card_images": [
        {
            "id": 46986414,
            "image_url": "https://images.ygoprodeck.com/images/cards/46986414.jpg",
            "image_url_small": "https://images.ygoprodeck.com/images/cards_small/46986414.jpg",
            "image_url_cropped": "https://images.ygoprodeck.com/images/cards_cropped/46986414.jpg",
        },
        {
            "id": 46986415,
            "image_url": "https://images.ygoprodeck.com/images/cards/46986415.jpg",
            "image_url_small": "https://images.ygoprodeck.com/images/cards_small/46986415.jpg",
            "image_url_cropped": "https://images.ygoprodeck.com/images/cards_cropped/46986415.jpg",
        },
    ],
    "card_prices": [
        {
            "cardmarket_price": "0.02",
            "tcgplayer_price": "0.25",
            "ebay_price": "0.99",
            "amazon_price": "14.45",
            "coolstuffinc_price": "0.39",
        }
    ],
}

POT_OF_GREED = {
    "id": 55144522,
    "name": "Pot of Greed",
    "type": "Spell Card",
    "humanReadableCardType": "Normal Spell",
    "frameType": "spell",
    "desc": "Draw 2 cards.",
    "race": "Normal",
    "archetype": "Greed",
    "ygoprodeck_url": "https://ygoprodeck.com/card/pot-of-greed-4698",
    "card_sets": [
        {
            "set_name": "2025 Mega-Pack Tin",
            "set_code": "MP25-EN050",
            "set_rarity": "Starlight Rare",
            "set_rarity_code": "(StR)",
            "set_price": "0",
        }
    ],
    "banlist_info": {"ban_tcg": "Forbidden", "ban_ocg": "Forbidden", "ban_goat": "Limited"},
    "card_images": [
        {
            "id": 55144522,
            "image_url": "https://images.ygoprodeck.com/images/cards/55144522.jpg",
            "image_url_small": "https://images.ygoprodeck.com/images/cards_small/55144522.jpg",
            "image_url_cropped": "https://images.ygoprodeck.com/images/cards_cropped/55144522.jpg",
        }
    ],
    "card_prices": [
        {
            "cardmarket_price": "0.15",
            "tcgplayer_price": "4.41",
            "ebay_price": "4.95",
            "amazon_price": "6.18",
            "coolstuffinc_price": "3.99",
        }
    ],
}


def test_to_card_maps_a_monster() -> None:
    card = to_card(DARK_MAGICIAN)

    assert card.model_dump() == {
        "id": 46986414,
        "name": "Dark Magician",
        "card_type": "Normal Monster",
        "description": "''The ultimate wizard in terms of attack and defense.''",
        "attribute": "DARK",
        "race": "Spellcaster",
        "archetype": "Dark Magician",
        "atk": 2500,
        "defense": 2100,
        "level": 7,
        # The first image is the main artwork; the rest are alternate arts.
        "img_url": "https://images.ygoprodeck.com/images/cards/46986414.jpg",
    }


def test_to_card_leaves_monster_fields_empty_for_a_spell() -> None:
    card = to_card(POT_OF_GREED)

    assert card.model_dump() == {
        "id": 55144522,
        "name": "Pot of Greed",
        "card_type": "Spell Card",
        "description": "Draw 2 cards.",
        "attribute": None,
        "race": "Normal",
        "archetype": "Greed",
        "atk": None,
        "defense": None,
        "level": None,
        "img_url": "https://images.ygoprodeck.com/images/cards/55144522.jpg",
    }


def test_to_card_without_images_has_no_image_url() -> None:
    card = to_card({**POT_OF_GREED, "card_images": []})

    assert card.img_url is None
