# 7. External APIs and async

YuGiOhPartner gets its card data from YGOPRODeck. In this chapter you'll learn to call another API safely, turn that into an import that's safe to run any number of times, and get a clear picture of what `async` is and when you need it.

## An HTTP client class

Wrap every external API in **one small class**. The rest of the app never touches URLs or raw JSON:

```python
import httpx
from pydantic import BaseModel


class ExternalRating(BaseModel):
    name: str
    rating: int


class RatingsPage(BaseModel):
    data: list[ExternalRating]


class RatingsClient:
    def __init__(self, http: httpx.Client) -> None:
        self._http = http

    def fetch_all(self) -> list[ExternalRating]:
        response = self._http.get("/players")
        response.raise_for_status()
        return RatingsPage.model_validate(response.json()).data

    def fetch_rating(self, name: str) -> ExternalRating | None:
        response = self._http.get(f"/players/{name}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return ExternalRating.model_validate(response.json())
```

What's going on:

- **The client takes an `httpx.Client` in its constructor instead of creating one.** That's dependency injection again. The app passes one from `lifespan`, a script passes its own, and tests pass one that respx intercepts.
- **`raise_for_status()`** turns any 4xx or 5xx response into an exception. Without it, a 500 error page would flow into your code as if it were data.
- **Validate external JSON with Pydantic.** Never trust it. If YGOPRODeck renames a field, you want a clear `ValidationError` at the edge of your app, not a `KeyError` three layers deep. Pydantic ignores fields you didn't declare, so declare only the ones you use.
- A 404 that's an expected answer ("no such player") becomes `None`. Everything else unexpected raises an exception.

### Timeouts and retries

- **Always set a timeout.** httpx defaults to 5 seconds. Make yours explicit and configurable (`http_timeout_seconds` in `Settings`).
- `httpx.HTTPTransport(retries=2)` retries **connection failures only**, not 5xx responses. For retries with backoff on 5xx you'd add a library like `tenacity`. Wait until you actually need it.
- **Only retry requests that are safe to repeat.** A GET is safe. A POST that charges a card is not.

## Bulk import: a command, not an endpoint

Importing every card is slow, needs no user, and you run it when *you* decide to. That makes it a **command-line script**, not a `POST /admin/import` endpoint:

- No HTTP request timeout cuts it off halfway through.
- Nobody on the internet can trigger it.
- It reuses the same client and service code, which is the payoff of keeping `fastapi` out of the service layer (chapter 4).

```python
import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from yugiohpartner.config import get_settings
from yugiohpartner.db import SessionLocal
from yugiohpartner.players.models import Player
from yugiohpartner.players.ratings_client import ExternalRating, RatingsClient


def upsert_players(session: Session, ratings: list[ExternalRating]) -> int:
    if not ratings:
        return 0
    stmt = insert(Player).values([r.model_dump() for r in ratings])
    stmt = stmt.on_conflict_do_update(
        index_elements=[Player.name],
        set_={"rating": stmt.excluded.rating},
    )
    session.execute(stmt)
    session.commit()
    return len(ratings)


def main() -> None:
    settings = get_settings()
    with httpx.Client(base_url=settings.ratings_base_url, timeout=30.0) as http:
        ratings = RatingsClient(http).fetch_all()
    with SessionLocal() as session:
        count = upsert_players(session, ratings)
    print(f"Imported {count} players")
```

Register it in `pyproject.toml`, then run `uv sync` once so uv installs the command:

```toml
[project.scripts]
import-ratings = "yugiohpartner.players.importer:main"
```

```powershell
uv run import-ratings
```

### Upsert: safe to run twice

`INSERT ... ON CONFLICT (name) DO UPDATE SET rating = excluded.rating` means "insert the row; if one with that name already exists, update its rating instead." `excluded` refers to the row you *tried* to insert.

That makes the import **idempotent**: running it twice leaves the database exactly as running it once would. You can rerun it after a crash, on a schedule, or by accident, and nothing gets duplicated. Interviewers love this word. Be able to explain it.

`insert` here comes from `sqlalchemy.dialects.postgresql`, because `ON CONFLICT` is Postgres-specific.

Testing it uses the `session` fixture from chapter 6:

```python
def test_upsert_inserts_then_updates(session: Session) -> None:
    upsert_players(session, [ExternalRating(name="Yugi", rating=2000)])
    upsert_players(
        session,
        [ExternalRating(name="Yugi", rating=2500), ExternalRating(name="Kaiba", rating=2400)],
    )

    assert session.scalar(select(func.count()).select_from(Player)) == 2
    assert session.scalar(select(Player.rating).where(Player.name == "Yugi")) == 2500
```

### A trap you'll hit with real data

Postgres caps how many parameters one SQL statement can carry. Each row × each column is one parameter, so thousands of cards with a dozen columns each won't fit in one `INSERT`. **Insert in batches** of, say, 1,000 rows. Write the batching yourself and test it with a list longer than one batch.

## YGOPRODeck: your research list

Read https://ygoprodeck.com/api-guide/ yourself. Getting answers out of API docs is part of the job. Find:

1. The endpoint and parameters that return **all** cards in one response.
2. Their **rate limit**, and what they ask of apps that use the data (caching or storing it locally). Your import must respect both.
3. How a card shows that it's **legal in the TCG**, and where its **TCG ban status** is (Forbidden, Limited, Semi-Limited). The project is TCG Advanced only.
4. Which fields exist for monsters, spells and traps, and Link monsters. Your chapter 3 notes are a start.
5. The rule on **card images**. The project stores and serves no card images at all, so you don't even need to read their image fields.

Write the answers in your journal. They're the spec for your client.

## `async`: what it is and when to use it

### The event loop in one paragraph

An `async def` function runs on an **event loop**, a single thread that juggles many tasks. When a task reaches `await` on something slow, like a network response, it **gives the thread back** so other tasks can run while it waits. That's how one thread serves thousands of connections. The catch: if an `async def` function does slow work **without** `await`, the whole loop stops, and every request on the server waits for it.

### See it for yourself

```python
import asyncio
import time

from fastapi import FastAPI

app = FastAPI()


@app.get("/blocking")
async def blocking() -> dict[str, str]:
    time.sleep(2)  # WRONG: blocks the event loop, so every other request waits.
    return {"done": "blocking"}


@app.get("/threaded")
def threaded() -> dict[str, str]:
    time.sleep(2)  # Fine: a plain def runs in a worker thread.
    return {"done": "threaded"}


@app.get("/awaiting")
async def awaiting() -> dict[str, str]:
    await asyncio.sleep(2)  # Fine: await hands the event loop back while waiting.
    return {"done": "awaiting"}
```

This script fires 5 requests at once:

```python
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

path = sys.argv[1]
url = f"http://127.0.0.1:8000/{path}"

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=5) as pool:
    list(pool.map(lambda _: httpx.get(url, timeout=30), range(5)))
print(f"/{path}: 5 requests at once took {time.perf_counter() - start:.1f}s")
```

🧪 Save both files in your `playground/` folder. Start the app with `uv run fastapi dev playground\async_demo.py`, then in a second terminal run the script once for each path. These are the timings from when this guide was tested:

```
/blocking: 5 requests at once took 10.4s
/threaded: 5 requests at once took 2.5s
/awaiting: 5 requests at once took 2.4s
```

`/blocking` ran the requests **one after another**: 5 × 2 seconds. The other two ran them side by side. Before reading on, explain to yourself why.

### The rule

| What your endpoint calls | Write it as |
|---|---|
| A sync SQLAlchemy `Session`, a sync `httpx.Client`, file I/O, heavy CPU work | `def` |
| Only libraries you `await`: `httpx.AsyncClient`, SQLAlchemy `AsyncSession` | `async def` |
| A mix, or you're not sure | `def` |

This guide uses **sync everywhere** (sync SQLAlchemy, sync httpx, `def` endpoints) because it's simpler and FastAPI's thread pool handles it well. Async pays off when one request waits on **many slow calls at once**, such as several LLM calls in parallel. You may reach that point in chapter 9. Switching later is a contained change, and you'll understand why when you do it.

## Your turn: the YGOPRODeck import

1. `catalog/ygoprodeck_client.py`: a client class that takes an `httpx.Client`, plus Pydantic models for only the fields you use.
2. `catalog/importer.py`: fetch, keep only TCG-legal cards, map each one to your `cards` columns (including ban status), and upsert **in batches**. Register it as `import-cards`.
3. Tests (none of them touch the real API):
   - respx tests for the client: success, 5xx, timeout, and a JSON body missing a field you rely on.
   - Importer tests on the `session` fixture: two runs give the same row count, a changed ban status gets updated, and more rows than one batch import correctly.
4. Run it **once, by hand**, against the real API. Then check the database:

   ```powershell
   docker compose exec postgres psql -U yugiohpartner -c "select count(*) from cards;"
   ```

5. Run it again. The count must not change.

**Done when** `GET /cards?name=dark magician` returns real data, the import is idempotent, and the whole test suite passes without network access.

## Check yourself

1. Why is the import a command and not `POST /admin/import`?
2. What makes the import idempotent? Why does that matter in production?
3. In the experiment, why did `/blocking` take 10 seconds and `/threaded` only 2.5?
4. Why validate YGOPRODeck's JSON with Pydantic instead of reading `response.json()["data"]` directly?
5. Which failures are worth retrying, and which requests should never be retried automatically?
6. Why does the client class *receive* an `httpx.Client` instead of creating its own?
