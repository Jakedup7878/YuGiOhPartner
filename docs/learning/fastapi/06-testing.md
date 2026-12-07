# 6. Testing

The goal: tests that run against a **real Postgres**, never call real external services, and leave no trace between runs. These are the same rules the Java version had.

## What to test, and how

| Kind | Example | Speed | How many |
|---|---|---|---|
| Unit | A pure function like deck legality | Milliseconds | Most of them |
| API against real Postgres | `POST /players` followed by `GET` | Seconds for the whole suite | One per behavior |
| HTTP client | Your YGOPRODeck client against a fake server | Milliseconds | One per kind of response |
| Schema | Do the models match the migrations? | Seconds | One |

## pytest in ten minutes

- Files named `test_*.py` and functions named `test_*` get discovered automatically.
- Use plain `assert`. pytest rewrites it so a failure prints both sides.
- **Fixtures** are pytest's dependency injection. A test asks for a fixture by naming it as a parameter, much like `Depends`. A fixture that uses `yield` gets setup and teardown, exactly like a `yield` dependency.
- A fixture's **scope** decides how often it's built: `function` (the default, once per test) or `session` (once per whole run).
- `conftest.py` holds fixtures that every test file in its folder can use without importing them.
- `@pytest.mark.parametrize` runs the same test with different inputs.

Commands:

```powershell
uv run pytest -q             # quiet
uv run pytest -x             # stop at the first failure
uv run pytest -k duplicate   # only tests with "duplicate" in the name
uv run pytest --lf           # rerun only what failed last time
uv run pytest -vv            # more detail on failures
```

## Unit tests: pure functions

Keep your business rules in **pure functions**: no database, no HTTP, just data in and data out. Here's one from the players example. It returns *every* problem, not just the first:

```python
MAX_ROSTER = 8


def roster_problems(player_names: list[str]) -> list[str]:
    """Pure function: no database, no HTTP. Returns every problem, not just the first."""
    problems: list[str] = []
    if len(player_names) < 2:
        problems.append("A tournament needs at least 2 players")
    if len(player_names) > MAX_ROSTER:
        problems.append(f"A tournament allows at most {MAX_ROSTER} players")
    repeated = sorted(name for name, count in Counter(player_names).items() if count > 1)
    if repeated:
        problems.append(f"Listed more than once: {', '.join(repeated)}")
    return problems
```

```python
import pytest

from yugiohpartner.players.service import roster_problems


def test_valid_roster_has_no_problems() -> None:
    assert roster_problems(["Yugi", "Kaiba", "Joey"]) == []


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (["Yugi"], "A tournament needs at least 2 players"),
        ([f"P{i}" for i in range(9)], "A tournament allows at most 8 players"),
        (["Yugi", "Kaiba", "Yugi"], "Listed more than once: Yugi"),
    ],
)
def test_roster_problems(names: list[str], expected: str) -> None:
    assert expected in roster_problems(names)


def test_reports_every_problem_at_once() -> None:
    assert len(roster_problems(["Yugi"] * 9)) == 2
```

Your deck legality rules in chapter 8 follow exactly this pattern.

## Real Postgres with Testcontainers

```powershell
uv add --dev "testcontainers[postgres]"
```

Docker must be running. `tests/conftest.py`:

```python
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session
from testcontainers.community.postgres import PostgresContainer

from yugiohpartner.config import get_settings
from yugiohpartner.db import get_session
from yugiohpartner.main import app


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """One real Postgres for the whole test run, migrated with the same Alembic files as prod."""
    with PostgresContainer("pgvector/pgvector:pg17", driver="psycopg") as postgres:
        url = postgres.get_connection_url()
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("DATABASE_URL", url)
            get_settings.cache_clear()
            command.upgrade(Config("alembic.ini"), "head")
            engine = create_engine(url)
            yield engine
            engine.dispose()
        get_settings.cache_clear()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """Each test runs inside a transaction that is rolled back afterwards."""
    with engine.connect() as connection:
        transaction = connection.begin()
        session = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        yield session
        session.close()
        transaction.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
```

There's a lot here. Go fixture by fixture.

### `engine` (session scope: once per run)

- It starts **the same pgvector image you use in Docker Compose**, so tests can't pass on one Postgres version and fail on another.
- `driver="psycopg"` makes the URL start with `postgresql+psycopg://`. The default would be the older `psycopg2` driver, which you didn't install.
- **It runs your real Alembic migrations**, not `create_all`. If a migration is broken, the tests fail.
- `env.py` reads the URL from `Settings`. So the fixture sets `DATABASE_URL` and clears the `lru_cache` so `Settings` gets rebuilt with the new value. `MonkeyPatch.context()` puts the environment back afterwards.
- Import from `testcontainers.community.postgres`. The older `testcontainers.postgres` path still works in 4.15 but prints a deprecation warning.

### `session` (function scope: once per test)

Here's the trick that keeps tests isolated. The app code calls `session.commit()`, so how does each test still start with an empty database?

1. Open one connection and start an **outer** transaction on it.
2. Bind the session to that connection with `join_transaction_mode="create_savepoint"`. Now, when the app calls `commit()`, it only releases a **savepoint** *inside* the outer transaction.
3. After the test, roll back the outer transaction. Everything the test wrote disappears.

This is faster than recreating tables, and tests can't see each other's rows.

### `client`

- `dependency_overrides[get_session]` makes every endpoint use the test's session instead of opening its own.
- `with TestClient(app)` also runs `lifespan`, so `app.state.ratings_client` exists.
- `clear()` resets the overrides, so one test can't leak into the next.

## API tests

```python
def test_create_then_get_player(client: TestClient) -> None:
    created = client.post("/players", json={"name": "Yugi", "rating": 2400, "country": "JP"})

    assert created.status_code == 201
    player_id = created.json()["id"]
    fetched = client.get(f"/players/{player_id}")
    assert fetched.json() == {"id": player_id, "name": "Yugi", "rating": 2400, "country": "JP"}


def test_invalid_body_is_422(client: TestClient) -> None:
    response = client.post("/players", json={"name": "", "rating": -5, "country": "japan"})

    assert response.status_code == 422
    bad_fields = {error["loc"][-1] for error in response.json()["detail"]}
    assert bad_fields == {"name", "rating", "country"}


def test_duplicate_name_is_409(client: TestClient) -> None:
    client.post("/players", json={"name": "Kaiba"})

    response = client.post("/players", json={"name": "Kaiba"})

    assert response.status_code == 409


def test_list_filters_and_sorts(client: TestClient) -> None:
    for name, rating in [("Low", 900), ("Mid", 1500), ("High", 2500)]:
        client.post("/players", json={"name": name, "rating": rating})

    response = client.get("/players", params={"min_rating": 1000})

    assert [p["name"] for p in response.json()] == ["High", "Mid"]
```

Notice what these tests *don't* do: they never look inside the service or the database. They test behavior through the API, the same way a client would. That means you can refactor the internals and keep the tests unchanged.

### The test that enforces `lazy="raise"`

```python
def test_lazy_load_is_an_error(client: TestClient, session: Session) -> None:
    ids = [client.post("/players", json={"name": n}).json()["id"] for n in ["C", "D"]]
    tournament_id = service.create_tournament(session, "Duelist Kingdom", ids).id
    session.expunge_all()

    tournament = session.get(Tournament, tournament_id)

    with pytest.raises(InvalidRequestError, match="lazy='raise'"):
        _ = tournament.entries
```

`expunge_all()` empties the session, so the next `get` loads a fresh object with no relationships loaded. Touching `.entries` then raises an error instead of quietly running a query.

## Replacing a dependency with a fake

When an endpoint calls an external service, the API test swaps the client for a **fake**: a tiny class with the same method that returns fixed data.

```python
def test_sync_rating_uses_external_rating(client: TestClient) -> None:
    class FakeRatings:
        def fetch_rating(self, name: str) -> ExternalRating:
            return ExternalRating(name=name, rating=3000)

    app.dependency_overrides[get_ratings_client] = lambda: FakeRatings()
    player_id = client.post("/players", json={"name": "Pegasus"}).json()["id"]

    response = client.post(f"/players/{player_id}/sync-rating")

    assert response.json()["rating"] == 3000
```

The `client` fixture clears every override at the end, including this one.

## Testing an HTTP client with respx

The client class itself gets tested against a **fake HTTP server**. respx intercepts httpx calls, much as WireMock did in Java:

```powershell
uv add --dev respx
```

```python
import httpx
import pytest
import respx

from yugiohpartner.players.ratings_client import ExternalRating, RatingsClient

BASE_URL = "https://ratings.test/api"


@respx.mock(base_url=BASE_URL)
def test_returns_rating(respx_mock: respx.MockRouter) -> None:
    respx_mock.get("/players/Yugi").respond(200, json={"name": "Yugi", "rating": 2400})

    with httpx.Client(base_url=BASE_URL) as http:
        result = RatingsClient(http).fetch_rating("Yugi")

    assert result == ExternalRating(name="Yugi", rating=2400)


@respx.mock(base_url=BASE_URL)
def test_server_error_raises(respx_mock: respx.MockRouter) -> None:
    respx_mock.get("/players/Yugi").respond(503)

    with httpx.Client(base_url=BASE_URL) as http, pytest.raises(httpx.HTTPStatusError):
        RatingsClient(http).fetch_rating("Yugi")


@respx.mock(base_url=BASE_URL)
def test_timeout_raises(respx_mock: respx.MockRouter) -> None:
    respx_mock.get("/players/Yugi").mock(side_effect=httpx.ReadTimeout("too slow"))

    with httpx.Client(base_url=BASE_URL) as http, pytest.raises(httpx.TimeoutException):
        RatingsClient(http).fetch_rating("Yugi")
```

Test the unhappy paths too: 404, 5xx, timeout, and JSON in a shape you didn't expect. Those are what break in production.

With `@respx.mock`, any request that matches no route fails the test. That's a guarantee that no test ever reaches the real internet.

## The schema test

```python
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine


def test_models_match_migrations(engine: Engine) -> None:
    """Fails if a model changed without a migration. Like Hibernate's ddl-auto=validate."""
    command.check(Config("alembic.ini"))
```

It asks for `engine` only so the database exists and the migrations have run. If someone changes a model and forgets the migration, CI goes red.

## Traps

- **Don't mock the database session in API tests.** A mocked session tests that you called the mock, not that your SQL works.
- **Tests must not depend on each other or on the order they run in.** The rollback fixture makes that the default. Don't work around it with module-level state.
- **Never let a test call a real external service.** Use fakes and respx.
- Clear `dependency_overrides` every time. The `client` fixture does it for you.

## Your turn: real tests for the catalog

1. Add `conftest.py` with the three fixtures, plus the respx and testcontainers dev dependencies.
2. Move your card API tests onto the `client` fixture so they run against Postgres. Insert test cards through the `session` fixture.
3. Add `test_models_match_migrations`.
4. Add a test that proves your card search is case-insensitive *in the database*, not just in Python.

**Done when** `uv run pytest` is green locally and on GitHub. GitHub's Ubuntu runners have Docker, so Testcontainers works there with no extra setup.

## Check yourself

1. The app calls `commit()`. Why does each test still start with an empty database?
2. Why is the container session-scoped but the `session` fixture function-scoped?
3. What did `FakeRatings` replace? Why is that better than patching httpx inside an API test?
4. What does `test_models_match_migrations` catch that no other test does?
5. What's the Spring equivalent of `dependency_overrides`? And of respx?
