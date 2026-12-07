# 1. How FastAPI works

No project code in this chapter. Its job is to give you a picture of what happens on every request, so the later chapters land on something solid.

## The three libraries under FastAPI

FastAPI is mostly glue. Three other libraries do the heavy lifting:

| Piece | Its job |
|---|---|
| **Uvicorn** | The server. It listens on a port, speaks HTTP, and turns raw bytes into a Python function call. The standard for that call is named **ASGI**. |
| **Starlette** | The web toolkit: routing, request and response objects, middleware. FastAPI is built on top of it. |
| **Pydantic** | Data validation. It turns untrusted input such as JSON or query strings into typed Python objects, or rejects it with a clear error. |

FastAPI's own contribution is this: it **reads the type hints on your functions** and uses them to wire everything together.

## One request, start to finish

```
client ──HTTP──▶ Uvicorn ──ASGI──▶ FastAPI app
                                    │ 1. Match the route:      GET /players/{player_id}
                                    │ 2. Resolve dependencies: Depends(...)
                                    │ 3. Parse and validate the inputs with Pydantic ──✗──▶ 422 response
                                    │ 4. Call your function
                                    │ 5. Validate and serialize the return value
client ◀──HTTP── Uvicorn ◀──────────┘ 6. Send JSON
```

Your code only runs at step 4. FastAPI handles steps 1 to 3 and 5, and it works out what to do from your function signature.

## Type hints are instructions

In most Python code, type hints are documentation. In FastAPI they *drive behavior*:

```python
@app.get("/players/{player_id}")
def get_player(player_id: int, verbose: bool = False) -> PlayerRead:
    ...
```

FastAPI reads that signature like this:

- `player_id` appears in the path as `{player_id}`, so it's a **path parameter**. It gets converted to `int`. If it can't be converted (`/players/abc`), the client gets a 422 and your function never runs.
- `verbose` is not in the path and is a simple type, so it's a **query parameter**: `?verbose=true`. It has a default, which makes it optional.
- `-> PlayerRead` is the **response model**. FastAPI validates what you return against it, drops any extra fields, and documents it.

Here are the rules for where each parameter comes from:

| The parameter looks like | FastAPI reads it from |
|---|---|
| Its name appears in the path, as in `{player_id}` | the path |
| A simple type (`int`, `str`, `bool`, `float`, an enum) that isn't in the path | the query string |
| A Pydantic model | the JSON body |
| `Annotated[X, Depends(some_function)]` | whatever `some_function` returns (chapter 4) |
| `Request` or `Response` | the raw Starlette objects |

## Free documentation

FastAPI uses the same type hints to generate an **OpenAPI** description of your API:

- `/docs`: Swagger UI, where you can click "Try it out" to call endpoints
- `/redoc`: the same information as a reading-friendly page
- `/openapi.json`: the raw description, which other tools can generate clients from

Since validation and documentation come from the same type hints, the docs can't fall out of date.

## `def` or `async def`?

FastAPI accepts both kinds of endpoint function:

- `def`: FastAPI runs it in a **worker thread**. Slow, blocking code like a database call is fine here.
- `async def`: FastAPI runs it on the **event loop**. It must never block. Inside it, you only call things you can `await`.

The full story is in chapter 7. Until then: **use plain `def`**. It's the safe default.

## From Spring to FastAPI

You started learning Spring's vocabulary, and much of it carries over. The biggest difference: **FastAPI has no container.** Spring builds every bean at startup and stops if the wiring is wrong. FastAPI checks your function signatures when routes are registered, but it only *produces* dependency values when a request arrives. So some wiring mistakes surface only when that endpoint gets called, which is one more reason the tests in chapter 6 matter.

| Spring | FastAPI / Python |
|---|---|
| ApplicationContext, beans, component scanning | No container. You import things explicitly. `Depends()` resolves values per request. |
| Constructor injection | Function parameters with `Depends()` |
| Singleton bean | A module-level object, an `@lru_cache` function, or something created in `lifespan` and stored on `app.state` |
| `@RestController` + `@GetMapping` | `APIRouter` + `@router.get` |
| Bean Validation (`@NotBlank`, `@Size`) | Pydantic `Field(min_length=..., max_length=...)` |
| `@RestControllerAdvice` | `@app.exception_handler(...)` |
| `application.yml` | pydantic-settings `Settings` + a `.env` file |
| JPA / Hibernate entities | SQLAlchemy 2.x ORM models |
| Spring Data repository | Functions that run `select(...)` on a `Session` |
| `@Transactional` | Explicit `session.commit()` and `session.rollback()` |
| Flyway | Alembic |
| `ddl-auto=validate` | `alembic check`, run as a test |
| `open-in-view=false` | `lazy="raise"` on relationships plus explicit eager loading |
| Actuator `/health` | Your own `/health` endpoint |
| springdoc Swagger UI | Built in at `/docs` |
| Maven + `pom.xml` | uv + `pyproject.toml` + `uv.lock` |
| JUnit + AssertJ | pytest + plain `assert` |
| Mockito / `@MockitoBean` | `app.dependency_overrides` and hand-written fakes |
| Testcontainers | testcontainers-python |
| WireMock | respx |

## Check yourself

1. A function `def search(name: str, limit: int = 20)` is registered with `@app.get("/cards")`. Where does each parameter come from? What does `GET /cards?limit=abc` return, and how many errors are in the response?
2. Name the three libraries FastAPI builds on, and the job of each.
3. Where does the `/docs` page get its information? Why can't it go stale?
4. What's the closest thing to a Spring singleton bean in FastAPI? How is it different?
5. When does Spring discover a missing dependency? When does FastAPI?
