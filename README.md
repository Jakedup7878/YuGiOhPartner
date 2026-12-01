# YuGiOhPartner

A deck assistant for the Yu-Gi-Oh! Trading Card Game. It lets you:
- build decks and check that they're legal
- find synergies between cards
- strengthen a deck
- get ideas for countering an opponent's deck

It's built with Java 25 and Spring Boot.

> **Unofficial fan project. Not affiliated with or endorsed by Konami. Yu-Gi-Oh! is a trademark of Konami.**

## Status

🚧 Work in progress: week 0 of the [plan](docs/plan/2026-11-30-growth-plan-design.md).

## Running it

**You need:** JDK 25 and Docker Desktop (running). Maven isn't needed: the wrapper (`mvnw`) downloads the right version.

```powershell
# Build and run all tests (Testcontainers starts a throwaway Postgres)
.\mvnw verify

# Start the app (Docker Compose support starts Postgres from compose.yaml)
.\mvnw spring-boot:run
```

Then open <http://localhost:8080/actuator/health>. It should show `"status":"UP"`.

- **Database:** `pgvector/pgvector:pg17` on `localhost:5433` (db, user and password: `yugiohpartner`). It's on 5433 so it doesn't clash with a local Postgres on 5432. Data is kept in the `pgdata` Docker volume.
- **API docs:** Swagger UI at <http://localhost:8080/swagger-ui.html>.
- **Stop:** `Ctrl+C`. Spring stops the Postgres container too (`docker compose down -v` wipes its data).

## Docs

- [Design and growth plan](docs/plan/2026-11-30-growth-plan-design.md)
- [Current tickets](docs/plan/2026-11-30-week-0-1-tickets.md)
- [Architecture decision records](docs/adr/)

## Credits

Card data comes from the [YGOPRODeck API](https://ygoprodeck.com/api-guide/).
