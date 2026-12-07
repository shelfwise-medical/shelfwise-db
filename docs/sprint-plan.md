# Sprint plan

Back to the [README](../README.md)

**Presentation: Thursday, 17 December 2026.** We meet every **Monday**; each sprint ends at the Monday meeting, where every member shows what they merged.

| Sprint | Dates | Goal |
|---|---|---|
| **Sprint 1** | Thu 26 Nov → **Mon 30 Nov** | Foundations: repo, schema v1, generator v1, definitions agreed |
| **Sprint 2** | Thu 3 Dec → **Mon 7 Dec** | It works: agreed rules, schema v2, idempotent ingestion, triggers, the first query answers |
| **Sprint 3** | Mon 7 Dec → **Mon 14 Dec** | It is measured: benchmark, indexes, cold-chain incident, interface |
| **Final sprint** | Mon 14 Dec → **Thu 17 Dec** | Freeze, rehearse, present |

## Sprint 1: Foundations (Thu 26 Nov → Mon 30 Nov)

**Goal:** everyone can clone the repo and run something; the data model and the key definitions are agreed.

| Member | Deliverable by Monday 30 Nov |
|---|---|
| Leviscus | Repo rules active (`main` protected), issues and project board created, meeting notes template |
| Erick | `schema/schema.sql` v1 + ER diagram (Mermaid), reviewed by the team |
| Roberto | `uv` project set up; `generator/generate.py` v1 (small seeded dataset that loads into schema v1) |
| Anshpreet | Order lifecycle rules written down: allowed status transitions and what "allocated" means |
| Chengpu | Cold-chain rules written down: sensor reading format, excursion definition, quarantine and release |
| Smit | Precise definition of "safe available stock" + first draft of the first query on paper |
| Chanbopha | Benchmark plan: the two designs, what to measure, how many runs |
| Ian | Datasette runs on the database from the generator; list of the 3 to 5 views the demo needs |

**Outcome:** closed asynchronously on 1 December (the meeting did not take place): 1 item done, 3 in review, 4 in progress. See the [close-out](meetings/2026-11-30.md). Open items are carried into Sprint 2 as packages T-00 to T-04 and T-26.

## Sprint 2: It works (Thu 3 Dec → Mon 7 Dec)

**Goal:** the shared business rules are agreed first, then everything is built on them: schema v2, idempotent ingestion, the integrity triggers, and a first query whose answer matches the generator's answer key. In parallel, the Module 7 documents start.

**Every work package (owner, deliverable, acceptance line, due date) is in the [backlog](backlog.md); the Module 7 mapping is in [requirements.md](requirements.md).** Reference the package ID in commits and pull requests.

### Order of work

1. **Thu 3 to Fri 4: agree the rules** (T-01 to T-04). Picking/reservation and the expiry boundary are already agreed in practice by Smit and Anshpreet and only need recording; quarantine granularity and the excursion policy need Erick and Chengpu.
2. **Sat 5: schema v2** (T-05), which needs the decisions.
3. **Sat 5 to Mon 7: build on schema v2:** ingestion (T-07 to T-09), triggers (T-10 to T-13), first query (T-14, can start right away), benchmark (T-16, T-17), interface (T-18).
4. **Sun 6: weekly review** (T-25), so problems are known before Monday.
5. **Mon 7: Sprint 2 review**, then Sprint 3 is detailed.

### Per member

| Member | Packages | Deliverable by Monday 7 Dec |
|---|---|---|
| Leviscus | T-20, T-21, T-22 | `docs/team.md`; board and decision record updated; `docs/ai-log.md` with entries from everyone |
| Erick | T-03, T-05, T-06 | Quarantine-granularity decision; schema v2; constraint tests with exact errors |
| Roberto | T-00, T-07, T-08, T-09, T-23, T-24, T-25 | Generator v1.1 merged; raw CSV files; `ingest.py` run twice without duplicates; generator on schema v2; `docs/charter.md`; this plan; weekly review |
| Anshpreet | T-01, T-10, T-11 | Picking decision recorded; no-negative-stock trigger; status-transition trigger, with tests |
| Chengpu | T-04, T-12, T-13 | PR #16 merged; excursion trigger that quarantines the affected stock; audit trail, with tests |
| Smit | T-02, T-14, T-15 | Expiry decision recorded; first query on the agreed rules matching the answer key; baseline plan and timing on the full dataset |
| Chanbopha | T-16, T-17 | Prediction committed before measuring; both stock designs timed on the full dataset |
| Ian | T-18, T-19 | First query as a canned query in Datasette; demo plan v0 |
| Everyone | T-22, T-26 | At least one AI-log entry each; setup checkboxes ticked |

### Definition of done for Sprint 2

- On a fresh clone: `uv sync`, the generator and `ingest.py` (twice) run without errors, on schema v2.
- The first query returns exactly the generator's answer key, and after the excursion trigger runs, the Monday insulin order is short by 40.
- Every trigger and constraint has a test that shows it rejecting bad data, with the exact error committed.
- `docs/team.md`, `docs/charter.md`, `docs/requirements.md`, `docs/backlog.md` and `docs/ai-log.md` are merged.

**Sprint 2 outcome (7 December):** reporting period closed with carry-over; full definition of done not met. See the [Sprint 2 evidence review](meetings/2026-12-07.md) for independent tests, issue statuses and proposed integration priorities.

## Sprint 3: It is measured (Mon 7 Dec → Mon 14 Dec)

**Goal:** every decision has a number behind it, and the story's incident can be replayed in the demo.

| Member | Deliverable by Monday 14 Dec |
|---|---|
| Leviscus | Decision record complete; reflections and evidence links checked; presentation outline |
| Erick | Final ER diagram matching the real schema; explanation of each normal form decision |
| Roberto | Concurrency test (several writers at once: how often `database is locked`?), which decides SQLite vs. PostgreSQL; nightly Parquet export |
| Anshpreet | FEFO picking query (first expiring, first out); full lifecycle tested from created to shipped |
| Chengpu | Replay of the story's incident: excursion → quarantine → the picker cannot pick that batch; recall query (who received a batch) |
| Smit | Indexes chosen and justified with plans and timings (median of 5, interleaved) |
| Chanbopha | Final benchmark: read speed, write cost and storage of both designs; recommendation with numbers |
| Ian | Interface complete; demo script with timings; backup screenshots in case the live demo fails |

## Final sprint: Present (Mon 14 Dec → Thu 17 Dec)

| Day | What |
|---|---|
| Mon 14 Dec | **Feature freeze:** nothing new after this meeting, only fixes. Full rehearsal with a timer |
| Tue 15 Dec | Fix what the rehearsal showed; clean rebuild on a fresh clone to prove reproducibility |
| Wed 16 Dec | Second rehearsal; every member can explain their part and answer "how do you know?" |
| **Thu 17 Dec** | **Presentation** |

## Rules for every sprint

- Work goes through a **branch and a pull request**; you can merge your own pull request, no approval required.
- **Weekly review:** Roberto reviews all merged work before each Monday meeting.
- Each member's work is committed from **their own account**.
- A task is **done** only when it is merged, it runs from a fresh clone, and its evidence (output, plan, timing) is committed.
- If you are blocked, say so in the group chat **the same day**, not at the Monday meeting.
