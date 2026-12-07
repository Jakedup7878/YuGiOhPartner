# 3. Endpoints and Pydantic

This chapter covers how requests come in (path, query, body), how data gets validated, and how responses go out. Everything stays in memory, with no database yet.

## The players example

Here's the whole example in one file. Read it top to bottom first, then go through the sections below.

```python
from enum import StrEnum
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

app = FastAPI(title="Players example")


class PlayerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    rating: int = Field(default=1000, ge=0, le=4000)
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")


class PlayerRead(BaseModel):
    id: int
    name: str
    rating: int
    country: str | None


class PlayerUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=0, le=4000)
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")


class SortBy(StrEnum):
    RATING = "rating"
    NAME = "name"


_players: dict[int, PlayerRead] = {}


@app.post("/players", status_code=status.HTTP_201_CREATED)
def create_player(body: PlayerCreate) -> PlayerRead:
    player = PlayerRead(id=len(_players) + 1, **body.model_dump())
    _players[player.id] = player
    return player


@app.get("/players/{player_id}")
def get_player(player_id: int) -> PlayerRead:
    player = _players.get(player_id)
    if player is None:
        raise HTTPException(status_code=404, detail=f"Player {player_id} not found")
    return player


@app.get("/players")
def list_players(
    min_rating: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    sort: SortBy = SortBy.RATING,
) -> list[PlayerRead]:
    matches = [p for p in _players.values() if p.rating >= min_rating]
    if sort is SortBy.NAME:
        matches.sort(key=lambda p: p.name)
    else:
        matches.sort(key=lambda p: p.rating, reverse=True)
    return matches[:limit]


@app.patch("/players/{player_id}")
def update_player(player_id: int, body: PlayerUpdate) -> PlayerRead:
    player = get_player(player_id)
    updated = player.model_copy(update=body.model_dump(exclude_unset=True))
    _players[player_id] = updated
    return updated


@app.delete("/players/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_player(player_id: int) -> None:
    if _players.pop(player_id, None) is None:
        raise HTTPException(status_code=404, detail=f"Player {player_id} not found")
```

## Path parameters

`/players/{player_id}` plus `player_id: int` means the value comes from the URL and gets converted to `int`. If the conversion fails, FastAPI answers for you. Here's the real response to `GET /players/abc`:

```json
{
  "detail": [
    {
      "type": "int_parsing",
      "loc": ["path", "player_id"],
      "msg": "Input should be a valid integer, unable to parse string as an integer",
      "input": "abc"
    }
  ]
}
```

Learn to read this shape. `loc` says *where* the problem is (`path`, `query`, or `body`, then the field name), `msg` says what's wrong, and `input` echoes what was sent. Every validation error in FastAPI looks like this, with status **422 Unprocessable Content**.

## Query parameters

A simple-typed parameter that isn't in the path is a query parameter. With a default value it's optional; without one it's required.

To add rules, wrap the type in `Annotated[...]` with `Query(...)`:

```python
limit: Annotated[int, Query(ge=1, le=100)] = 20
```

`ge` means "greater than or equal" and `le` means "less than or equal". A request with `?limit=500` gets a 422 before your code runs.

**Enums** make great query parameters. `sort: SortBy` only accepts `rating` or `name`. `/docs` shows a dropdown, and anything else gets rejected:

```json
{"type": "enum", "loc": ["query", "sort"], "msg": "Input should be 'rating' or 'name'", "input": "age", ...}
```

`StrEnum` members *are* strings, so they serialize to JSON cleanly.

## Request bodies and Pydantic models

A parameter typed as a Pydantic model (`body: PlayerCreate`) is read from the JSON body. A Pydantic model is a class whose fields are declared with type hints, plus optional rules in `Field(...)`:

| Rule | Meaning |
|---|---|
| `min_length`, `max_length` | String length |
| `ge`, `gt`, `le`, `lt` | Number bounds |
| `pattern` | Regex the string must match |
| `default=...` | Makes the field optional |

Pydantic reports **every** problem at once, not just the first. Here's the real response to `{"name": "", "rating": 5000}`:

```json
{
  "detail": [
    {"type": "string_too_short", "loc": ["body", "name"], "msg": "String should have at least 1 character", ...},
    {"type": "less_than_equal", "loc": ["body", "rating"], "msg": "Input should be less than or equal to 4000", ...}
  ]
}
```

Methods you'll use constantly:

| Method | What it does |
|---|---|
| `model.model_dump()` | Model → `dict` |
| `Model.model_validate(data)` | `dict` (or object) → model, validating on the way in |
| `model.model_copy(update={...})` | A copy with some fields changed |
| `model.model_dump(exclude_unset=True)` | Only the fields the client actually sent |

## Why three models for one player?

`PlayerCreate`, `PlayerRead`, and `PlayerUpdate` describe three different contracts:

- **Create** is what a client may send. It has no `id`, because the server assigns that.
- **Read** is what the server returns. It has the `id`.
- **Update** has every field optional, because a PATCH sends only what changes.

If you used one model for all three, clients could send their own `id`, and every field in your storage would leak into responses.

**The response model filters.** If an endpoint annotated `-> PlayerRead` returns an object with extra fields, such as an internal model that also has `email`, FastAPI drops everything that isn't in `PlayerRead`. That's a real safety net. Don't rely on it as your only defense, though.

## PATCH and `exclude_unset`

`body.model_dump(exclude_unset=True)` tells two things apart:

- `{"country": null}` means *clear the country*. The field was sent, and its value is `None`.
- `{}` means *don't touch the country*. The field wasn't sent.

Without `exclude_unset`, both would look the same and you'd wipe data on every partial update.

## Status codes

| Code | When | How |
|---|---|---|
| 200 | Normal success | The default |
| 201 | Something was created | `status_code=status.HTTP_201_CREATED` on the decorator |
| 204 | Success, nothing to return (delete) | `status_code=204`, the function returns `None` |
| 404 | It doesn't exist | `raise HTTPException(status_code=404, detail=...)` |
| 409 | Conflicts with current state (duplicate name) | Chapter 4 |
| 422 | Input failed validation | FastAPI does this for you |

`raise HTTPException(...)` stops the function right there, and FastAPI sends `{"detail": "..."}` with that status. Don't return `{"error": "..."}` with a 200: clients, monitoring, and tests all rely on the status code being honest.

🧪 **Experiments.** Save the example outside `src/`, for instance in a `playground/` folder that you add to `.gitignore`. Run it with `uv run fastapi dev playground\players.py` (a path on the command line overrides the `entrypoint` setting), then use `/docs` to:

1. Create a player with `"country": "japan"`. Read the error.
2. Call `GET /players?sort=age`, then `GET /players?limit=0`.
3. PATCH a player with `{"country": null}`, then with `{}`. Compare the results.
4. Delete the same player twice. What changes the second time?
5. Remove `-> PlayerRead` from `get_player` and look at `/docs`. What did you lose?

## Your turn: a card API in memory

Build these in `src/yugiohpartner/main.py` for now. Chapter 4 moves them into proper files.

1. **Research first.** Open https://db.ygoprodeck.com/api/v7/cardinfo.php?name=Dark%20Magician in your browser and read the JSON. Then look up a Spell, a Trap, and a Link Monster the same way. Write down which fields every card has and which ones only some cards have.
2. **`CardKind`**, a `StrEnum` with `monster`, `spell`, `trap`.
3. **`CardRead`**: the fields from step 1. Monster-only fields (ATK, DEF, level, attribute) must be optional, because a spell has none of them. Leave image fields out: the project doesn't store card images.
4. **Seed data:** a module-level `dict[int, CardRead]` with 5 real cards you looked up: at least one Spell, one Trap, and one Extra Deck monster.
5. **Endpoints:**
   - `GET /cards/{card_id}` returns 404 with a clear `detail` for unknown ids.
   - `GET /cards` takes optional `name` (case-insensitive "contains"), optional `kind: CardKind`, and `limit` (1 to 100, default 20).
6. **Tests** in `tests/test_cards.py`: found, not found, name search ignoring case, kind filter, `kind=wizard` gives 422, `limit=0` gives 422.

**Done when** `/docs` shows both endpoints with their schemas, all the tests pass, and ruff is clean.

## Check yourself

1. Why have separate `PlayerCreate` and `PlayerRead` models instead of one `Player`?
2. Read a 422 body out loud: what do `loc`, `msg`, and `input` tell you?
3. What's the difference between `Field(ge=0)` on a model and `Query(ge=0)` on a parameter?
4. Name three things the return annotation does.
5. In a PATCH, what does `exclude_unset=True` protect against?
6. Why `raise HTTPException(404)` instead of returning `{"error": "not found"}`?
