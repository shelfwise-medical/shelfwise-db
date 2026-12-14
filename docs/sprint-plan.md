# Sprint plan

Back to the [README](../README.md)

**Presentation: Thursday, 17 December 2026.** We meet every **Monday**; each sprint ends at the Monday meeting, where every member shows what they merged.

| Sprint | Dates | Goal |
|---|---|---|
| **Sprint 1** | Thu 26 Nov → **Mon 30 Nov** | Foundations: repo, schema v1, generator v1, definitions agreed |
| **Sprint 2** | Thu 3 Dec → **Mon 7 Dec** | It works: agreed rules, schema v2, idempotent ingestion, triggers, the first query answers |
| **Sprint 3** | Thu 10 Dec → **Mon 14 Dec** | It is integrated and measured: one build, benchmark, indexes, cold-chain incident, interface |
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

## Sprint 3: It is integrated and measured (Thu 10 Dec → Mon 14 Dec)

**Goal:** one integrated system first (every trigger on one build, the agreed rules in the query and in picking), then a number behind every decision, and the story's incident replayed live.

Sprint 2 closed on 7 December with explicit carry-over ([evidence review](meetings/2026-12-07.md)); 8 and 9 December were used for the acceptance review (T-25) and this plan. **Every package, dependency and acceptance line is in the [backlog](backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec).** Set by Roberto (Product Owner) on 9 December; owners raise needed changes in their issue; Leviscus turns it into issues and tracker items.

| Milestone | Dates | Done when |
|---|---|---|
| **M1 Integration** | Thu 10 → Fri 11 | PRs #57, #56, #16 merged; one build with every trigger; reservation and picking rules fixed; small and full load twice, 0 rejected, expected answer keys |
| **M2 Proof and hardening** | Sat 12 | Index before/after, injection self-test, concurrency, reliability, incident replay, lifecycle test |
| **M3 Consolidation** | Sun 13 | Named queries file, final interface, final ER diagram, report sections, final demo plan; mid-sprint review notes |
| **Freeze** | **Mon 14** | Acceptance review, feature freeze, first timed rehearsal (no video: plan B screenshots) |

| Member | Packages | By Monday 14 Dec |
|---|---|---|
| Leviscus | T-42, T-44, T-48 | Report skeleton and final edit; decision record and evidence links; issues and tracker for this plan |
| Erick | T-27, T-06, T-39, T-22 | PR #57 merged with one definition per trigger and the movement index; constraint tests; final ER diagram and 3NF rationale |
| Roberto | T-28, T-34, T-35, T-45, T-47 | Integrated build and checks; concurrency test and engine decision; reliability tests; Sprint 3 reviews |
| Anshpreet | T-30, T-36, T-37, T-22 | Atomic picking; full lifecycle and cancellation; FEFO pick list |
| Chengpu | T-26, T-04, T-12, T-13, T-38, T-22 | Decision D; excursion and audit triggers merged; incident replay and recall queries |
| Smit | T-29, T-31, T-32, T-40 | Reservation rule fixed; index proof; injection self-test; `queries/queries.sql` |
| Chanbopha | T-33 | Final benchmark under the final rules, with a recommendation; slides and timekeeping at rehearsals and the fair |
| Ian | T-41, T-43, T-46 | Final Datasette interface; demo driver and playbook review; rehearsal 1 |
| Everyone | report sections, T-49 | Own report section by Sun 13; reflection by Wed 16 |

## Final sprint: Present (Mon 14 Dec → Thu 17 Dec)

| Day | What |
|---|---|
| Mon 14 Dec | Acceptance review (T-45), **feature freeze**: nothing new after this, only fixes. Rehearsal 1 with a timer, two rounds with a reset (T-46; no video, see the [playbook](playbook.md)) |
| Tue 15 Dec | Fix what the rehearsal showed; fresh-clone verification of the frozen `main` (T-47); rehearsal 2 at 19:00, online |
| Wed 16 Dec | README final (T-48); every member can explain their part and answer "how do you know?"; reflections (T-49) |
| **Thu 17 Dec** | **Presentation** (table fair) |

## Rules for every sprint

- Work goes through a **branch and a pull request**; you can merge your own pull request, no approval required.
- **Weekly review:** Roberto reviews all merged work before each Monday meeting.
- Each member's work is committed from **their own account**.
- A task is **done** only when it is merged, it runs from a fresh clone, and its evidence (output, plan, timing) is committed.
- If you are blocked, say so in the group chat **the same day**, not at the Monday meeting.
