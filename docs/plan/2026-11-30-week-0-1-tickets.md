# Week 0–1 Tickets: Setup and Card Catalog

> **For Jacob:** you write all the code. Each ticket gives you:
> - the outcome
> - the names and types that later tickets depend on
> - the tests that prove it works, by name, with what they must check
>
> You write the test code and the implementation. Tick the checkboxes as you go. Before starting a ticket, write your estimate in its **Estimate** line, and fill in **Actual** when it's merged. Every ticket ends with a pull request using the 4-section template, then a review from Claude, then the "defend" questions.

**Goal:** by Sunday, Dec 7: start the app, have it load the full TCG card list into PostgreSQL by itself, and search it in Swagger UI, with tests running in CI.

**Architecture:** one Spring Boot app (a modular monolith) organized by feature, not by layer.
- This week builds the `catalog` module: card storage, search, and an `ingest` sub-package that downloads cards from YGOPRODeck.
- Cross-cutting web code lives in `common.web`.

**Tech stack:**
- Java 25, Spring Boot 4.x (exact version picked in T1.1), Maven wrapper
- Spring Web MVC, Spring Data JPA, Flyway
- PostgreSQL (pgvector image), Resilience4j, springdoc-openapi
- JUnit 5, AssertJ, Mockito, Testcontainers, WireMock
- GitHub Actions

**Spec:** [`docs/plan/2026-11-30-growth-plan-design.md`](2026-11-30-growth-plan-design.md), sections 6, 7 and 8 (week 0 and week 1).

**Naming placeholders:**
- **Project name:** `YuGiOhPartner`, used for the GitHub repo, the folder `C:\dev\YuGiOhPartner`, and the Spring Boot app name.
- **Maven artifact:** `yugiohpartner`.
- `{base}` is the base package `io.github.jakedup7878.yugiohpartner`, matching your GitHub namespace.

---

## Global constraints (they apply to every ticket)

**Location and format**
- The code repo lives at `C:\dev\YuGiOhPartner`, with no spaces, and never under `C:\BRIDGE THE GAP!`, because spaces and `!` in a path can break Java tooling and scripts.
- TCG Advanced format only.

**Build**
- Java **25** (LTS). Not JDK 27: it isn't LTS and Spring Boot doesn't support it yet.
- Spring Boot: the newest **stable** 4.x release that the current Spring AI 2.x supports. Spring AI 2.x is built for Boot 4.0 and 4.1. Check Spring AI's docs before generating, so you won't face a forced Boot upgrade in week 3.
- Build with the Maven wrapper (`mvnw`), so CI and your machine use the same Maven.

**Database**
- Image `pgvector/pgvector:pg17` from day one, in Compose and Testcontainers. Week 3 needs pgvector, and changing images later is wasted work.
- Schema changes only through Flyway migrations.
- `spring.jpa.hibernate.ddl-auto=validate`.
- `spring.jpa.open-in-view=false`, so lazy loading only works inside a service transaction. That surfaces lazy-loading mistakes in tests instead of hiding them.

**Tests and repo**
- Tests never call real external services. The card API is replaced by WireMock.
- No card images committed to the repo.
- No secrets in the repo.

**Workflow**
- Every change goes through a pull request.
- CI must be green before merging.
- Claude reviews but doesn't write feature code (see the `CLAUDE.md` rules).

**Module layout this week**

| Package | Holds |
|---|---|
| `{base}.catalog` | Entity, repository, query service, controller, response DTOs |
| `{base}.catalog.ingest` | API client, YGOPRODeck DTOs, mapper, ingestion service, controller, scheduler |
| `{base}.common.web` | Error handling, `PageResponse` |

## Review focus

These five cases are the most likely to bite a real user. Each one has a test in the ticket that owns the code.

1. **The card API is down or slow when the app starts.** The app still starts and serves what's already stored, and the error is logged. *Test in T1.5.*
2. **The API returns broken JSON.** Ingestion fails cleanly and the existing catalog is untouched. *Test in T1.4.*
3. **One card in the feed can't be mapped**, for example an unknown ban status. That card is skipped and counted. All the others are saved. *Test in T1.4.*
4. **Searching for names containing `%`, `_` or quotes.** The characters match literally, not as SQL wildcards. *Test in T1.6.*
5. **Asking for a page past the last one.** Returns `200` with empty `content` and the correct totals, not an error. *Test in T1.6.*

---

## Week 0 (Mon Dec 1, about 2 hours)

### T0.1: Development environment

**Outcome:** your machine can build and test the project.

- [ ] Install JDK 25: `winget install EclipseAdoptium.Temurin.25.JDK`. If you already installed JDK 27, you can keep it, but make sure `JAVA_HOME` and `java -version` point to 25.
- [ ] Install Docker Desktop with the WSL2 backend, plus the GitHub CLI.
- [ ] Check each tool works:
  - `java -version` shows `25.x`
  - `docker run --rm hello-world` prints "Hello from Docker!"
  - `gh auth status` shows you logged in
  - `git --version` prints a version
- [ ] Start Docker Desktop and leave it running. With the WSL2 backend, Docker gets half your RAM by default (about 7.6 GB on your 15 GB machine), so no memory setting is needed.

**Estimate:** ___ h · **Actual:** ___ h

### T0.2: Repo and working agreement

**Outcome:** a public GitHub repo with the working agreement, templates and docs in place.

- [x] Pick the project name: **YuGiOhPartner**.
- [x] Create the GitHub repo (public) and the local repo, with `main` as the branch and the remote set.
- [x] Rename the local folder from `C:\dev\YuGiOh Partner` to `C:\dev\YuGiOhPartner`, with no space, so it matches the repo.
- [ ] Add a `README.md` that includes this line: *"Unofficial fan project. Not affiliated with or endorsed by Konami. Yu-Gi-Oh! is a trademark of Konami."*
- [ ] Copy in the docs:
  - `docs/plan/2026-11-30-growth-plan-design.md`
  - `docs/plan/2026-11-30-week-0-1-tickets.md`
- [ ] Create `docs/interview-bank.md` and `docs/journal.md`. Use the journal for what you learned and what confused you each session.
- [ ] Create `docs/adr/` with `0000-template.md` containing four sections: Context, Decision, Alternatives, Consequences.
- [ ] Create `.github/pull_request_template.md` with four sections: **What changed**, **Why**, **How it was tested**, **What could fail**.
- [ ] Copy `C:\BRIDGE THE GAP!\docs\drafts\CLAUDE.md` (Claude's draft) to the repo root, then read it and edit anything you disagree with. From now on, start Claude sessions **in the repo folder**, so this file loads automatically.
- [ ] Add a `.gitignore` covering Maven `target/`, IntelliJ `.idea/`, `.env`, and `*.local.*`.
- [ ] Make the first commit, then push with `git push -u origin main`.
- [ ] **Check:** the repo is visible on GitHub with these files.

**Estimate:** ___ h · **Actual:** ___ h

---

## Week 1 (Dec 1–7): Spring fundamentals and the card catalog

**Budget:** about 14 build hours. If your estimates add up to much more, tell Claude at the start of the week and we'll trim. T1.5 is the ticket that can slip to week 2.

### T1.1: Project skeleton, local Postgres and CI

**Outcome:**
- The app starts against Postgres in Docker.
- `/actuator/health` reports `UP`.
- CI runs `mvnw verify` on every pull request.

**Files:**
- Create: `pom.xml` (generated)
- Create: `compose.yaml`
- Create: `src/main/resources/application.yml`
- Create: `.github/workflows/ci.yml`
- Modify: `src/test/java/{base}/TestcontainersConfiguration.java` (generated)
- Test: `src/test/java/{base}/YuGiOhPartnerApplicationTests.java` (generated)

**Interfaces:**
- Produces `TestcontainersConfiguration`: start.spring.io generates this `@TestConfiguration` with a `@ServiceConnection` `PostgreSQLContainer`.
  - Change its image to `DockerImageName.parse("pgvector/pgvector:pg17").asCompatibleSubstituteFor("postgres")`.
  - Every later integration test imports it.

**Steps:**
- [ ] Generate the project on start.spring.io:
  - Maven, Java 25, Spring Boot 4.x (the newest non-SNAPSHOT, non-milestone version), group `io.github.jakedup7878`, artifact `yugiohpartner`, name `YuGiOhPartner`, package `io.github.jakedup7878.yugiohpartner`
  - Dependencies: Spring Web, Spring Data JPA, Validation, Actuator, Flyway Migration, PostgreSQL Driver, Docker Compose Support, Testcontainers
- [ ] Unzip it into the repo root. It comes with its own `.gitignore` and `.gitattributes`:
  - Keep the generated `.gitattributes`. It keeps `mvnw` on LF line endings so CI's Linux runner can run it.
  - **Merge** the generated `.gitignore` entries into yours rather than overwriting it.
- [ ] Add these by hand, at versions that support your Spring Boot version:
  - `springdoc-openapi-starter-webmvc-ui`
  - The Resilience4j Spring Boot starter that supports Boot 4. Check Resilience4j's docs for the artifact name, since `resilience4j-spring-boot3` targets Boot 3. Add the AOP starter if its docs call for it.
  - `org.wiremock:wiremock-standalone` (test scope)
- [ ] Write `compose.yaml` with one `postgres` service:
  - image `pgvector/pgvector:pg17`
  - database, user and password all `yugiohpartner`
  - port `5432`
- [ ] Change the image in the generated `TestcontainersConfiguration` to pgvector. The generated `contextLoads()` test already imports it.
- [ ] Add `application.yml` (`ddl-auto: validate`, `open-in-view: false`) and an empty `src/main/resources/db/migration/` folder.
- [ ] Run `.\mvnw verify`. **Pass.** The first run downloads the Postgres image, so it's slow.
- [ ] Run `.\mvnw spring-boot:run`, then open `http://localhost:8080/actuator/health`. Expected: `{"status":"UP"}`. Docker Compose support starts Postgres for you.
- [ ] Add `.github/workflows/ci.yml`:
  - Triggers: `pull_request` and `push` to `main`
  - Runner: `ubuntu-latest`
  - Steps: `actions/checkout`, `actions/setup-java` (temurin, 25, cache maven), then `./mvnw -B verify`
- [ ] Open a pull request. **Check:** the CI check is green on GitHub.
  - If CI fails with `./mvnw: Permission denied`, Windows dropped the script's executable flag. Fix it with `git update-index --chmod=+x mvnw`, then commit.
- [ ] Add `docs/adr/0001-modular-monolith.md`: why one app organized by feature, and when you'd split out a service.
- [ ] Add `docs/adr/0002-java-25.md`:
  - **Context:** JDK 27 is the newest release. 21 is common in enterprise codebases.
  - **Decision:** Java 25 LTS.
  - **Alternatives:** 27, which isn't LTS, isn't in Spring Boot's supported range, and would lose updates in March 2027. 21, which is older and has fewer features, though 25 is a superset of it.
  - **Consequences:** what you'd check before upgrading.

  Write it in your own words. Someone will ask you this in an interview.

**Concepts:**
- Starters and auto-configuration
- `application.yml` and profiles
- How Docker Compose support and `@ServiceConnection` wire in a database

**Interview questions:**
- "What happens when a Spring Boot app starts?"
- "What does auto-configuration actually do?"

**Estimate:** ___ h · **Actual:** ___ h

### T1.2: Card schema and entity

**Outcome:** a Flyway-managed `card` table and a JPA `Card` entity that the schema check accepts.

**Files:**
- Create: `src/main/resources/db/migration/V1__card_catalog.sql`
- Create: `src/main/java/{base}/catalog/Card.java`
- Create: `src/main/java/{base}/catalog/BanStatus.java`
- Create: `src/main/java/{base}/catalog/CardRepository.java`
- Test: `src/test/java/{base}/catalog/CardRepositoryTest.java`

**Schema decisions:**

| Table | Columns |
|---|---|
| `card` | `id bigint primary key` (the main passcode) |
| | `name text not null unique` |
| | `card_type text not null`, e.g. `Effect Monster`, `Spell Card` |
| | `frame_type text not null` |
| | `description text not null` |
| | `race text`: monster type, or the spell/trap kind |
| | `attribute text`, `archetype text` |
| | `atk int`, `def int`, `level int`, `link_value int`, `scale int` |
| | `tcg_ban_status text not null default 'UNLIMITED'` |
| | `updated_at timestamptz not null` |
| `card_passcode` | `passcode bigint primary key`, `card_id bigint not null references card(id)`: alternate-artwork passcodes, used for `.ydk` import in week 2 |

- Indexes: `card(archetype)` and `card(card_type)`.

**Interfaces:**
- Produces `enum BanStatus { FORBIDDEN, LIMITED, SEMI_LIMITED, UNLIMITED }` with `int maxCopies()` returning `0`, `1`, `2`, `3`.
- Produces `Card` with these fields:
  - `Long id`
  - `String name`, `cardType`, `frameType`, `description`, `race`, `attribute`, `archetype`
  - `Integer atk`, `def`, `level`, `linkValue`, `scale`
  - `BanStatus tcgBanStatus`, stored with `@Enumerated(STRING)`
  - `Set<Long> alternatePasscodes`, an `@ElementCollection` on `card_passcode`, **lazy**
  - `Instant updatedAt`
- Produces `CardRepository extends JpaRepository<Card, Long>, JpaSpecificationExecutor<Card>`.

**Steps:**
- [ ] Write the failing test `CardRepositoryTest`, using `@DataJpaTest`, `@Import(TestcontainersConfiguration.class)`, and `@AutoConfigureTestDatabase(replace = NONE)`:
  - `savesAndReloadsCardWithAllFields`: save "Dark Magician" (id `46986414`, atk `2500`, def `2100`, level `7`, archetype `Dark Magician`, status `UNLIMITED`). After `flush()` and `clear()`, `findById(46986414)` returns every field equal to what was saved.
  - `savesAlternatePasscodes`: a card with `alternatePasscodes = {36996508}` reloads with exactly that set.
  - `linkMonsterHasNullDefAndLevel`: a Link monster saved with `def = null` and `level = null` reloads with both still `null`, not `0`.
- [ ] Run it. **Fail:** there's no table or entity yet.
- [ ] Write the migration, `BanStatus`, `Card` and `CardRepository`.
- [ ] Run it. **Pass.** The app also starts, because the `validate` check passes.

**Concepts:**
- The JPA entity lifecycle: managed vs detached, and what `flush()` and `clear()` are for
- `@ElementCollection` vs a separate entity
- Why `ddl-auto=validate` plus Flyway, and not `update`

**Interview questions:**
- "Why not let Hibernate generate the schema?"
- "LAZY vs EAGER: what are the defaults, and why do they matter?"

**Estimate:** ___ h · **Actual:** ___ h

### T1.3: YGOPRODeck client

**Outcome:** a client that downloads the full card list in **one** request, with timeouts and retries. Tests run against WireMock.

**Files:**
- Create: `src/main/java/{base}/catalog/ingest/YgoProDeckClient.java`
- Create: `src/main/java/{base}/catalog/ingest/YgoProDeckDtos.java`: records nested or side by side, your choice
- Create: `src/main/java/{base}/catalog/ingest/CardSourceProperties.java`
- Create: `src/test/resources/fixtures/cardinfo-sample.json`
- Test: `src/test/java/{base}/catalog/ingest/YgoProDeckClientTest.java`

**Interfaces:**
- Produces records, all with `@JsonIgnoreProperties(ignoreUnknown = true)`:
  - `YgoCardInfoResponse(List<YgoCardDto> data)`
  - `YgoCardDto(long id, String name, String type, String frameType, String desc, String race, String attribute, String archetype, Integer atk, Integer def, Integer level, Integer linkval, Integer scale, @JsonProperty("card_images") List<YgoCardImageDto> cardImages, @JsonProperty("banlist_info") YgoBanlistInfoDto banlistInfo, …the TCG-release field you choose below)`
  - `YgoCardImageDto(long id)`
  - `YgoBanlistInfoDto(@JsonProperty("ban_tcg") String banTcg)`
- Produces `YgoProDeckClient.fetchAllCards(): List<YgoCardDto>`.
- Produces `@ConfigurationProperties("app.card-source") CardSourceProperties(URI baseUrl, Duration connectTimeout, Duration readTimeout)`.
  - Defaults: base URL `https://db.ygoprodeck.com/api/v7`, connect timeout `5s`, read timeout `60s`. The full list is a large single response.

**Steps:**
- [ ] **Research first (30 min):** read YGOPRODeck's current API guide. Write these down in `docs/journal.md`:
  1. The rate limit.
  2. Their rules on storing data and images.
  3. **How to tell a TCG-released card from an OCG-only one.** For example, a request parameter or a field such as a TCG release date or format list. Add that field to `YgoCardDto`.
- [ ] Build the fixture by fetching real cards once, by hand, and saving a trimmed `{"data":[…]}` with **6 cards**:
  - a Normal monster **with alternate artworks** (e.g. Dark Magician)
  - a Link monster
  - a Spell that is **Forbidden** in the TCG
  - a **Limited** card
  - a Trap
  - one **OCG-only** card
- [ ] Write the failing tests (WireMock JUnit 5 extension; point `app.card-source.base-url` at it with `@DynamicPropertySource`, or with a constructor argument):
  - `fetchAllCardsParsesEveryCardInFixture`: returns 6 cards. The Dark Magician DTO has `atk == 2500` and more than one `cardImages` entry.
  - `fetchAllCardsRetriesOn503ThenSucceeds`: the stub returns 503 twice, then 200. The result has 6 cards, and WireMock saw exactly 3 requests.
  - `fetchAllCardsDoesNotRetryOn400`: the stub returns 400. It throws, and WireMock saw exactly 1 request.
  - `fetchAllCardsFailsWhenServerIsSlowerThanReadTimeout`: the stub delays longer than a test read timeout of `200ms`. It throws within about 2 seconds.
- [ ] Run them. **Fail.**
- [ ] Implement with Spring's `RestClient`, using timeouts from `CardSourceProperties`.
  - Retry with Resilience4j instance `cardSource`: `max-attempts: 3`, `wait-duration: 2s`, exponential backoff ×2.
  - Retry only on I/O errors and 5xx. Never retry 4xx.
  - Use a shorter wait in the test profile so tests stay fast.
- [ ] Run them. **Pass.**

**Concepts:**
- `RestClient` vs `RestTemplate` vs `WebClient`
- Timeouts: connect vs read
- Which failures are safe to retry, and why 4xx aren't
- Exponential backoff

**Interview questions:**
- "How do you call an unreliable external API safely?"
- "Why shouldn't you retry a 400?"

**Estimate:** ___ h · **Actual:** ___ h

### T1.4: Ingestion: mapping and repeat-safe upsert

**Outcome:** `ingestAll()` loads every TCG card into the database.
- Running it twice changes nothing the second time.
- Ban status changes are updated.
- Bad cards are skipped and counted.
- Broken responses leave the catalog untouched.

**Files:**
- Create: `src/main/java/{base}/catalog/ingest/CardMapper.java`
- Create: `src/main/java/{base}/catalog/ingest/UnmappableCardException.java`
- Create: `src/main/java/{base}/catalog/ingest/CardIngestionService.java`
- Create: `src/main/java/{base}/catalog/ingest/IngestionResult.java`
- Create: `src/main/java/{base}/catalog/ingest/IngestionAlreadyRunningException.java`
- Create: `src/test/resources/fixtures/cardinfo-banlist-changed.json` (a copy where the Limited card is now `Banned`)
- Create: `src/test/resources/fixtures/cardinfo-one-bad-card.json` (one card's `ban_tcg` is `"Pending"`)
- Test: `src/test/java/{base}/catalog/ingest/CardMapperTest.java`
- Test: `src/test/java/{base}/catalog/ingest/CardIngestionServiceIT.java`

**Interfaces:**
- Consumes: `YgoProDeckClient.fetchAllCards()` (T1.3), `CardRepository` and `Card` (T1.2).
- Produces `CardMapper.toCard(YgoCardDto dto): Card`.
  - Throws `UnmappableCardException(long cardId, String reason)`.
  - Ban mapping: `"Banned"` → `FORBIDDEN`, `"Limited"` → `LIMITED`, `"Semi-Limited"` → `SEMI_LIMITED`, missing → `UNLIMITED`, anything else → throws.
  - `alternatePasscodes` = all `cardImages` ids **except** the card's own `id`.
- Produces `CardMapper.isTcgReleased(YgoCardDto dto): boolean`, using the field you chose in T1.3.
- Produces `CardIngestionService.ingestAll(): IngestionResult`.
  - Throws `IngestionAlreadyRunningException` if another run is in progress. Guard it with a single-instance lock, such as `ReentrantLock.tryLock()`.
- Produces `IngestionResult(int fetched, int saved, int skipped, Duration duration)`.

**Steps:**
- [ ] Write the failing `CardMapperTest` (plain unit tests, no Spring):
  - `mapsNormalMonsterFields`: Dark Magician maps to `atk 2500`, `def 2100`, `level 7`, `attribute "DARK"`, `archetype "Dark Magician"`.
  - `mapsLinkMonsterWithNullDef`: `linkValue` is set, and `def` and `level` are `null`.
  - `mapsSpellWithNullStats`: `atk`, `def`, `level` and `attribute` are all `null`.
  - `mapsBanStatuses`: `"Banned"` → `FORBIDDEN`, `"Limited"` → `LIMITED`, `"Semi-Limited"` → `SEMI_LIMITED`, missing `banlist_info` → `UNLIMITED`.
  - `unknownBanStatusThrows`: `"Pending"` throws `UnmappableCardException` carrying the card's id.
  - `alternatePasscodesExcludeOwnId`: Dark Magician's `alternatePasscodes` doesn't contain `46986414` and has the size of `cardImages` minus 1.
- [ ] Write the failing `CardIngestionServiceIT` (Testcontainers + WireMock serving the fixtures):
  - `ingestAllStoresEveryTcgCard`: the result has `fetched == 6`, `saved == 5`, `skipped == 1`, and `cardRepository.count() == 5`. The OCG-only card is not stored.
  - `ingestAllIsIdempotent`: running it twice leaves `count() == 5` and the same alternate-passcode set sizes.
  - `ingestAllUpdatesChangedBanStatus`: ingest the sample, then `cardinfo-banlist-changed.json`. The previously Limited card is now `FORBIDDEN`.
  - `ingestAllSkipsUnmappableCardAndSavesTheRest`: with `cardinfo-one-bad-card.json` (the bad card is one of the 5 TCG cards), the result has `saved == 4` and `skipped == 2` (the bad card plus the OCG-only one). `count() == 4`, and the bad card's id isn't stored. *(review focus 3)*
  - `invalidJsonFailsWithoutTouchingExistingCards`: ingest the sample, then point WireMock at a truncated JSON body. `ingestAll()` throws, and `count()` is still `5`. *(review focus 2)*
  - `concurrentIngestIsRejected`: while a run is blocked (WireMock delay), a second `ingestAll()` throws `IngestionAlreadyRunningException`.
- [ ] Run them. **Fail.**
- [ ] Implement:
  - Fetch everything **first**, then write. A failed download must never leave a half-written catalog.
  - Save in chunks of 500, each chunk in its own transaction, using `TransactionTemplate`.
  - Set `hibernate.jdbc.batch_size: 500`.
  - Log the `IngestionResult` at INFO, and each skipped card at WARN with its id and reason.
- [ ] Run them. **Pass.**
- [ ] **Measure:** run a real ingest locally (via T1.5's trigger, or a temporary test) and record the time in your journal.
  - If it takes **more than 2 minutes**, write `docs/adr/0003-ingest-write-strategy.md` weighing JPA `saveAll` against a JDBC batch `INSERT … ON CONFLICT DO UPDATE`, and pick one.

**Concepts:**
- `@Transactional` vs `TransactionTemplate`
- Why one giant transaction is a problem
- JDBC batching
- Idempotency
- Measure before you optimize

**Interview questions:**
- "How do you make a data import safe to re-run?"
- "What does `@Transactional` do when you call the method from inside the same class?"

**Estimate:** ___ h · **Actual:** ___ h

### T1.5: Trigger and schedule *(can slip to week 2)*

**Outcome:**
- Ingestion runs on startup when the catalog is empty, every Monday at 04:00, and on demand from an endpoint.
- If the card API is down at startup, the app still starts.

**Files:**
- Create: `src/main/java/{base}/catalog/ingest/IngestionController.java`
- Create: `src/main/java/{base}/catalog/ingest/IngestionScheduler.java`
- Test: `src/test/java/{base}/catalog/ingest/IngestionControllerTest.java`
- Test: `src/test/java/{base}/catalog/ingest/IngestionSchedulerIT.java`

**Interfaces:**
- Consumes: `CardIngestionService.ingestAll()` and `IngestionAlreadyRunningException` (T1.4).
- Produces `POST /admin/ingestions`:
  - `200` with an `IngestionResult` body
  - `409` ProblemDetail with title `"Ingestion already running"`
  - It's open for now. **Week 2 locks it to an ADMIN role.** Leave a `// TODO(week2)` comment.
- Produces `IngestionScheduler`, active only when `app.ingestion.enabled=true` (default `true`; tests set it to `false` unless they're testing it).
  - `@Scheduled(cron = "${app.ingestion.cron:0 0 4 * * MON}")`
  - On `ApplicationReadyEvent`, run once if `cardRepository.count() == 0`.
  - Catch and log failures. Never rethrow.

**Steps:**
- [ ] Write the failing tests:
  - `IngestionControllerTest` (`@WebMvcTest`, mocked service):
    - `postReturnsResult`: `200`, and the JSON includes `saved`.
    - `postWhileRunningReturns409Problem`: `409`, `content-type` is `application/problem+json`, title `"Ingestion already running"`.
  - `IngestionSchedulerIT`:
    - `startupIngestFailureIsLoggedAndAppStillStarts`: WireMock returns 503 for every request and `enabled=true`. The context loads, `count() == 0`, and the log shows the failure. Use `OutputCaptureExtension`. *(review focus 1)*
- [ ] Run them. **Fail.**
- [ ] Implement, including `@EnableScheduling`. Put the 409 mapping in `GlobalExceptionHandler` (see T1.6, and create it here if T1.6 isn't done yet).
- [ ] Run them. **Pass.**

**Concepts:**
- `@Scheduled` and cron syntax
- Application events
- Why this lock only works with one instance, and what ShedLock solves

**Interview question:** "Your app runs on 3 instances. What happens to this scheduled job?"

**Estimate:** ___ h · **Actual:** ___ h

### T1.6: Card search API

**Outcome:** search cards with optional filters and pagination, fetch one card by id, and get clean ProblemDetail errors. Everything is visible in Swagger UI.

**Files:**
- Create: `src/main/java/{base}/catalog/CardController.java`
- Create: `src/main/java/{base}/catalog/CardQueryService.java`
- Create: `src/main/java/{base}/catalog/CardSpecifications.java`
- Create: `src/main/java/{base}/catalog/CardSearchCriteria.java`
- Create: `src/main/java/{base}/catalog/CardSummaryResponse.java`
- Create: `src/main/java/{base}/catalog/CardDetailResponse.java`
- Create: `src/main/java/{base}/catalog/CardNotFoundException.java`
- Create: `src/main/java/{base}/common/web/PageResponse.java`
- Create: `src/main/java/{base}/common/web/GlobalExceptionHandler.java`
- Test: `src/test/java/{base}/catalog/CardControllerTest.java`
- Test: `src/test/java/{base}/catalog/CardQueryServiceIT.java`

**Interfaces:**
- Consumes: `CardRepository` and `Card` (T1.2).
- Produces records:
  - `CardSearchCriteria(String name, String type, String archetype, String attribute, BanStatus banStatus)`: every field optional; blank counts as absent.
  - `CardSummaryResponse(long id, String name, String type, String archetype, String attribute, Integer atk, Integer def, Integer level, BanStatus banStatus)`
  - `CardDetailResponse`: every summary field plus `String description`, `String race`, `Integer linkValue`, `Integer scale`, `Set<Long> alternatePasscodes`.
  - `PageResponse<T>(List<T> content, int page, int size, long totalElements, int totalPages)`: your own type. Never return Spring's `Page` directly.
- Produces `CardQueryService`:
  - `search(CardSearchCriteria criteria, int page, int size): PageResponse<CardSummaryResponse>`, sorted by `name` ascending.
  - `getById(long id): CardDetailResponse`, throwing `CardNotFoundException(long id)`.
- Produces `GET /api/cards`:
  - Query parameters: `name`, `type`, `archetype`, `attribute`, `banStatus`, `page` (default `0`, minimum `0`), `size` (default `20`, range `1`–`100`).
- Produces `GET /api/cards/{id}`.
- Produces `GlobalExceptionHandler extends ResponseEntityExceptionHandler`:
  - `CardNotFoundException` → `404`, title `"Card not found"`
  - Validation failures → `400`
  - `IngestionAlreadyRunningException` → `409`

**Filter rules:**
- `name` is a case-insensitive "contains" match, with `%`, `_` and `\` **escaped**.
- Every other filter is an exact match.
- Filters combine with AND.

**Steps:**
- [ ] Write the failing `CardControllerTest` (`@WebMvcTest(CardController.class)`, mocked `CardQueryService`):
  - `searchReturnsPagedSummaries`: `200`, `$.content[0].name` is present, and `$.totalElements` is present.
  - `sizeAbove100Returns400Problem`: `?size=101` returns `400` with `application/problem+json`.
  - `unknownCardReturns404Problem`: the service throws `CardNotFoundException(1)`, so the response is `404` with title `"Card not found"`.
- [ ] Write the failing `CardQueryServiceIT` (Testcontainers; save test cards directly through the repository, not the fixture):
  - `nameSearchIsCaseInsensitiveContains`: `"magician"` finds `"Dark Magician"`.
  - `filtersCombineWithAnd`: archetype `"Dark Magician"` plus attribute `"LIGHT"` returns only the LIGHT member.
  - `searchTreatsWildcardsLiterally`: with cards `"Pot of Greed"` and `"100% Test Card"`, `name="%"` returns only `"100% Test Card"`. *(review focus 4)*
  - `pageBeyondLastReturnsEmptyContent`: 3 cards, `page=5`, `size=20` returns empty `content`, `totalElements == 3`, `totalPages == 1`. *(review focus 5)*
  - `searchDoesNotCauseNPlusOne`: 25 cards that each have alternate passcodes; `search(page 0, size 20)` runs **at most 2** SQL statements (the select and the count). Measure it with Hibernate statistics: set `hibernate.generate_statistics: true` in the test profile and use `getPrepareStatementCount()`.
  - `getByIdReturnsAlternatePasscodes`: the detail response for Dark Magician includes its alternate passcodes.
- [ ] Run them. **Fail.**
- [ ] Implement:
  - Specifications in `CardSpecifications`, one per filter.
  - Put `@Min` and `@Max` on the `page` and `size` parameters. **Don't** add `@Validated` to the class.
    - Since Spring 6.1, Spring MVC validates controller parameters itself and throws `HandlerMethodValidationException`, which `ResponseEntityExceptionHandler` turns into a 400.
    - A class-level `@Validated` switches to the older path, which throws `ConstraintViolationException` and surfaces as a **500**.
    - `sizeAbove100Returns400Problem` catches this mistake.
  - `getById` loads `alternatePasscodes` inside a read-only transaction. With `open-in-view` off, doing it anywhere else throws `LazyInitializationException`.
  - Set `spring.mvc.problemdetails.enabled: true`.
- [ ] Run them. **Pass.**
- [ ] **Manual check:** `.\mvnw spring-boot:run` on an empty database. Ingestion runs at startup. Open `http://localhost:8080/swagger-ui.html` and search `name=dark magician`; results come back.

**Concepts:**
- Entity vs DTO
- The N+1 query problem, and why your summary mapping must not touch `alternatePasscodes`
- `LazyInitializationException`, and why `open-in-view` is turned off
- Specifications vs derived queries
- RFC 9457 ProblemDetail
- Pagination costs (offset vs keyset), as a discussion only

**Interview questions:**
- "What's N+1 and how do you detect it?"
- "Why not return entities from controllers?"
- "Offset vs keyset pagination?"

**Estimate:** ___ h · **Actual:** ___ h

### T1.7: Week 1 wrap-up (Sunday Dec 7)

- [ ] `README.md`: what the app is, how to run it with `.\mvnw spring-boot:run` and what that starts, and links to the docs and ADRs.
- [ ] Add at least 8 entries to `docs/interview-bank.md`: the questions from T1.1–T1.6, with **your** answers in your own words.
- [ ] Retro with Claude:
  - Estimates vs actuals per ticket
  - What went well and what didn't
  - A 3-line status
  - Whether to use the cut line
- [ ] Mock interview (30 min) on your week 1 code.
- [ ] **Week 1 demo:** a fresh clone, then `.\mvnw spring-boot:run`, then a search in Swagger that returns real cards. CI is green on `main`.

---

## How this maps to the design

| Design (week 0–1) | Ticket |
|---|---|
| Install tools, repo at a plain path, `CLAUDE.md`, templates, interview bank, journal | T0.1, T0.2 |
| Generate the project, Postgres in Compose, CI running `mvn verify` | T1.1 |
| Ingest: one bulk download, repeat-safe upserts, timeouts and retries | T1.3, T1.4 |
| Manual trigger and weekly schedule | T1.5 |
| Search with filters and pagination, DTOs not entities, ProblemDetail | T1.6 |
| Tests: unit, `@DataJpaTest` with Testcontainers, WireMock | T1.2–T1.6 |
| ADR on the modular monolith | T1.1 (plus ADR 0002 on Java 25, and ADR 0003 if the ingest measurement calls for it) |
| Demo: start the app, search 12,000+ cards in Swagger | T1.6 manual check, T1.7 |
