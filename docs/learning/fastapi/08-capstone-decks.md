# 8. Capstone: decks

This chapter has **no example code**. You've seen every pattern you need. Now you design and build a feature from a spec, the way you would at work. When it's done, open a PR and ask me for a review (Must fix / Consider).

## The feature

A user can create a deck, add cards to its Main, Extra, and Side sections, and see whether the deck is legal in the TCG Advanced format, with **every** problem listed.

## The rules (TCG Advanced)

Check these against Konami's official rules before you code them. Don't trust any one source, this guide included:

- Main Deck: 40 to 60 cards.
- Extra Deck: 0 to 15 cards.
- Side Deck: 0 to 15 cards.
- At most 3 copies of a card **with the same name**, counted across Main + Extra + Side together.
- The current TCG list overrides that: Forbidden = 0 copies, Limited = 1, Semi-Limited = 2.
- Fusion, Synchro, Xyz, and Link monsters go in the Extra Deck, never in the Main Deck. The Side Deck may hold any card.

## Suggested API

| Method and path | What it does |
|---|---|
| `POST /decks` | Create an empty deck with a name |
| `GET /decks/{deck_id}` | The deck, its cards by section, and its legality |
| `PUT /decks/{deck_id}/cards/{card_id}` | Set a card's quantity in one section (body: section and quantity; 0 removes it) |
| `GET /decks/{deck_id}/legality` | Only the legality report |
| `DELETE /decks/{deck_id}` | Delete the deck |

You may change this. If you do, write down why.

## Design questions: answer these in writing first

Put your answers in an ADR (`docs/adr/0002-deck-model.md`) before you write any code:

1. **Data model.** `decks`, plus a link table between decks and cards that carries `section` and `quantity`. Which existing example has that same shape? What's the primary key of the link table? Which database constraints can protect your data even if the code has a bug (`CheckConstraint`, unique keys)?
2. **Illegal decks.** A deck under construction is illegal almost all the time. Should saving an illegal deck be refused (422), or saved and reported (200 plus a list of problems)? Why?
3. **Store or compute?** Should legality be stored in a column or calculated on every read? What happens to your answer when the ban list changes?
4. **Problem format.** Plain strings like `roster_problems` returns, or objects with a `code` (such as `MAIN_DECK_TOO_SMALL`) plus a message? Who uses each part?
5. **Ownership.** There are no user accounts yet (chapter 9). What do you do about deck ownership for now, and what will have to change later?

## How to build it

1. **Start with legality, test-first.** Write `deck_problems(...)` as a **pure function**: plain data in, a list of problems out. No session, no FastAPI. Write the parametrized tests from the rules list *before* the code. Then make them pass. This is test-driven development, and it's the easiest part of this project to do that way.
2. Models and a reviewed migration.
3. The service: load the deck with `selectinload`, build the plain data, call `deck_problems`.
4. The router, schemas, and API tests against Postgres.

## Done when

- [ ] The ADR is written in your own words.
- [ ] Unit tests cover every rule, including cards that break several rules at once.
- [ ] API tests cover create, add, remove (quantity 0), not found, a legal deck, and an illegal deck.
- [ ] Migration reviewed; `alembic check` is clean.
- [ ] CI is green, and you can explain every line in the PR without notes.

## Check yourself (interview practice)

1. Walk through a `PUT /decks/1/cards/89631139` request, from Uvicorn to the database and back. Name every layer.
2. Why is legality a pure function? What would testing it look like if it weren't?
3. Which constraint in your schema would catch a bug in your service code?
4. A user adds the same card to Main and Side. Where in your code is the 3-copy rule checked, and how did you test it?
