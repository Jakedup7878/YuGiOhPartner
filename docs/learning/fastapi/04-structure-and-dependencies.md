# 4. Structure and dependencies

One `main.py` doesn't scale. This chapter covers splitting the app into layers, FastAPI's dependency injection (the most important concept in this guide), settings, startup and shutdown, and error handling.

## Layers and folders

Group code by **feature**, and inside each feature split it by **layer**:

```
src/yugiohpartner/
├── main.py           # Creates the app, includes routers, registers error handlers
├── config.py         # Settings
├── db.py             # Database engine and session dependency (chapter 5)
└── players/
    ├── router.py     # HTTP layer: paths, status codes, request/response models
    ├── schemas.py    # Pydantic models: the API's shapes
    ├── service.py    # Business logic: rules, decisions, transactions
    └── models.py     # SQLAlchemy tables (chapter 5)
```

**The one rule that matters: `service.py` never imports from `fastapi`.** The service doesn't know HTTP exists. That gets you two things:

- You can unit-test business rules without a web server or HTTP calls.
- The same service works from a command-line script. You'll do exactly that in chapter 7.

The router's job is to translate: HTTP in, call the service, HTTP out.

## Routers

An `APIRouter` is a mini-app for one feature:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/players", tags=["players"])


@router.get("/{player_id}")
def get_player(player_id: int, session: SessionDep) -> PlayerRead:
    return PlayerRead.model_validate(service.get_player(session, player_id))
```

- `prefix="/players"` is put in front of every path in this router, so `"/{player_id}"` becomes `/players/{player_id}`.
- `tags` groups the endpoints in `/docs`.
- `@router.post("")` maps to exactly `/players`. With `"/"` instead, the path would be `/players/`, and a request to `/players` would get redirected.

`main.py` plugs it in:

```python
from yugiohpartner.players.router import router as players_router

app.include_router(players_router)
```

(`SessionDep` comes from chapter 5. For now, read it as "the thing that gives the service its storage.")

## Dependency injection with `Depends`

A **dependency** is a function that FastAPI calls for you, before your endpoint runs. Your endpoint gets its return value as a parameter.

### Your first dependency: shared query parameters

```python
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, FastAPI, Query

app = FastAPI()


@dataclass
class Page:
    offset: int
    limit: int


def get_page(
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page:
    return Page(offset=offset, limit=limit)


PageDep = Annotated[Page, Depends(get_page)]

NAMES = [f"Player {i}" for i in range(1, 51)]


@app.get("/players")
def list_players(page: PageDep) -> list[str]:
    return NAMES[page.offset : page.offset + page.limit]
```

What happens on `GET /players?offset=10&limit=3`:

1. FastAPI sees that `page` needs `get_page`.
2. `get_page` has its *own* parameters, `offset` and `limit`. FastAPI reads those from the query string and validates them.
3. FastAPI calls `get_page(offset=10, limit=3)` and passes the result to `list_players`.

Any endpoint that takes `page: PageDep` gets the same validated paging for free. `/docs` shows the parameters too, because FastAPI walks the whole dependency tree.

**`PageDep = Annotated[Page, Depends(get_page)]`** is the pattern to use everywhere. It names the dependency once, and every endpoint just writes `page: PageDep`.

### Dependencies can depend on dependencies

Here's the tree behind one endpoint from the finished players feature:

```
sync_rating(player_id, session, ratings)
├── player_id  ← path
├── session    ← get_session()                 a new Session for each request, closed afterwards
└── ratings    ← get_ratings_client(request)   one client for the whole app, from app.state
```

Within one request, each dependency runs **at most once**. If two dependencies both need `get_session`, they get the *same* session. That's how one request shares one database transaction.

### Dependencies with `yield`: setup and teardown

```python
def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
```

The code before `yield` runs before your endpoint. The value after `yield` is what gets injected. The code after `yield` (here, closing the session) runs once the request is done. It's like a `try/finally` wrapped around your endpoint. In FastAPI 0.165 you can also choose *when* the teardown runs with `Depends(get_session, scope="function")`, which closes the session before the response is sent. The default is after.

### Swapping dependencies in tests

```python
app.dependency_overrides[get_page] = lambda: Page(offset=0, limit=1)
```

From that point on, every endpoint that asked for `get_page` gets the replacement instead. This is FastAPI's version of Spring's `@MockitoBean`. Chapter 6 uses it for the database and for external APIs. Always clear it afterwards with `app.dependency_overrides.clear()`.

### Compared with Spring

| | Spring | FastAPI |
|---|---|---|
| How a class asks for something | Constructor parameter | Function parameter with `Depends` |
| When the value gets made | Once at startup (singleton) | Per request, unless you make it long-lived |
| Long-lived objects | Every bean, by default | Things you put on `app.state` in `lifespan`, or `@lru_cache` functions |
| Test replacement | `@MockitoBean`, `@TestConfiguration` | `app.dependency_overrides` |

## Settings

Configuration comes from environment variables, with a `.env` file for local development. First:

```powershell
uv add pydantic-settings
```

(`fastapi[standard]` may already have installed it. Add it anyway: a library you import directly should be a dependency you declare directly.)

`src/yugiohpartner/config.py`:

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+psycopg://yugiohpartner:yugiohpartner@localhost:5433/yugiohpartner"
    )
    ratings_base_url: str = "https://ratings.example.com/api"
    http_timeout_seconds: float = 5.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- Each field gets read from an environment variable with the same name, case-insensitive: `database_url` ← `DATABASE_URL`.
- Order of precedence: **real environment variable > `.env` file > default in code.**
- Values get validated and converted, so `HTTP_TIMEOUT_SECONDS=abc` fails at startup, not in the middle of a request.
- `@lru_cache` makes `get_settings()` build `Settings` once and return that same object every time after. It's a singleton without a container.
- **Never put a real secret in a default.** The local Docker password is fine because it's already in `compose.yaml` and only works on your machine. An API key is not.

Commit a `.env.example` that lists every variable with a safe value. Keep your real `.env` out of git: your `.gitignore` already ignores it.

## Lifespan: startup and shutdown

Some objects should live as long as the app does. An HTTP client is one, because it keeps a pool of connections you want to reuse. Create those in `lifespan`:

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from yugiohpartner.config import get_settings
from yugiohpartner.players.ratings_client import RatingsClient


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    with httpx.Client(
        base_url=settings.ratings_base_url, timeout=settings.http_timeout_seconds
    ) as http:
        app.state.ratings_client = RatingsClient(http)
        yield


app = FastAPI(title="YuGiOhPartner", lifespan=lifespan)
```

Everything before `yield` runs at startup, and everything after it runs at shutdown. Here, leaving the `with` block closes the client. Endpoints reach the client through a small dependency:

```python
def get_ratings_client(request: Request) -> RatingsClient:
    return request.app.state.ratings_client


RatingsClientDep = Annotated[RatingsClient, Depends(get_ratings_client)]
```

You may see `@app.on_event("startup")` in older tutorials. It's deprecated; use `lifespan`.

## Errors: domain exceptions, handled in one place

The service raises exceptions that describe the **business problem**, with no status codes:

```python
class PlayerNotFoundError(Exception):
    def __init__(self, player_id: int) -> None:
        super().__init__(f"Player {player_id} not found")
        self.player_id = player_id


class DuplicatePlayerError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"A player named {name!r} already exists")
        self.name = name
```

`main.py` translates them to HTTP, **once, for every endpoint**:

```python
@app.exception_handler(PlayerNotFoundError)
def handle_player_not_found(request: Request, exc: PlayerNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(DuplicatePlayerError)
def handle_duplicate_player(request: Request, exc: DuplicatePlayerError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})
```

This is Spring's `@RestControllerAdvice`. The service stays HTTP-free, and the error body keeps the same shape as FastAPI's own: `{"detail": ...}`.

Raising `HTTPException` directly in a *router* is still fine for problems that only exist at the HTTP level.

## Your turn: give the card API some structure

1. Create a `catalog/` package with `router.py`, `schemas.py`, and `service.py`. Move the card code out of `main.py`. The in-memory dict lives in `service.py` for now.
2. `service.py` raises a `CardNotFoundError`, and `main.py` maps it to 404.
3. Add `config.py` with a `Settings` class. Give it a `ygoprodeck_base_url` setting now. You'll use it in chapter 7.
4. Create `.env.example`.
5. Make `limit` and `offset` a reusable `PageDep` for `GET /cards`.
6. Keep all your chapter 3 tests passing. Only their imports should change.

**Done when:**

- `main.py` only creates the app, includes routers, and registers handlers. It's around 30 lines.
- This command prints nothing:

  ```powershell
  Select-String -Path src\yugiohpartner\catalog\service.py -Pattern "fastapi"
  ```

- Tests and ruff are green.

## Check yourself

1. What is a dependency, and when does FastAPI call it?
2. Two dependencies both depend on `get_session`. How many sessions does one request create? Why does that matter?
3. Why must `service.py` not import `fastapi`? Name both benefits.
4. Where does an HTTP client that lives for the whole app go? Why not create one per request?
5. Explain how `Depends` is like Spring's constructor injection, and how it's different.
6. In what order do an environment variable, `.env`, and the default in code win?
