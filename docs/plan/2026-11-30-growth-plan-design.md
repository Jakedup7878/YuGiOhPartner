# Bridge the Gap: Growth Plan and Yu-Gi-Oh! Deck Assistant

**Design doc · 2026-11-30 · Status: draft, waiting for Jacob's approval**

Items marked *(Claude's call)* are defaults Claude chose. Jacob can overrule any of them.

---

## 1. Why this exists

Jacob wants to grow from a new-grad to a **mid-level engineering mindset** and get ready for **Java Spring** roles by late January 2027, when he has an interview (after Jan 20). He set the deadline himself, and the interview makes it real.

His resume already shows:
- **Shipping:** Family Foodie Book has CI/CD, infrastructure as code, JWT auth, rate limiting and runbooks.
- **Java OOP:** the Dungeon Crawler Engine.
- **Production work:** 6+ years of enterprise IT, including on-call.

The gap is the **Java ecosystem**: Spring Boot, JPA with a relational database, Spring Security, and testing with JUnit, Mockito and Testcontainers. A second gap is the **AI platform skills** in the kind of role he's aiming for (see the example posting below).

The practice project is a **Yu-Gi-Oh! deck assistant** that builds decks, finds synergies, strengthens decks and suggests counters to a deck. It has three jobs:
1. Teach Spring by building something real.
2. Be a public portfolio project that shows the skills target roles ask for.
3. Be something Jacob can **defend line by line** in an interview.

### Target role (from an example posting Jacob shared)

The posting is a Java developer role on AI platform work:
- MCP servers and gateways, plus AI agents that call tools
- Orchestration: retries, approvals and failure handling
- OAuth2/OIDC and least-privilege access
- Redis caching
- OpenTelemetry tracing, Kubernetes, CI/CD

The real interview's posting is unknown. The plan therefore covers a **standard Spring backend interview first** and treats the AI work as what makes Jacob stand out.

**Honest constraint:** postings like this ask for "5+ years" of software engineering. This plan builds skill and evidence. It can't create years of experience. Week 7 covers how to present his IT years and projects honestly and well.

---

## 2. What success looks like (late January)

**The project**
- A public GitHub repo whose whole stack starts with `docker compose up`.
- A test suite running in CI on every pull request.
- A README with an architecture diagram, and at least 6 written decision records (ADRs).
- An MCP server that a real MCP client can use.
- An AI assistant that strengthens a deck and suggests counters.
- A minimal web UI for signing in, searching cards, building decks and chatting with the assistant.
- Tracing that shows one request flowing through the API, the tools and the LLM.
- A demo video of about 3 minutes.

**Jacob**
- Can explain every component and every trade-off without notes.
- Can draw the architecture on a whiteboard.
- Has worked through an interview question bank built up week by week.
- Has done at least 2 full mock interviews in week 7, scored against a rubric:
  - Spring technical
  - System design
  - Project deep-dive
  - Behavioral questions answered with real stories from his IT work

**The resume**
- A new project entry with 3–4 specific, true bullets.

---

## 3. Goals, non-goals, anti-goals

**Goals**
- Learn Spring fundamentals deeply enough to answer "why" questions, not just "how" questions.
- Practice the habits that separate mid-level from junior engineers (section 6).
- Cover the skills in the example posting: MCP, agents, tool calling, security, caching and observability.

**Non-goals**
- A duel simulator or game engine.
- Win-rate prediction or tournament-data analytics.
- Card images or a polished frontend. The web UI stays minimal and shows card text only.
- Formats other than **TCG Advanced**: no OCG, Master Duel, Rush Duel or Speed Duel. *(Claude's call)*
- Kubernetes or public deployment, except as stretch goals.

**Anti-goals** (the project fails if any of these happen, even if it works)
- **Code Jacob can't explain.** If Claude wrote it and Jacob can't defend it, it hurts him in the interview.
- **Looking like a tutorial clone:** generic CRUD with no recorded decisions.
- **Three phases at 80%.** Two finished phases beat three half-done ones. Every week ends with something merged and demo-able.
- **Burnout.** 20 hours a week on top of a full-time job, on-call and WGU has no room for heroics.
- **Looking like an official product.** Don't commit card images or logos. The README states plainly that this is an unofficial fan project, not affiliated with Konami. Jacob kept the name YuGiOhPartner, so this disclaimer does the work an original name would have done.

---

## 4. Constraints

- **Time:** 20 hours a week from Dec 1 until the interview in late January.
  - 7 planned weeks (Dec 1 – Jan 18), about 140 hours, plus a buffer of 1–2 weeks.
  - Two of those weeks include the holidays.
- **Machine:** Windows 11 Home.
  - Docker Desktop needs the WSL2 backend.
  - The full stack (app, Postgres, Keycloak, Redis, tracing UI) needs about 6 GB of free RAM.
- **Folder path:** `C:\BRIDGE THE GAP!` has spaces and `!`. Java tooling treats `!/` as a separator in jar URLs, so `!` in a path can break builds and runnable jars.
  - **The code repo lives at a plain path such as `C:\dev\<repo-name>`.** *(Claude's call)*
  - This folder keeps the plan docs, or they move into the repo.
- **Card data:** comes from the public YGOPRODeck API.
  - Its guidelines limit request rates and ask apps to store data locally and not hotlink images.
  - So the app downloads the full card list once, stores it, and refreshes it on a schedule.
  - Read the current API guide in week 1, before writing the client.
- **LLM cost:** the assistant uses the Claude API, pay-as-you-go (Jacob's decision).
  - Set a spending cap in the Anthropic Console before the first real call.
  - Tests must never call the real LLM.
  - The API key stays out of the repo, in an environment variable or a git-ignored file.
- **Version churn:** Spring AI's APIs changed a lot between versions.
  - Pin versions.
  - Read the docs for the pinned version, not old blog posts.

---

## 5. Approaches considered

| | Approach | Trade-off | Decision |
|---|---|---|---|
| A | **Spring core first, AI on top** | The AI demo arrives in week 3–4, not week 1. Covers any Java interview, and the AI layer sits on a backend Jacob understands. | **Picked by Jacob** |
| B | AI first (Spring AI, MCP server and agent from day one; database, security and tests later) | Impressive demo by week 2 and closest to the example posting. But Spring gets learned backwards, leaving gaps in JPA, transactions and security, which are the standard Java interview questions. | Rejected: too risky when the real interview is unknown |
| C | Microservices on Kubernetes from day one | Matches "distributed systems" on paper. But most of the hours would go to setup and wiring, not learning. | Rejected. Build a **modular monolith** and split out a service only with a reason, which is itself a good interview talking point. |

---

## 6. How we work together

### Roles
- **Jacob: the engineer.** Writes all feature code, makes design decisions, opens pull requests and writes decision records.
- **Claude: tech lead and mentor.**
  - Writes tickets.
  - Explains concepts.
  - Reviews pull requests the way a senior engineer would.
  - Asks "why this and not that?"
  - Runs retros and mock interviews.
  - Does **not** write feature code, except under the rules below.

### Rules for Claude
These go into the repo's `CLAUDE.md` so every session follows them.
1. Don't write feature code in Jacob's repo unless he explicitly asks for it on a specific item.
2. Concept explanations can include **small standalone examples** that are not in the repo.
3. **Hint ladder** for when Jacob is stuck:
   1. Jacob tries alone for 25 minutes.
   2. Nudge: a question or the concept to look up.
   3. Location: which file or area.
   4. A full explanation.
   5. Last resort: show the code. Jacob then deletes it and rewrites it from memory.
4. **Repeats rule:** once Jacob has built a pattern himself and can explain it, Claude may generate repeats of it, like a fifth DTO mapper. Jacob reviews them like any pull request. This is how senior engineers use AI tools, and knowing when to trust and when to check the output is a skill worth showing.
5. Reviews explain *why*, point to official docs, and separate "must fix" from "consider".
6. **Web UI exception:** for the minimal web UI only, Claude may write layout and styling. Jacob writes the sign-in flow and the API calls, which are the parts an interviewer could ask about. *(Claude's call)*

### The loop for each ticket
1. **Ticket** (GitHub Issue, written by Claude). Contains:
   - The outcome
   - Acceptance criteria
   - Concepts to learn
   - 2–3 interview questions the ticket prepares him for
   - Early tickets are specific. Later ones get **deliberately vaguer**, so Jacob practices breaking down unclear work.
2. **Estimate:** Jacob estimates the ticket in hours before starting.
3. **Learn:** a short concept brief from Claude, plus the official Spring reference docs.
4. **Build:** Jacob works on a feature branch.
5. **Pull request:** the description has four sections:
   - What changed
   - Why
   - How it was tested
   - **What could fail**
6. **Review:** Claude reviews, Jacob responds and fixes, then merges once CI is green.
7. **Defend:** Claude asks 2–3 "why" questions about the merged code. Good answers go into the interview bank.

### Weekly rhythm (20 hours)

| Activity | Hours |
|---|---|
| Build (tickets) | ~13 |
| Learn (briefs and docs) | ~3 |
| Review and rework | ~2 |
| Retro and next week's plan | ~1 |
| Mock interview (30–45 min) and interview-bank update | ~1 |

In week 7 this flips to about 6 hours of finishing and 14 hours of interview prep.

**Retro (end of each week):**
- What went well, and what didn't
- Estimates vs actual hours
- Whether to use the cut line (section 9)

### Mid-level habits and how each gets practiced

| Habit | What it looks like | How we practice it |
|---|---|---|
| Owns work end to end | Takes a vague ticket all the way to merged, tested and documented | Tickets state the outcome, not the steps, and get vaguer over time |
| Breaks down work and estimates | Splits features into pull-request-sized pieces and estimates them | Estimate every ticket and compare to actual hours weekly |
| Tests by default | Tests ship with the change | Pull requests without tests aren't merged, and CI enforces it |
| Thinks about failure | Timeouts, retries, idempotency, bad input | "What could fail" section in every pull request, and reviewers ask about it |
| Makes and records trade-offs | Writes decisions down | An ADR for each significant decision, at least 6 by the end |
| **Reviews others' code** | Gives useful, specific review | In weeks 2, 4 and 5, Claude opens a pull request with **planted problems** and Jacob reviews it |
| Communicates status | Clear, short updates | A 3-line written status at each retro |
| Uses AI tools well | Knows when to trust and when to check | The repeats rule above |

---

## 7. The product

**Name:** YuGiOhPartner (Jacob's decision). The README says it's an unofficial fan project, not affiliated with or endorsed by Konami.

### Users and core flows
The users are a player (Jacob, and friends with accounts). They can:
1. Search the card catalog.
2. Build a deck or import a `.ydk` file (the common deck file format), and get a **legality report**.
3. See a deck analysis: type ratios, archetype breakdown, and a **synergy map** of which cards support which.
4. Ask the assistant "make this deck stronger." It returns suggested swaps with reasons, all legal. Jacob **approves** them before the deck changes.
5. Ask the assistant "counter this deck," giving an opponent's `.ydk` or an archetype name. It returns side-deck suggestions with reasons.
6. Do all of the above from any **MCP client**, such as Claude Desktop or MCP Inspector, through the app's MCP server.
7. Do flows 1–5 in a **minimal web UI**: sign in, search cards, build or import a deck, see the report and analysis, and chat with the assistant, with an **Approve** button for proposed changes.

### Deck rules (TCG Advanced format)

| Section | Size |
|---|---|
| Main Deck | 40–60 cards |
| Extra Deck | 0–15 cards |
| Side Deck | 0–15 cards |

- **Copy limit:** at most 3 copies of a card across Main, Extra and Side combined. Banlist status lowers the limit: Forbidden 0, Limited 1, Semi-Limited 2, from the current TCG list.
- **Alternate artworks** have different passcodes but count as the **same card** for the copy limit. This catches people out, so it needs a test.
- **Section by type:** Fusion, Synchro, Xyz and Link monsters go only in the Extra Deck. Main Deck cards can't go there.
- **Reporting:** validation returns **every** violation, not just the first one found.
- **Adding rules:** each rule is its own class behind a `DeckRule` interface. New rules plug in without changing existing ones, the same idea as the observer system in the Dungeon Crawler.

### Synergy and counters (how they're defined)
- **Rule-based synergy (week 2):** card A supports card B when:
  - A's text names B or B's archetype in quotes, e.g. *add 1 "Blue-Eyes" monster*, or
  - they share an archetype.
  - The output is a graph.
- **Semantic synergy (week 3):** cards with similar meaning in their text, found with embeddings and vector search. Combined with the rule-based results.
- **Counters (week 4):**
  1. Work out what the opponent's deck **depends on** from its card text. Examples: Graveyard effects, Special Summons, searching from the deck, heavy spell or trap use, reliance on the Extra Deck.
  2. The assistant looks for cards that interrupt those dependencies.
  3. It checks the suggestions are legal and explains each one.
  - **Stated limitation:** suggestions come from reasoning over card text, not tournament results.

### Architecture

One Spring Boot app, split into modules:

```
  MCP client (Claude Desktop / Inspector)      Web UI · Swagger UI · curl
              │ MCP over HTTP                        │ REST + JWT
              ▼                                      ▼
┌──────────────────────── Spring Boot app (modular monolith) ───────────────────────┐
│  mcp ──► exposes tools backed by ──► deck · catalog · analysis                     │
│  assistant (agent: chat + tool calling) ──► same tools ──► LLM API (Claude)        │
│  catalog ◄── scheduled ingest job ◄── YGOPRODeck API                               │
│  cross-cutting: security (OAuth2 resource server) · tracing · caching · errors     │
└────────────────────────────────────────────────────────────────────────────────────┘
      │ JPA + Flyway        │ pgvector         │ cache        │ OTLP          │ OIDC
   PostgreSQL ──────────────┘               Redis       tracing UI       Keycloak
```

| Module | What it does |
|---|---|
| `catalog` | Downloads cards, stores them, searches them |
| `deck` | Deck aggregate, rules, `.ydk` import and export, ownership |
| `analysis` | Stats and the synergy graph |
| `assistant` | Agent flows and the change-approval flow |
| `mcp` | Thin adapters that expose the other modules as tools |
| `common` | Errors, security config, observability |

### Tech stack

**Decided** *(Claude's calls, open for review)*

| Area | Choice | Why |
|---|---|---|
| Language | Java 25 LTS | Jacob's decision. It's the current LTS, and Spring Boot 4 and Spring AI 2.x officially support it. JDK 27 was rejected: it isn't LTS, and it's outside Spring Boot's supported range. |
| Framework | Spring Boot 4.x (newest stable) with Spring AI 2.x | Spring AI 2.x is built for Boot 4. Pin both, and confirm on start.spring.io in week 1. |
| Build | Maven | Jacob already knows it |
| Web | Spring MVC, not WebFlux | Easier to learn and debug. Reactive programming is a separate topic, and virtual threads cover concurrency here. |
| Database | PostgreSQL with pgvector, Flyway migrations, JPA set to `validate` | One database for both relational data and vectors |
| Sign-in | Keycloak in Docker for OIDC, Spring Security as an OAuth2 resource server | Teaches standard OAuth2 rather than Cognito-specific setup, and it's free and local |
| Testing | JUnit 5, AssertJ, Mockito, Spring test slices, Testcontainers, WireMock (for the card API) | |
| Resilience | Resilience4j for timeouts, retries and circuit breakers | Around the card API and the LLM |
| LLM | Claude through Spring AI's Anthropic integration, using a current Sonnet-class model | Jacob's decision. Confirm the exact model ID when wiring it up. |
| Web UI | A small single-page app in plain JavaScript, served by the Spring Boot app as static files. Sign-in through Keycloak with Authorization Code + PKCE. | Jacob already wrote plain JS for Family Foodie Book. Serving it from the app needs no extra hosting. PKCE is the standard browser sign-in flow and a common OAuth2 interview topic. |
| API docs | springdoc-openapi (Swagger UI) | |
| Caching | Redis | |
| Tracing and metrics | Micrometer with OpenTelemetry, sent to Jaeger or Grafana's all-in-one container | |
| Local stack and CI | Docker Compose, GitHub Actions | CI runs from week 1 |
| Repo and tickets | Public GitHub repo from day one. GitHub Issues are tickets, and every change goes through a pull request. | |

**Left to the builder** (decided during the work, ideally with an ADR)
- **Embedding model:** a local model (free, no account) or a hosted embeddings API. Decide after a 1-hour spike in week 3.
- **Tracing UI:** Jaeger or the Grafana all-in-one container.
- **Spring Modulith:** whether to use it to enforce module boundaries. A stretch goal in week 5.
- Endpoint paths, DTO shapes, package layout inside modules, and the exact MCP tool names.

---

## 8. Schedule

Each week ends with a **demo milestone**: something merged and runnable. Interview questions listed are samples. Each ticket adds its own.

### Week 0 (Dec 1, about 2 hours, counted in week 1): setup
- Install and check: JDK 25, IntelliJ, Docker Desktop with WSL2, Git, the `gh` CLI.
- Create the repo at a plain path and push to GitHub.
- Add the `CLAUDE.md` working agreement, plus issue and pull-request templates.
- Start the interview bank (`docs/interview-bank.md`) and a learning journal.

### Week 1 (Dec 1–7): Spring fundamentals and the card catalog
- **Build:**
  - Generate the project.
  - Run Postgres in Docker Compose.
  - CI: GitHub Actions runs `mvn verify`.
  - Ingest cards with a REST client: one bulk download, upserts that are safe to repeat, timeouts and retries, and a manual trigger plus a weekly schedule.
  - `GET /cards` search with filters and pagination.
  - DTOs, not entities, in API responses.
  - Global error handling with ProblemDetail.
- **Tests:**
  - Unit tests for the mapping.
  - `@DataJpaTest` with Testcontainers.
  - WireMock for the card API.
- **Concepts:**
  - Dependency injection and beans
  - Auto-configuration
  - Profiles and configuration properties
  - The JPA entity lifecycle
  - The N+1 query problem
  - How the layers fit together
- **Demo:** `docker compose up`, then search 12,000+ cards in Swagger.
- **ADR:** why a modular monolith.
- **Interview questions:**
  - "What happens when a Spring Boot app starts?"
  - "Constructor or field injection, and why?"
  - "What's N+1, and how do you fix it?"
  - "Why not return entities from controllers?"

### Week 2 (Dec 8–14): decks, rules and security
- **Build:**
  - Deck aggregate: Deck and DeckEntry, with a section and a quantity.
  - `DeckRule` strategy classes and a legality report.
  - `.ydk` import and export.
  - Rule-based stats and the synergy graph.
  - Keycloak in Compose and Spring Security as a resource server.
  - Users can only see and change their own decks: method security, with correct 401 and 403 responses.
  - Optimistic locking with `@Version`.
- **Review exercise:** Jacob reviews Claude's planted-problem pull request #1.
- **Concepts:**
  - `@Transactional`: propagation, and the self-invocation trap
  - Optimistic vs pessimistic locking
  - Bean Validation vs domain rules
  - OAuth2 and OIDC flows, and how a JWT is checked
- **Demo:** a signed-in user imports a `.ydk` and gets a legality report, stats and a synergy graph.
- **ADRs:**
  - Why PostgreSQL
  - Why Keycloak
  - How the deck rules are designed
- **Interview questions:**
  - "401 vs 403?"
  - "Explain how `@Transactional` works under the hood."
  - "How would you add a new deck rule without touching existing code?"

### Week 3 (Dec 15–21): MCP server and semantic search
- **Build:**
  - Add Spring AI's MCP server.
  - Expose read-only tools: search cards, get card, validate deck, deck stats, list my decks.
  - Connect a real MCP client.
  - Require auth on the MCP endpoint. Tools act **as the signed-in user** (identity propagation), and read and write tools are separated (least privilege).
  - Embedding spike, then card-text embeddings in pgvector and a "find similar cards" tool.
- **Concepts:**
  - What MCP is: tools, resources, prompts and transports
  - Good tool design: narrow, typed and well described
  - Embeddings and cosine similarity
- **Demo:** ask Claude Desktop "what legal cards work well with Dark Magician?" and watch it call your tools.
- **ADR:** which embedding model, and why.
- **Interview questions:**
  - "What is MCP, and why would a company put a gateway in front of MCP servers?"
  - "How do you secure tool calls?"

### Week 4 (Dec 22–28, holiday week): the assistant and orchestration
- **Build:**
  - An assistant endpoint using Spring AI's chat client with Claude and tool calling, with two flows: **strengthen** and **counter**.
  - Combine rule-based and semantic synergy.
  - **Approval flow:** the assistant proposes a change set, and nothing changes until the user approves it (a human in the loop).
- **Guardrails:**
  - A maximum number of tool-call rounds
  - Timeouts, and retries with backoff
  - Structured output
  - Token-usage logging
- **Testing:**
  - A mocked chat model in tests.
  - An evaluation set of about 10 sample decks to check suggestions are legal and explained.
- **Review exercise:** planted-problem pull request #2.
- **Demo:** "strengthen my deck" returns legal, explained swaps, and Jacob approves them. "Counter this deck" returns a side-deck plan.
- **ADR:** how the approval flow is designed.
- **Interview questions:**
  - "Walk me through a tool-calling loop."
  - "How do you test something that doesn't give the same output every time?"
  - "How do you handle LLM failures?"

### Week 5 (Dec 29 – Jan 4, holiday week): production polish
- **Build:**
  - Redis caching for card lookups and similarity results, with a time-to-live and clearing on ingest.
  - Tracing across HTTP, tools and LLM calls. Metrics for LLM latency, tokens and tool calls.
  - JSON logs that include trace IDs.
  - Rate limiting on the assistant endpoint to control cost.
  - A Docker image and the full Compose stack.
- **Review exercise:** planted-problem pull request #3.
- **Concepts:**
  - Cache invalidation
  - How trace context passes between services
  - RED metrics (rate, errors, duration)
  - Keeping secrets out of the repo
- **Demo:** one assistant request visible end to end in the tracing UI.
- **ADR:** caching strategy.
- **Interview questions:**
  - "What would you alert on for an AI service?"
  - "When does caching hurt you?"

### Week 6 (Jan 5–11): minimal web UI
- **Build:**
  - A small single-page app served by the Spring Boot app.
  - Sign-in through Keycloak with Authorization Code + PKCE.
  - Card search, a deck builder with `.ydk` import, and the legality report and analysis.
  - An assistant chat panel with an **Approve** button for proposed changes.
  - Card text only, no images.
- **Who writes what:** Claude may write layout and styling. Jacob writes the sign-in flow and the API calls.
- **Stretch (only if on schedule):**
  - Spring Modulith boundaries.
  - Kubernetes manifests for a local cluster.
  - A deployment.
- **Concepts:**
  - Authorization Code + PKCE, and why browser apps can't keep a client secret
  - Same-origin policy and CORS
  - Where a browser app should keep its tokens
- **Demo:** the whole product in a browser: sign in, import a deck, ask the assistant, approve a change.
- **Interview questions:**
  - "Why does a browser app use PKCE?"
  - "Where would you store tokens in a browser, and what are the risks?"

### Week 7 (Jan 12–18): interview readiness
- **Finish:**
  - README, architecture diagram and final ADRs.
  - Demo video.
  - Resume bullets.
- **Mock interviews (scored):**
  - Spring technical
  - System design: "Design an MCP gateway for an enterprise," taken straight from the example posting
  - Project deep-dive
  - Behavioral questions with STAR stories from on-call and VIP support
- **Positioning:** how to talk about the "5+ years" requirement honestly.
- **Demo video:** recorded from the web UI.

### Buffer (Jan 19 until the interview)
More mock interviews, and fixing the weak spots they reveal.

---

## 9. Cut line

If the retro shows we're behind, drop items **in this order:**
1. Stretch items (Kubernetes, deployment, Modulith).
2. Web UI scope: keep sign-in, card search and the deck view, and drop the assistant chat panel.
3. The approval flow. The assistant stays read-only and only suggests.
4. Redis. Explain the caching design in the interview instead.
5. Depth of the counter feature. Keep "strengthen."

**Never cut:**
- Tests and CI
- The week 1–2 Spring core
- Security
- The read-only MCP tools
- One working assistant flow
- Tracing
- README and ADRs
- Week 7 prep

---

## 10. Risks

| Risk | Mitigation |
|---|---|
| Scope is too big for about 140 hours | The cut line, weekly retros, and comparing estimates to actuals |
| The web UI eats backend time | It gets its own week (6), Claude may write layout and styling, and its scope is second on the cut line |
| Claude ends up writing the project | The `CLAUDE.md` rules, the hint ladder, and the "defend" step after every merge |
| LLM cost | A spending cap, a mocked model in tests, caching and rate limiting |
| The card API changes or is down | Data is stored locally after ingest, and tests use WireMock |
| Spring AI version churn | Pin versions and read the docs for that version |
| Holiday weeks slip | The cut line, and the buffer week |
| Burnout | The pace check at each retro. A missed week is a scope cut, not a debt to pay back. |
| A recruiter filters on years of experience | Can't be fixed by this plan. Week 7 works on honest positioning. |

---

## 11. Calls Claude made (for Jacob to check)

- **Code location:** at a plain path like `C:\dev\<name>`, not under `C:\BRIDGE THE GAP!`, because `!` in a path can break Java tooling.
- **Format:** TCG Advanced only.
- **Build and web:** Maven and Spring MVC.
- **Database:** PostgreSQL with pgvector, so one database holds both card data and vectors.
- **Sign-in:** Keycloak for OIDC, not reusing Cognito.
- **Repo:** public on GitHub from day one, so the commit history shows steady work.
- **Scope:** Kubernetes and public deployment are stretch goals only.
- **Review practice:** planted-problem pull requests so Jacob practices reviewing code.
- **AI-generated code:** the repeats rule for when Claude may generate code.
- **Web UI:** plain JavaScript served by the Spring Boot app, sign-in with Authorization Code + PKCE, and Claude may write layout and styling.
- **Schedule:** the extra time from a late-January interview goes to a UI week and a buffer, not to more backend scope.

---

## 12. Decisions Jacob made

- **LLM:** the Claude API, pay-as-you-go with a spending cap.
- **Frontend:** a minimal web UI, in week 6.
- **Project name:** YuGiOhPartner, kept knowing it uses Konami's trademark. The README disclaimer, and having no official images or logos, offset that.
- **Java version:** Java 25 LTS, not JDK 27 (not LTS and not supported by Spring Boot) or 21.
- **Interview timing:** late January (after the 20th). That leaves room for a UI week and a buffer of 1–2 weeks.
