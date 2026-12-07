# 9. What's next

Short on purpose. Each of these topics gets its own chapter, written once you reach it. That way the chapter matches what you've actually built.

## Synergy search with pgvector

The idea: turn each card's text into an **embedding**, a list of numbers where cards with similar meaning end up close together. Store it in a `vector` column (the extension is already on, from chapter 5). "Cards that work with this one" then becomes a nearest-neighbor query sorted by distance, sped up by an index.

Decisions for later: which embedding model to use, the vector size, when to compute embeddings (during the import?), and which index type. Tests use a **fake embedder** injected through a dependency override, the same move as `FakeRatings`.

## Deck advice with an LLM

"Strengthen my deck" and "how do I counter this deck" need a language model. The main topics will be: which provider, keeping prompts and responses in Pydantic models, timeouts and cost limits, and testing with a mocked LLM (tests never call the real one). This is also where `async` may start paying off.

## Authentication

Decks need owners. FastAPI has security utilities built on the same `Depends` you already know: a `CurrentUserDep` that reads and checks a token and returns the user. The topics: OAuth2 and OIDC, password-less login through a provider, and returning 401 vs 403.

## Deployment

A container image built with uv, `fastapi run` as the command, settings from environment variables, and a managed Postgres that supports pgvector. You already know AWS from Family Foodie Book. We'll choose the target together when you get here.

## Production habits

- Structured logging with a request ID on every line.
- `/health` that also checks the database, which makes it a real readiness check.
- Pagination limits on every list endpoint. You already have `PageDep`.

## References

- FastAPI tutorial: https://fastapi.tiangolo.com/tutorial/
- SQLAlchemy 2 unified tutorial: https://docs.sqlalchemy.org/en/21/tutorial/
- Alembic tutorial: https://alembic.sqlalchemy.org/en/latest/tutorial.html
- Pydantic: https://docs.pydantic.dev/latest/
- pytest: https://docs.pytest.org/
- Testcontainers for Python: https://testcontainers-python.readthedocs.io/
- respx: https://lundberg.github.io/respx/
- uv: https://docs.astral.sh/uv/
