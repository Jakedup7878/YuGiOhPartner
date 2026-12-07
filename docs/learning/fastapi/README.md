# FastAPI walkthrough for YuGiOhPartner

A guide that takes you from never having used FastAPI to a working YuGiOhPartner. It assumes you know basic Python: functions, classes, lists, dicts. Everything else gets explained.

## How to use this guide

- **Type the code, don't paste it.** The examples are short on purpose. Typing them is how the patterns stick.
- **The examples use a made-up feature: players and tournaments.** It is *not* part of YuGiOhPartner. You read the players version, then build the card or deck version yourself. Translating from one to the other is where the learning happens.
- Every chapter ends with two sections:
  - **Your turn**: what to build in YuGiOhPartner, and how to tell when it's done.
  - **Check yourself**: questions to answer out loud or in your journal. If you can't answer one, reread that section before moving on.
- When you're stuck, tell me how long you've been stuck and what you've tried. I'll give you the smallest hint that gets you moving.
- Experiments marked 🧪 ask you to break something on purpose. Do them. You learn how a tool behaves when it fails before you need to know it under pressure.

## Tested versions

Every code example in this guide was run on 2026-12-06 with these versions, in a scratch copy of the project that's not in your repo. Its 27 tests passed, including the ones against real Postgres in Docker. The app started, and the async timings in chapter 7 are real measurements.

| Tool | Version |
|---|---|
| Python | 3.14 |
| uv | 0.13.5 |
| FastAPI | 0.165.2 (on Starlette 1.10) |
| Pydantic / pydantic-settings | 2.14 / 2.16 |
| SQLAlchemy | 2.1.10 |
| Alembic | 1.20.1 |
| psycopg | 3.3.9 |
| pytest / testcontainers / respx / ruff | 9.2 / 4.15 / 0.23 / 0.17 |

Many tutorials online were written for older versions. When a blog post disagrees with this guide, check the official docs for *your* version.

## Chapters

| # | Chapter | What you build in YuGiOhPartner |
|---|---|---|
| 1 | [How FastAPI works](01-how-fastapi-works.md) | Nothing yet. This one is the mental model. |
| 2 | [The skeleton](02-the-skeleton.md) | Project setup, `/health`, first test, CI |
| 3 | [Endpoints and Pydantic](03-endpoints-and-pydantic.md) | Card schemas and a read-only card API, in memory |
| 4 | [Structure and dependencies](04-structure-and-dependencies.md) | Routers, a service layer, settings, error handlers |
| 5 | [The database](05-the-database.md) | `cards` table, Alembic migrations, the card API on Postgres |
| 6 | [Testing](06-testing.md) | Tests against real Postgres with Testcontainers |
| 7 | [External APIs and async](07-external-apis-and-async.md) | The YGOPRODeck card import |
| 8 | [Capstone: decks](08-capstone-decks.md) | Decks, legality rules, the deck API (spec only) |
| 9 | [What's next](09-whats-next.md) | Synergy search, auth, deployment |

Do them in order. Chapters 2 through 8 each end with a working app and passing tests, which makes each one a natural pull request.
