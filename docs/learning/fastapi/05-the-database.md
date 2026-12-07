# 5. The database

You'll replace the in-memory dict with Postgres using SQLAlchemy 2.x (the ORM) and Alembic (migrations). This is the longest chapter. Take two sessions on it if you need to.

## 0. Start Postgres and add the libraries

```powershell
docker compose up -d
uv add sqlalchemy "psycopg[binary]" alembic pgvector
```

| Library | Its job |
|---|---|
| `sqlalchemy` | The ORM and query builder. Like JPA/Hibernate. |
| `psycopg[binary]` | The Postgres driver (version 3). `[binary]` installs a prebuilt build, so no compiler is needed. |
| `alembic` | Schema migrations. Like Flyway. |
| `pgvector` | Lets SQLAlchemy use the `vector` column type (chapter 9). |

The connection URL names the dialect and the driver:

```
postgresql+psycopg://user:password@localhost:5433/database
└─dialect─┘└driver┘
```

## Engine, Session, Base

`src/yugiohpartner/db.py`:

```python
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from yugiohpartner.config import get_settings


class Base(DeclarativeBase):
    pass


engine = create_engine(get_settings().database_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
```

| Object | What it is | How long it lives |
|---|---|---|
| `engine` | A **connection pool** for one database | The whole app (one per app) |
| `Session` | A **unit of work**: it tracks the objects you load and change, then writes them in one transaction | One request |
| `Base` | The parent class of all your tables. `Base.metadata` knows every table. | The whole app |

- `create_engine` doesn't connect yet. It connects the first time something needs the database.
- `expire_on_commit=False`: by default, SQLAlchemy forgets an object's loaded values after `commit()` and reloads them on next access. Turning that off means an object you just saved can be turned into a response without another query.
- `get_session` is a `yield` dependency (chapter 4). The `with` block closes the session after the request, and closing rolls back anything you didn't commit.

## Models: tables as classes

The players example has two tables, plus a third that links them:

```python
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from yugiohpartner.db import Base


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    rating: Mapped[int] = mapped_column(default=1000)
    country: Mapped[str | None] = mapped_column(String(2))

    entries: Mapped[list[TournamentEntry]] = relationship(back_populates="player", lazy="raise")


class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))

    entries: Mapped[list[TournamentEntry]] = relationship(
        back_populates="tournament", cascade="all, delete-orphan", lazy="raise"
    )


class TournamentEntry(Base):
    __tablename__ = "tournament_entries"

    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), primary_key=True)
    seed: Mapped[int]

    tournament: Mapped[Tournament] = relationship(back_populates="entries", lazy="raise")
    player: Mapped[Player] = relationship(back_populates="entries", lazy="raise")
```

How to read it:

- **`Mapped[int]` means NOT NULL. `Mapped[str | None]` means nullable.** The type hint decides.
- `mapped_column(...)` adds column details: `primary_key`, `unique`, `String(50)` for a length limit, `ForeignKey("table.column")`.
- `default=1000` is applied **by Python** when you create the object without a rating. `server_default="1000"` would make it a default **in the database**, which also covers rows inserted with raw SQL. Know which one you chose.
- `seed: Mapped[int]` on its own is a plain NOT NULL column.
- **`TournamentEntry` is an association object**: a link table that carries its own data (`seed`). Its primary key combines both foreign keys, so a player can only be in a tournament once. Your decks in chapter 8 need exactly this shape: a deck, a card, a section, and a quantity.
- `relationship(...)` isn't a column. It's how you navigate between objects in Python (`tournament.entries`, `entry.player`). `back_populates` keeps both sides in sync.
- `cascade="all, delete-orphan"` means saving a tournament saves its entries, and an entry removed from the list gets deleted.
- **Python 3.14 note:** `Mapped[list[TournamentEntry]]` refers to a class defined *further down* the file. On 3.14 that works without quotes, because annotations are evaluated lazily. In older code you'll see `Mapped[list["TournamentEntry"]]`. Ruff's `UP037` rule removes the quotes for you.

### `lazy="raise"`: your `open-in-view=false`

By default, touching `tournament.entries` on an object that hasn't loaded them **quietly runs a query**. Loop over 50 tournaments and that's 50 extra queries: the **N+1 problem**, and nothing warns you.

`lazy="raise"` turns that quiet query into an error, so you have to load related data **on purpose**:

```python
from sqlalchemy.orm import selectinload

stmt = (
    select(Tournament)
    .where(Tournament.id == tournament_id)
    .options(selectinload(Tournament.entries).selectinload(TournamentEntry.player))
)
tournament = session.scalars(stmt).one_or_none()
```

`selectinload` runs one extra query per relationship (`... WHERE tournament_id IN (...)`), no matter how many rows you loaded. Accessing an unloaded relationship raises `InvalidRequestError` with a message that mentions `lazy='raise'`. There's a test in chapter 6 that proves it.

## Reading data: SQLAlchemy 2.x style

Every query is a `select(...)` statement that you hand to the session:

```python
from sqlalchemy import func, select

session.get(Player, 5)                                    # by primary key, or None
session.scalars(select(Player).where(Player.rating >= 1500)).all()
session.scalars(stmt).one_or_none()                       # 0 or 1 rows, error if more
session.scalar(select(func.count()).select_from(Player))  # a single value
```

From the service:

```python
def list_players(session: Session, min_rating: int, limit: int) -> list[Player]:
    stmt = (
        select(Player)
        .where(Player.rating >= min_rating)
        .order_by(Player.rating.desc(), Player.name)
        .limit(limit)
    )
    return list(session.scalars(stmt))
```

Case-insensitive "contains" (you'll need it for card search): `.where(Player.name.ilike(f"%{text}%"))`. SQLAlchemy sends `text` as a bound parameter, so this is **not** SQL injection.

Older tutorials use `session.query(Player).filter(...)`. That's the 1.x style. Use `select()`.

## Writing data: you own the transaction

```python
def create_player(session: Session, data: PlayerCreate) -> Player:
    player = Player(**data.model_dump())
    session.add(player)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise DuplicatePlayerError(data.name) from None
    return player
```

- `session.add(...)` *stages* the object. Nothing has been sent to the database yet.
- `session.commit()` sends the INSERT and commits. The database assigns `player.id` at this point.
- If the unique constraint on `name` fails, Postgres raises `IntegrityError`. **After any database error you must call `rollback()`** before you can use the session again. Then the service raises a domain error that `main.py` maps to 409.
- `from None` stops Python from chaining the `IntegrityError` onto the new exception. The domain error already explains what happened, so the traceback stays short.

**Where to commit:** in the service, once per business operation. That's the `@Transactional` boundary, written out by hand. Routers never commit.

## From an ORM object to a response

Add `from_attributes=True` so Pydantic can read attributes from an object, not just keys from a dict:

```python
class PlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    rating: int
    country: str | None
```

Then convert **inside the endpoint**, where the session is still open and the relationships you need are loaded:

```python
@router.post("", status_code=status.HTTP_201_CREATED)
def create_player(body: PlayerCreate, session: SessionDep) -> PlayerRead:
    player = service.create_player(session, body)
    return PlayerRead.model_validate(player)
```

Nested responses work the same way: a `TournamentRead` with `entries: list[EntryRead]`, where each `EntryRead` holds a `player: PlayerRead`, gets built in one `model_validate` call, as long as you used `selectinload` for those relationships.

## Alembic: migrations

Alembic owns the schema, just as Flyway did in the Java version. **Never call `Base.metadata.create_all()`.** That creates tables with no history, and no way to change them later.

### Set up, once

```powershell
uv run alembic init migrations
```

This creates `alembic.ini` and a `migrations/` folder. Make two edits:

1. In `alembic.ini`, **delete** the line `sqlalchemy.url = driver://user:pass@localhost/dbname`. The URL comes from `Settings`, the same place the app reads it.
2. In `migrations/env.py`, replace the `target_metadata = None` block with:

```python
import yugiohpartner.players.models  # noqa: F401  Importing registers the tables on Base.metadata.
from yugiohpartner.config import get_settings
from yugiohpartner.db import Base

# The URL comes from Settings, the same place the app reads it. "%" is doubled for configparser.
config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))

target_metadata = Base.metadata
```

That first import matters. Alembic only knows about tables whose model module has been imported. Each time you add a feature with tables, add its `models` import here.

### The first migration: enable pgvector

Some changes autogenerate can't see, such as Postgres extensions. Write those migrations by hand:

```powershell
uv run alembic revision -m "enable pgvector"
```

Fill in the generated file:

```python
def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP EXTENSION IF EXISTS vector")
```

### Generate a migration from your models

```powershell
uv run alembic revision --autogenerate -m "create players and tournaments"
```

Alembic compares your models with the live database and writes the difference as `op.create_table(...)` calls. **Read every generated file before you apply it.** Autogenerate is a first draft, not a decision:

- **A renamed column or table looks like drop + add**, and that deletes the data. Rewrite it as `op.alter_column(..., new_column_name=...)` or `op.rename_table(...)`.
- It misses some changes, such as certain constraint and server-default changes, and anything outside tables.
- Its `downgrade()` is a guess. Check it too.

### Commands you'll use

```powershell
uv run alembic upgrade head      # apply every migration that hasn't run
uv run alembic downgrade -1      # undo the last one
uv run alembic current           # which revision is the database on?
uv run alembic history           # the chain of migrations
uv run alembic check             # do the models match the migrations?
```

`alembic check` prints `No new upgrade operations detected.` when everything matches. That's your `ddl-auto=validate`, and chapter 6 runs it as a test.

**Rule:** once a migration has been merged, never edit it. Write a new one. Other databases, including CI's and every teammate's, have already run the old one.

🧪 **Experiments:**

1. Add a column to `Player`, but don't generate a migration. Run `uv run alembic check`. Read the message, then remove the column.
2. Run `downgrade base`, then `upgrade head`. Your migrations should rebuild the database from nothing.
3. In `docker compose exec postgres psql -U yugiohpartner`, run `\d players` and compare it with your model.

## Your turn: cards in Postgres

1. **Design the `cards` table before you write it.** Answer these in your journal:
   - Primary key: use YGOPRODeck's card `id` (the passcode printed on the card), or your own generated id? What does each choice mean for the deck tables that will reference cards?
   - Store `kind` and the TCG ban status as a `String` column checked against a Python `StrEnum`, or as a Postgres `ENUM` type? (Hint: what does it take to add a value later?)
   - Which columns are nullable, and why?
   - What will you search by? That column needs an index: `mapped_column(..., index=True)`.
2. Create `catalog/models.py` and add its import in `env.py`.
3. Write the pgvector migration by hand, then autogenerate the cards migration, then **read it**.
4. Switch the catalog service from the dict to the database. The endpoints and their schemas shouldn't change at all. That's the payoff of layering.
5. Put a few real cards in by hand through `psql` so you can try the API.

**Done when:**

- [ ] `alembic downgrade base` followed by `alembic upgrade head` works on your local database
- [ ] `alembic check` prints `No new upgrade operations detected.`
- [ ] `GET /cards/{id}` and `GET /cards?name=...` return rows from Postgres
- [ ] No `create_all` anywhere in `src/`

## Check yourself

1. Engine or Session: which one lives for the whole app, which one for a single request, and why?
2. What does `lazy="raise"` protect you from? What do you do instead of lazy loading?
3. Why must you read every autogenerated migration? Give an example where applying one blindly destroys data.
4. After an `IntegrityError`, what must happen before the session can be used again?
5. Why does the service commit and not the router?
6. Why not just `Base.metadata.create_all()`?
