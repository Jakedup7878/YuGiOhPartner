# 2. The skeleton

By the end of this chapter you'll have a Python project with a `/health` endpoint, a passing test, a linter, Postgres in Docker, and CI on GitHub. This chapter *is* your build. Every command here is yours to run.

## 0. Before you start

- Docker Desktop is running.
- `uv --version` prints 0.13 or later. You don't need to install Python separately, because uv downloads 3.14 itself if it's missing.
- **PR #1 is the Java skeleton.** Close it on GitHub with a one-line comment explaining the switch. Keep its branch for now: you'll copy `compose.yaml` out of it.
- **Write ADR 0001 in your own words** in `docs/adr/0001-switch-to-python-fastapi.md`, with three headings: *Context*, *Decision*, *Consequences* (good and bad). Interviewers ask "tell me about a technical decision you reversed." This file is your answer.

## 1. Make a branch

```powershell
git switch main
git pull
git switch -c t1.1-fastapi-skeleton
```

## 2. Bring Postgres across

The Docker Compose file from the Java branch works as-is for Python. Copy that one file out of the other branch:

```powershell
git restore --source=t1.1-project-skeleton -- compose.yaml
```

Open it and delete the `labels:` block. That label was for Spring Boot only. Everything else stays: the pgvector image and host port 5433.

```powershell
docker compose up -d
docker compose ps
```

## 3. Create the project

```powershell
uv init --package --name yugiohpartner --python 3.14
```

What that created:

| File | What it's for |
|---|---|
| `pyproject.toml` | The project's identity and dependencies. Like `pom.xml`. |
| `.python-version` | Tells uv which Python to use (3.14). |
| `src/yugiohpartner/__init__.py` | Marks `yugiohpartner` as a Python package. |

`uv init` keeps your existing `README.md`.

**Clean up what it generated:**

- Empty `src/yugiohpartner/__init__.py`. It contains a placeholder `main()` you don't need.
- Delete the `[project.scripts]` block in `pyproject.toml`. It points at that placeholder. You'll add a real script in chapter 7.
- Replace `description = "Add your description here"` with a real one.

**Why `src/`?** Without it, Python can import your package straight from the working folder, so tests might pass locally against files that never actually got packaged. With the `src/` layout, tests always import the *installed* package, the same way production does.

## 4. Add FastAPI

```powershell
uv add "fastapi[standard]"
uv add --dev pytest ruff
```

`fastapi[standard]` means "FastAPI plus its standard extras": Uvicorn, the `fastapi` CLI, and a few others. Add only what this chapter needs. The database and test libraries come in later chapters.

How the files fit together:

- `pyproject.toml` lists the **ranges** you asked for (`fastapi[standard]>=0.165.2`).
- `uv.lock` pins the **exact** version of every package, including the ones you never asked for directly. **Commit both.** The lock file is how CI and future-you get the identical install.
- `.venv/` is the installed environment. It's local only and never committed.
- `uv run <command>` runs a command inside `.venv` without activating anything. `uv sync` rebuilds `.venv` from the lock file.

## 5. Update `.gitignore`

Add a Python section:

```gitignore
# Python
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.coverage
htmlcov/
```

**Trap:** your `.gitignore` already has `.env.*` in it, which also ignores `.env.example`, a file you *want* to commit in chapter 4. Add this line after it:

```gitignore
!.env.example
```

## 6. Hello, health

Create `src/yugiohpartner/main.py`:

```python
from fastapi import FastAPI

app = FastAPI(title="YuGiOhPartner")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "UP"}
```

Line by line:

- `app = FastAPI(...)` creates the application object. Uvicorn will look for it. `title` shows up in `/docs`.
- `@app.get("/health")` registers the function below it for `GET /health`. The function plus its decorator is called a **path operation**.
- `-> dict[str, str]` is the response model. FastAPI validates the return value against it, and `/docs` shows its shape.
- Returning a `dict` is enough. FastAPI turns it into JSON.

## 7. Run it

Tell the `fastapi` CLI where your app lives by adding this to `pyproject.toml`:

```toml
[tool.fastapi]
entrypoint = "yugiohpartner.main:app"
```

That reads as: import the module `yugiohpartner.main`, then use its variable `app`. Now run:

```powershell
uv run fastapi dev
```

- http://127.0.0.1:8000/health shows `{"status":"UP"}`
- http://127.0.0.1:8000/docs shows Swagger UI. Click `/health`, then **Try it out**, then **Execute**.

`fastapi dev` reloads on every save and only listens on your own machine. `fastapi run` is the production version: no reload, and it listens on all interfaces.

🧪 **Experiments:**

1. Change `"UP"` to `"DOWN"` and save. Watch the terminal reload, then refresh the page.
2. Open http://127.0.0.1:8000/nope. What status code and body come back? Who wrote that response?
3. Change the return annotation to `-> dict[str, int]` without changing the return value. Call `/health`. Read the error in the terminal, then explain why FastAPI checks your *outputs* too.
4. Open http://127.0.0.1:8000/openapi.json and find `/health` in it.

## 8. Lint and format

Add this to `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]
```

| Code | Catches |
|---|---|
| `E` | Style errors (pycodestyle) |
| `F` | Real mistakes: unused imports, undefined names (pyflakes) |
| `I` | Import order |
| `B` | Likely bugs, such as mutable default arguments (bugbear) |
| `UP` | Old syntax that your Python version has a better form for |

```powershell
uv run ruff check
uv run ruff check --fix
uv run ruff format
```

## 9. Your first test

Add this to `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
```

Create `tests/test_health.py`:

```python
from fastapi.testclient import TestClient

from yugiohpartner.main import app


def test_health_reports_up() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "UP"}
```

```powershell
uv run pytest
```

- `TestClient` calls your app **in-process**: no server, no port, no network. That's why the test is fast.
- The blank lines split the test into **Arrange / Act / Assert**. Keep that shape in every test you write.
- Plain `assert` is enough. When an assert fails, pytest rewrites it to show both sides.

🧪 Make the test fail on purpose, for example by expecting `"DOWN"`, and read pytest's output.

## 10. CI

Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  pull_request:
  push:
    branches: [main]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10
      - run: uv sync --locked
      - run: uv run ruff check
      - run: uv run ruff format --check
      - run: uv run pytest
```

`uv sync --locked` fails if `uv.lock` doesn't match `pyproject.toml`. That catches "I added a dependency but forgot to commit the lock file."

## 11. README

The README still says Java and Spring Boot, its "Running it" section is empty, and its Status and Docs links point to files that no longer exist. Rewrite those parts in your own words: prerequisites (uv, Docker), `docker compose up -d`, `uv run fastapi dev`, `uv run pytest`, and the database port (5433).

## Done when

- [ ] `uv run fastapi dev` serves `/health` with `{"status":"UP"}`, and `/docs` loads
- [ ] `uv run pytest` passes
- [ ] `uv run ruff check` and `uv run ruff format --check` are clean
- [ ] `docker compose ps` shows Postgres running
- [ ] `uv.lock` is committed and `.venv/` is not
- [ ] ADR 0001 is written and PR #1 is closed
- [ ] Your PR is open and CI is green

## Check yourself

1. What's the difference between `pyproject.toml` and `uv.lock`? Why commit both?
2. Why the `src/` layout? Describe the bug it prevents.
3. What does `uv run` do that plain `python` doesn't?
4. Why doesn't the test need a running server?
5. What does `--locked` protect you from in CI?
