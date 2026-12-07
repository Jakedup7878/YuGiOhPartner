# YuGiOhPartner

A deck assistant for the Yu-Gi-Oh! Trading Card Game. It lets you:
- build decks and check that they're legal
- find synergies between cards
- strengthen a deck
- get ideas for countering an opponent's deck

It's built with Python 3.14, FastAPI and SQLModel.

> **Unofficial fan project. Not affiliated with or endorsed by Konami. Yu-Gi-Oh! is a trademark of Konami.**

## Status

🚧 Work in progress. Today it has a card search API over a local SQLite database.

## Running it

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.14 for you if it's missing.

1. Install the dependencies:

   ```bash
   uv sync
   ```

2. Download the cards into `cards.db` (about 15,000 cards; run it again whenever you want fresh data):

   ```bash
   uv run python -m scripts.import_cards
   ```

3. Start the API:

   ```bash
   uv run fastapi dev app/main.py
   ```

   Then open http://127.0.0.1:8000/docs.

4. Run the tests:

   ```bash
   uv run pytest
   ```

## Endpoints

| Method and path | What it does |
|---|---|
| `GET /cards/search` | Search by `name` (start of the name), `archetype`, `attribute`, `race`, `card_type`, `atk` and `level`. Paged with `limit` (1 to 100, default 20) and `offset`. |
| `GET /cards/{card_id}` | One card by its passcode. `404` if there's no such card. |

## Project layout

```
app/
  main.py          # creates the app: lifespan, routers, error handlers
  database.py      # engine and the SessionDep dependency
  catalog/
    router.py      # HTTP layer: paths, query parameters, response models
    schemas.py     # the API's response shapes
    service.py     # card queries; never imports fastapi
    models.py      # the Card table
scripts/
  import_cards.py  # loads YGOPRODeck data into cards.db
tests/
```

## Docs

- [FastAPI walkthrough](docs/learning/fastapi/README.md)

## Credits

Card data comes from the [YGOPRODeck API](https://ygoprodeck.com/api-guide/).
