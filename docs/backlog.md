# Backlog

**Status — 31 December 2026:** The 22 December reconciliation and subsequent issue closures supersede the earlier pending rows. [#82 / T-49](https://github.com/shelfwise-medical/shelfwise-db/issues/82) is the only open issue; see the [current contribution and reflection status](team.md#reflection-and-contribution-status--31-december-2026). The dated planning and acceptance snapshots remain historical.

Back to the [README](../README.md) · [Sprint plan](sprint-plan.md) · [Requirements](requirements.md)

Work packages of **at most half a day**, as the Module 7 brief asks. Each item names the delivery it serves, one owner and one acceptance line. **Reference the item in your commits and pull requests** (for example `T-09: idempotent ingest`), so the history shows who did what.

**Deliveries** (Module 7): **Slice** = schema, ingestion, headline query and interface working end to end · **Proof** = query plans, timings, benchmark, injection test · **Integrity** = constraints and triggers that reject bad data · **Docs** = the Module 7 documents.

**Status:** `todo` · `doing` · `review` · `done`. A package is `done` only when it is merged, runs from a fresh clone, and its evidence is linked.

## Sprint 1 (closed 30 November; carried over)

| ID | Delivery | Owner | Work package | Acceptance | Status |
|---|---|---|---|---|---|
| T-00 | Slice | Roberto | Generator v1.1: pick movements for picked/packed orders, expiry after the reference date, fresh-clone evidence | Small and full runs from a fresh clone, internal checks PASS, receipts in `generator/evidence/` | done (PR #25, closed #9) |

## Sprint 2: It works (Thu 3 Dec → Mon 7 Dec)

### Step 1: agree the shared rules (by Friday 4 December)

Nothing else is built on a rule that is still open. Each decision is recorded as a row in [decision-record.md](decision-record.md) by its owner, with the names of the people who agreed.

| ID | Delivery | Owner | Agree with | Work package | Acceptance | Due |
|---|---|---|---|---|---|---|
| T-01 | Integrity | Anshpreet | Smit, Roberto, Erick | **Decision A, picking and reservation:** only `allocated` orders reserve stock; `allocated → picked` writes the pick movements in the same transaction | Row in the decision record marked *agreed*, with names | Thu 3 Dec |
| T-02 | Integrity | Smit | Anshpreet, Erick, Chengpu | **Decision B, expiry boundary:** a batch is eligible only if `expiry_date > :as_of_date` | Row marked *agreed*; `queries/definitions.md` updated | Thu 3 Dec |
| T-03 | Integrity | Erick | Chengpu (Smit, Anshpreet consulted) | **Decision C, quarantine granularity:** whole batch or only the stock in the affected room. Use the generator's example: 3 cold room 2 batches also have stock in another room (full dataset) | Row marked *agreed*, with the schema change it needs | Fri 4 Dec |
| T-04 | Integrity | Chengpu | Erick | **Decision D, excursion and release:** threshold, minimum duration, who releases a batch and how it is recorded | PR #16 updated to schema v1 names and merged; row marked *agreed* | Fri 4 Dec |

### Step 2: build on the agreed rules

| ID | Delivery | Owner | Work package | Acceptance | Due |
|---|---|---|---|---|---|
| T-05 | Integrity | Erick | **Schema v2:** the columns/tables from T-01 to T-04 (audit table, quarantine at the agreed level), plus the remaining `CHECK`s (`min_temp_c < max_temp_c`, date formats) | `schema/schema.sql` builds on a fresh database; `schema/notes.md` lists every change from v1 | Sat 5 Dec |
| T-06 | Integrity | Erick | **Constraint tests:** one bad `INSERT` per constraint, with the exact error | `schema/tests.sql` + committed output with every error message | Mon 7 Dec |
| T-07 | Slice | Roberto | **Raw data files:** the generator also writes the dataset as CSV files in `data/raw/` (the "real data" the ingestion reads) | Same seed gives byte-identical CSV files; files are git-ignored, the script is not | Sun 6 Dec |
| T-08 | Slice | Roberto | **`ingest.py`:** loads `data/raw/` into `shelfwise.db` with bound parameters and `UPSERT` on the natural keys (`source_ref`, `(location_id, ts)`) | Running it **twice** gives the same row counts (double-run output committed) | Mon 7 Dec |
| T-09 | Slice | Roberto | **Generator on schema v2:** adapt to T-05 the day it is merged | Internal checks PASS on schema v2, small and full | Mon 7 Dec |
| T-10 | Integrity | Anshpreet | **No negative stock:** `BEFORE INSERT` trigger on `stock_movement` that rejects a pick larger than the stock of that batch in that location | Test: a too-large pick is rejected with the trigger's message; the generated data loads without errors | Sun 6 Dec |
| T-11 | Integrity | Anshpreet | **Status transitions:** trigger that only allows the transitions in `integrity/order-rules.md` | Test: `created → shipped` rejected, `created → allocated` accepted | Mon 7 Dec |
| T-12 | Integrity | Chengpu | **Excursion trigger:** an `INSERT` into `sensor_reading` outside the agreed range quarantines the affected stock (T-03 level) | On the generated data: 11 batches quarantined (small), 96 (full); the Monday insulin order becomes short by 40 | Mon 7 Dec |
| T-13 | Integrity | Chengpu | **Audit trail:** every batch status change writes an audit row (old, new, who, when) | Test: quarantine and release each leave one audit row | Mon 7 Dec |
| T-14 | Slice | Smit | **First query on the agreed rules:** apply decisions A and B in `queries/first-query.sql` and `queries/definitions.md` | On generator v1.1, small: product 2 short by 32, product 7 by 50, product 8 by 20 (matches the generator's answer key) | Fri 4 Dec |
| T-15 | Proof | Smit | **Baseline plan and timing:** `EXPLAIN QUERY PLAN` and median of 5 timings of the first query on the **full** dataset, before adding indexes | Output committed in `docs/benchmarks/` | Mon 7 Dec |
| T-16 | Proof | Chanbopha | **Prediction:** write the numerical prediction (read, write, storage) for calculated vs. stored stock **before** measuring | Committed in [`docs/benchmarks/Plan&Report/benchmark_plan.md`](benchmarks/Plan%26Report/benchmark_plan.md), dated before T-17 | Thu 3 Dec |
| T-17 | Proof | Chanbopha | **Both stock designs and first timings:** design A sums movements, design B keeps a stock table updated by a trigger; time the first query on both, full dataset | Median and min-max of 5 interleaved runs in `docs/benchmarks/` | Mon 7 Dec |
| T-18 | Slice | Ian | **First query in Datasette:** a canned query in `interface/metadata.yml`, once T-14 is merged | `uv run datasette shelfwise.db -m interface/metadata.yml` shows the shortage list; screenshot committed | Sat 5 Dec |
| T-19 | Docs | Ian | **Demo plan v0:** `docs/demo-plan.md` with the Module 7 segments (story, live end-to-end, proof, integrity, discussion) and who presents each | Merged; every member has a segment | Mon 7 Dec |
| T-20 | Docs | Leviscus | **`docs/team.md`:** roles, pod leads, Product Owner, process keeper, and a contributions table per member (built, tested, reviewed, debugged, presented) | Merged and confirmed by every member in the group chat | Fri 4 Dec |
| T-21 | Docs | Leviscus | **Board and decision record:** Sprint 2 issues on the board; T-01 to T-04 recorded as *agreed* once confirmed | Board matches the backlog statuses on Monday | Mon 7 Dec |
| T-22 | Docs | Leviscus | **`docs/ai-log.md`:** template (what the AI produced, what was wrong, what we changed, evidence) and the first entries | Every member has at least one entry by Monday, including one rejected AI suggestion | Mon 7 Dec |
| T-23 | Docs | Roberto | **`docs/charter.md`:** organisation, 3-4 actors, workflows with states, 5-8 use cases as named queries, the slice, where the data lives, the cut list | Merged; the team agrees on the cut list | Sat 5 Dec |
| T-24 | Docs | Roberto | **`docs/requirements.md` and this backlog** | Merged with the Sprint 2 plan | Thu 3 Dec |
| T-25 | Docs | Roberto | **Weekly review:** check every merged package against its acceptance line | Review notes posted in each Sprint 2 issue before the Monday meeting | Sun 6 Dec |
| T-26 | Docs | Everyone | **Setup checkboxes:** Ian, Chanbopha and Chengpu tick the box in their `team/*.md` | All 8 boxes ticked | Thu 3 Dec |

## Sprint 2 close-out (7 December)

See the [evidence review](meetings/2026-12-07.md) for package-level outcomes and outstanding work. Original acceptance criteria and planned dates above are preserved. Incomplete work carries into Sprint 3; no unresolved package is treated as accepted solely because the sprint period ended.

[PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56) (T-04/T-12/T-13, 31 checks) and [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57) (T-06/T-10, 100 checks) are tested review candidates, not accepted work packages. Roberto has received the detailed planning handover; the refined Sprint 3 plan is below (set by the Product Owner on 9 December; owners raise needed changes in their issue).

## Sprint 2 acceptance review (T-25, 9 December)

Roberto checked every Sprint 2 package against its acceptance line, using the [evidence review of 7 December](meetings/2026-12-07.md) and new runs on a **fresh clone of `main` at `70916b5`** (generator, `ingest.py --rebuild`, `ingest.py` again, small and full). A package is `done` only if its acceptance line is met on `main`; everything else is carried into Sprint 3 under its **original ID**, or replaced by a new package where the scope changed.

| ID | Status | Evidence | In Sprint 3 |
|---|---|---|---|
| T-00, T-07, T-08, T-09 | done | PRs #25, #36, #41; fresh clone 9 Dec: answer key 2:32, 7:50, 8:20, FK check 0, `integrity_check` ok | T-28 (integrated build) |
| T-01, T-02, T-03 | done | Decisions A, B, C agreed in the [decision record](decision-record.md); #43, #47 | |
| T-04 | **open** | Decision D partly agreed (30 minutes); release and audit contract open; PR #16 not merged | carried, Thu 10 |
| T-05 | done | PR #39; date/time `CHECK` corrections still open in PR #57 | T-27 |
| T-06 | **open** | no `schema/tests.sql` on `main` | carried, Fri 11 |
| T-10 | done, two problems | Trigger merged (#53) and replay-safe in `schema/schema.sql`. **(1) Two copies:** the standalone `integrity/triggers.sql` still has the old version; installed over the schema's, the second load rejects 217 rows (small). PR #57 syncs it. **(2) Speed:** the trigger's lookup uses `ix_movement_location` (`EXPLAIN QUERY PLAN`), so it reads every movement of the room for each pick: `generator.py --full` went from about 3 s to **about 7 minutes** (one run). With an index on `stock_movement(batch_id, location_id)`: **35 s**, and the second full load takes 4.3 s with 0 rejected | T-27 |
| T-11 | done | PR #54, `integrity/tests-t11.out` | |
| T-12, T-13 | **open** | PR #16 open; tested candidate PR #56 (11 / 96 holds, insulin short by 40) not merged | carried, Fri 11 |
| T-14 | done | PRs #47, #52; small and full answer keys independently reproduced | |
| T-15 | done, superseded | Baseline (#48) predates the room-level filter (#52) | T-31 |
| T-16, T-17 | done (T-17 preliminary) | PRs #35, #49 | T-33 (final) |
| T-18, T-19 | done (T-19 is v0) | PR #55 | T-41, T-43 |
| T-20 | done | PR #44 | |
| T-21 | partly | Decision D still open | T-04, T-44 |
| T-22 | partly, 5 of 8 | Erick, Anshpreet, Chengpu have no entry yet | carried, Fri 11 |
| T-23 | done | PR #37; cut list recorded as a Product Owner decision on 17 Dec (T-45) | T-45 |
| T-24 | done | PR #26 | |
| T-25 | done late (due Sun 6) | this table | T-45 for Sprint 3 |
| T-26 | 7 of 8 | Chengpu's box is not ticked | carried, Thu 10 |

## Sprint 3: It is integrated and measured (Thu 10 Dec → Mon 14 Dec)

**Rule for this sprint:** integration first. Nothing in milestone 2 is measured on a query or schema that milestone 1 is still changing. **Mandatory requirements come before anything optional**; the cut and deferred items are listed at the end.

**Milestones** (adapted from Leviscus's proposal of 7 December; 8 and 9 December were used for the Sprint 2 review):

| Milestone | Dates | Done when |
|---|---|---|
| **M1 Integration** | Thu 10 → Fri 11 | PRs #57, #56 and #16 merged; one build installs schema and every trigger; reservation and picking rules fixed; small and full load twice with 0 rejected rows and the expected answer keys |
| **M2 Proof and hardening** | Sat 12 | Index before/after, injection self-test, concurrency test, reliability tests, incident replay, lifecycle test |
| **M3 Consolidation** | Sun 13 | Named queries file, final interface, final ER diagram, report sections, final demo plan; Roberto's mid-sprint review notes in every issue |
| **Freeze** | **Mon 14** | Acceptance review, **feature freeze**, first timed rehearsal, fallback video recorded |
| Final sprint | Tue 15 → Wed 16 | Fixes from the rehearsal only; fresh-clone verification; second rehearsal; reflections |
| **Presentation** | **Thu 17** | Table fair |

### M1 Integration (Thu 10 → Fri 11)

| ID | Delivery | Owner | Depends on | Work package | Acceptance | Due |
|---|---|---|---|---|---|---|
| T-27 | Integrity | Erick (Anshpreet reviews the trigger line) | | **Review and merge PR #57** (nine date/time `CHECK` corrections), keep **one definition per trigger** (the schema's, or one file the build loads, not both), and add the index `stock_movement(batch_id, location_id)` that the negative-stock trigger needs | Merged; `generator.py --full` and `ingest.py --rebuild` on the full data each finish in under a minute (today about 7 minutes in one run; 35 s with the index); a second load rejects 0 rows | Thu 10 |
| T-04 | Integrity | Chengpu (agree with Erick) | | **Decision D, carried:** 30 continuous minutes outside the product's range open a hold; only `quality` staff close it, as released or destroyed; what the audit row contains | Row in the decision record marked *agreed*, with names | Thu 10 |
| T-26 | Docs | Chengpu | | **Setup checkbox, carried** | Box ticked in `team/chengpu.md` | Thu 10 |
| T-12, T-13 | Integrity | Chengpu | T-04 | **Excursion and audit triggers, carried:** merge PR #56 into PR #16, then PR #16 into `main`; all triggers in `integrity/` | On the integrated build (T-28): 11 holds small, 96 full, one audit row per hold, the Monday insulin order short by 40 | Fri 11 |
| T-28 | Slice | Roberto | T-27; updated the day T-12 merges | **Integrated build:** `ingest.py --rebuild` builds from `schema/schema.sql` plus any trigger file that T-12 adds, in a fixed order, before loading; `ingest/check.py` checks small and full | Fresh clone: README's three commands build the database; two loads, 0 rejected; answer keys; holds once T-12 is merged; receipts in `ingest/evidence/` | Fri 11 |
| T-29 | Integrity | Smit (agree with Anshpreet) | T-27 | **Reservations on stock that became unsafe:** today 50 units reserved against 30 eligible units give −20 available (finding of 7 Dec). Decide the rule (a reservation counts only up to the eligible stock of its batch and room; the rest is reported as a shortage), record it, fix the first query | Fixture test with the 50 / 30 case; small and full answer keys unchanged; row in the decision record | Fri 11 |
| T-30 | Integrity | Anshpreet | T-27 | **Atomic picking (decision A):** `allocated → picked` writes the pick movements of its allocations in the same transaction and refuses held or expired stock | Test: the order and its movements change together or not at all; a pick from held stock is rejected with the message | Fri 11 |
| T-22 | Docs | Erick, Anshpreet, Chengpu | | **AI-log entries, carried** | One real entry each in `docs/ai-log.md`, with a rejected or corrected suggestion | Fri 11 |
| T-42 | Docs | Leviscus | | **Report skeleton:** `docs/report.md` with the five headings of Appendix C and the owner of each section (below) | Merged | Fri 11 |

### M2 Proof and hardening (Sat 12)

| ID | Delivery | Owner | Depends on | Work package | Acceptance | Due |
|---|---|---|---|---|---|---|
| T-31 | Proof | Smit | T-29 | **Index proof:** `EXPLAIN QUERY PLAN` before and after one index, median and min-max of 5 interleaved timings, full dataset. Either on the final first query, or on the negative-stock trigger's lookup found in the T-25 review (wrong index: about 7 minutes vs. 35 s for the full generator) | Plans and timings in `docs/benchmarks/`; the index is in `schema/schema.sql` | Sat 12 |
| T-32 | Proof | Smit | | **Injection self-test:** a string-built version of a named query returns every row for `' OR '1'='1`; the bound version returns none | Script and committed output in `docs/benchmarks/` | Sat 12 |
| T-34 | Proof | Roberto | T-28 | **Concurrency test:** sensor, picker and receiving writers at the same time; how often `database is locked`, with and without WAL and `busy_timeout` | Script and output; engine decision (SQLite or PostgreSQL) recorded in the decision record with the numbers | Sat 12 |
| T-35 | Integrity | Roberto | T-28 | **Reliability:** a missing file, a corrupt row and a cut-off last line are skipped and reported (rejects file), never half-loaded | Test script and output in `ingest/evidence/` | Sat 12 |
| T-36 | Integrity | Anshpreet | T-30 | **Full lifecycle and cancellation:** created → allocated → picked → packed → shipped; a cancelled picked order puts its stock back | Test and output in `integrity/` | Sat 12 |
| T-38 | Integrity | Chengpu | T-12 | **Incident replay and recall:** excursion → holds → insulin short by 40 → pick refused → quality releases or destroys; named queries `excursion_batches` (UC3) and `recall_trace` (UC4) | Replay script and output; both queries with bound parameters | Sat 12 |

### M3 Consolidation (Sun 13)

| ID | Delivery | Owner | Depends on | Work package | Acceptance | Due |
|---|---|---|---|---|---|---|
| T-33 | Proof | Chanbopha | T-29 | **Final benchmark:** calculated vs. stored stock under the final rules (both designs give the same answer), read, write and storage | Report with numbers and a recommendation; preliminary data kept separate | Sun 13 |
| T-37 | Slice | Anshpreet | T-30 | **`fefo_pick_list` (UC2):** batches and locations to pick for an order, first expiring first, never held or expired | Named query with bound parameters, test on the planted expiring batches | Sun 13 |
| T-39 | Docs | Erick | T-12 | **Final ER diagram and normalization rationale:** diagram matches schema v2 and the triggers; why each table is in 3NF; the one stored-stock decision links to T-33 | `schema/er-diagram.md`, `schema/notes.md` | Sun 13 |
| T-40 | Slice | Smit | T-29, T-37, T-38 | **`queries/queries.sql`:** every named query UC1 to UC7 with bound parameters, collected from their owners, each run once | File and one committed output per query | Sun 13 |
| T-41 | Slice | Ian | T-40 | **Final interface:** Datasette canned queries for UC1, UC3, UC4, UC6 and UC7 with parameters | `interface/metadata.yml`; one screenshot per query | Sun 13 |
| T-43 | Docs | Ian | | **Final demo plan, replaced after the professor's briefing of 10 Dec:** the minute-by-minute [playbook](playbook.md) (problem 1 min, two stories about 5 min, geek time 3 to 4 min), slides in `docs/slides/`, write forms and `demo/prepare.py`; Ian reviews it and drives the demo | Playbook merged; every member has a part and lines | Sun 13 |
| T-45 | Docs | Roberto | | **Sprint 3 reviews:** mid-sprint review Sun 13 (notes in every issue), acceptance review Mon 14 before the freeze; team confirms the charter cut list; one sentence on GoToSocial and Chatto in `requirements.md` (Appendix B) | Notes posted; cut list confirmation recorded in the charter | Mon 14 |

**Report sections (T-42), written by their owners by Sun 13:** story and contributions (Roberto, Leviscus) · schema (Erick) · ingestion (Roberto) · queries and index evidence (Smit) · security, integrity and evaluation (Anshpreet, Chengpu, Smit for injection, Chanbopha for the benchmark, Roberto for concurrency and reliability). Leviscus edits the whole report on Mon 14.

### Freeze, rehearse, present (Mon 14 → Thu 17)

| ID | Delivery | Owner | Work package | Acceptance | Due |
|---|---|---|---|---|---|
| T-44 | Docs | Leviscus | **Decision record and evidence links final:** A to D, engine decision (T-34), stock design (T-33); contributions table; every issue linked to its evidence | Merged | Mon 14 |
| T-46 | Docs | Ian (Chanbopha keeps time) | **Rehearsal 1** from the frozen `main`: two rounds with a reset between them. **No video at the table**; plan B is the step screenshots in `demo/screenshots/`. Rehearsal 2 runs the whole 15 minutes twice | Timed run notes | Mon 14 |
| T-47 | Slice | Roberto | **Fresh-clone verification of the frozen `main`:** three commands, small and full, every test script | Receipt in `ingest/evidence/` | Tue 15 |
| T-48 | Docs | Leviscus | **README final and rehearsal 2:** rebuild in three commands, no `.db`, credentials or personal data in Git | README merged; rehearsal 2 notes | Wed 16 |
| T-49 | Docs | Everyone | **`Reflections/ref07.md`** in each member's own portfolio | Linked in `docs/team.md` | Wed 16 |

### Deferred or cut (Product Owner decision, 9 December)

| Item | Decision | Why |
|---|---|---|
| Nightly Parquet export | **Deferred** to a stretch item for Roberto, only if T-34 and T-35 are done by Sat 12 | Not one of the seven must-haves; the charter says "only if measured to help", and no measurement asks for it |
| Backup and restore test | **Deferred**, same condition | Useful for reliability, but T-35 already covers the must-have |
| `app.py` | **Cut** | The brief accepts Datasette as the interface; parameters go through canned queries |
| Anything in the charter's cut list | **Cut** | Recorded as a Product Owner decision in T-45 (17 Dec) |

## Dated implementation status — 9 December 2026

The Sprint 2 acceptance table above is a historical review snapshot. This update records subsequent implementation progress; the Product Owner's Sprint 3 assignments, acceptance lines and deadlines are unchanged.

| Work package | Current evidence and status |
|---|---|
| T-27 | PRs #57/#83 merged; baseline full generation 38.268 s, rebuild 34.478 s, repeat 3.222 s, zero rejects. 94/94 focused and 27/27 integration checks. [#60](https://github.com/shelfwise-medical/shelfwise-db/issues/60) in Review, owner/PO acceptance pending. |
| T-26 | All eight setup checkboxes checked, including Chengpu's in PR #16. Grouped [#31](https://github.com/shelfwise-medical/shelfwise-db/issues/31) remains open for other work. |
| T-04/T-12/T-13 | PR #56 merged into #16, then main at `f609f09`. 31/31 + 32/32 checks; 11/96 holds, one opening audit per hold, insulin shortage 40, exact replay stability. Formal Decision D, broader audit contract and default integration acceptance pending. |
| T-28 | Merged implementation dependency handed over to Roberto in [#61](https://github.com/shelfwise-medical/shelfwise-db/issues/61#issuecomment-7554030459). Explicit activation full ingestion 73.132 s; performance requires investigation. Normal rebuild still pending. |
| T-42 | [PR #84](https://github.com/shelfwise-medical/shelfwise-db/pull/84) merged at `58dacbe`; [#75](https://github.com/shelfwise-medical/shelfwise-db/issues/75) closed. Five-heading report skeleton ready; owner sections due 13 Dec, final edit 14 Dec. |

All 23 new work packages T-27–T-49 map one-to-one to [issues #60–#82](https://github.com/orgs/shelfwise-medical/projects/1), with owners, due dates, dependencies and acceptance lines. This enables independent review and closure rather than holding multiple completed items inside a grouped issue. Existing carry-over issues #27/#28/#30/#31 remain in place to preserve history; T-49 is intentionally shared. See the [9 December handover](meetings/2026-12-09.md) for details.

## T-44 issue-to-evidence register — 10 December 2026

Snapshot against `5cfe3fd` and the issue reconciliation on 10 December; 39 tracked issues. Historical closure denotes completed or superseded sprint scope with remaining work carried forward. This is not a new PO acceptance review and does not claim that every criterion ran from a fresh clone. Preserve the approved backlog, dates and earlier evidence.

| Issue | Owner | Package / scope | Evidence status | Evidence / remaining requirement |
| --- | --- | --- | --- | --- |
| [#7](https://github.com/shelfwise-medical/shelfwise-db/issues/7) | Leviscus | Governance | Open; dated reconciliation | [PR #6](https://github.com/shelfwise-medical/shelfwise-db/pull/6); [Sprint 1 review](meetings/2026-11-30.md); [setup reconciliation](coordination/sprint1-issue-plan.md). Board-access confirmation not independently established. |
| [#8](https://github.com/shelfwise-medical/shelfwise-db/issues/8) | Erick | Schema v1 | Closed; superseded | [PR #4](https://github.com/shelfwise-medical/shelfwise-db/pull/4), [PR #39](https://github.com/shelfwise-medical/shelfwise-db/pull/39), Decision C; successor #62/#72. |
| [#9](https://github.com/shelfwise-medical/shelfwise-db/issues/9) | Roberto | Generator v1 | Closed | [PR #25](https://github.com/shelfwise-medical/shelfwise-db/pull/25); successor #61/#80. |
| [#10](https://github.com/shelfwise-medical/shelfwise-db/issues/10) | Anshpreet | Order rules | Closed; superseded | [PR #21](https://github.com/shelfwise-medical/shelfwise-db/pull/21), [PR #53](https://github.com/shelfwise-medical/shelfwise-db/pull/53), [PR #54](https://github.com/shelfwise-medical/shelfwise-db/pull/54); #63/#69/#70. |
| [#11](https://github.com/shelfwise-medical/shelfwise-db/issues/11) | Chengpu | Cold-chain policy | Closed; superseded | [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56), [PR #93](https://github.com/shelfwise-medical/shelfwise-db/pull/93); #71. |
| [#12](https://github.com/shelfwise-medical/shelfwise-db/issues/12) | Smit | Safe-stock draft | Closed; superseded | [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47), [PR #52](https://github.com/shelfwise-medical/shelfwise-db/pull/52), [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91); #62/#73. |
| [#13](https://github.com/shelfwise-medical/shelfwise-db/issues/13) | Chanbopha | Benchmark plan | Closed; superseded | [PR #19](https://github.com/shelfwise-medical/shelfwise-db/pull/19), [PR #35](https://github.com/shelfwise-medical/shelfwise-db/pull/35), [PR #49](https://github.com/shelfwise-medical/shelfwise-db/pull/49); #66. |
| [#14](https://github.com/shelfwise-medical/shelfwise-db/issues/14) | Ian | Initial interface | Closed | [PR #20](https://github.com/shelfwise-medical/shelfwise-db/pull/20), [PR #38](https://github.com/shelfwise-medical/shelfwise-db/pull/38); #74/#76. |
| [#27](https://github.com/shelfwise-medical/shelfwise-db/issues/27) | Leviscus | T-20/T-21/T-22 | Open, 2/3 | [PR #93](https://github.com/shelfwise-medical/shelfwise-db/pull/93); [AI log](ai-log.md), two individual entries outstanding. |
| [#28](https://github.com/shelfwise-medical/shelfwise-db/issues/28) | Erick | T-03/T-05/T-06/T-22 | Closed | [PR #39](https://github.com/shelfwise-medical/shelfwise-db/pull/39), [PR #89](https://github.com/shelfwise-medical/shelfwise-db/pull/89), [PR #92](https://github.com/shelfwise-medical/shelfwise-db/pull/92); 66/66 independently passed; count wording in open #96. |
| [#29](https://github.com/shelfwise-medical/shelfwise-db/issues/29) | Roberto | T-00/T-24/T-23/T-07–09/T-25/T-22 | Open, 6/8 | [PR #25](https://github.com/shelfwise-medical/shelfwise-db/pull/25), [PR #26](https://github.com/shelfwise-medical/shelfwise-db/pull/26), [PR #36](https://github.com/shelfwise-medical/shelfwise-db/pull/36), [PR #37](https://github.com/shelfwise-medical/shelfwise-db/pull/37), [PR #41](https://github.com/shelfwise-medical/shelfwise-db/pull/41), [PR #42](https://github.com/shelfwise-medical/shelfwise-db/pull/42), [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91); charter/cut-list and weekly issue review pending. |
| [#30](https://github.com/shelfwise-medical/shelfwise-db/issues/30) | Anshpreet | T-01/T-10/T-11/T-22 | Open, 3/4 | [PR #53](https://github.com/shelfwise-medical/shelfwise-db/pull/53), [PR #54](https://github.com/shelfwise-medical/shelfwise-db/pull/54); personal AI entry pending. |
| [#31](https://github.com/shelfwise-medical/shelfwise-db/issues/31) | Chengpu | T-26/T-04/T-03/T-12/T-13/T-22 | Open, 5/6 | [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56), [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86), [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91), [PR #93](https://github.com/shelfwise-medical/shelfwise-db/pull/93); personal AI entry pending, audit scope limited to holds. |
| [#32](https://github.com/shelfwise-medical/shelfwise-db/issues/32) | Smit | T-02/T-14/T-15/T-22 | Closed | [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47), [PR #48](https://github.com/shelfwise-medical/shelfwise-db/pull/48); AI Entry 004; #62/#64/#65/#73. |
| [#33](https://github.com/shelfwise-medical/shelfwise-db/issues/33) | Chanbopha | T-26/T-16/T-17/T-22 | Closed | [PR #35](https://github.com/shelfwise-medical/shelfwise-db/pull/35), [PR #49](https://github.com/shelfwise-medical/shelfwise-db/pull/49); AI Entry 005; #66. |
| [#34](https://github.com/shelfwise-medical/shelfwise-db/issues/34) | Ian | T-26/T-18/T-19/T-22 | Closed | [PR #55](https://github.com/shelfwise-medical/shelfwise-db/pull/55); AI Entry 006; #74/#76/#79. |
| [#60](https://github.com/shelfwise-medical/shelfwise-db/issues/60) | Erick / Anshpreet | T-27 | Merged, checked; owner/PO review | [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57), [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83); [receipt](../integrity/tests-t27.out), 94/94 focused + 27/27 integration (overlap). |
| [#61](https://github.com/shelfwise-medical/shelfwise-db/issues/61) | Roberto | T-28 | Closed; independent verification | [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86), [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91); [independent receipt](../ingest/evidence/T-28-independent-review-2026-12-10.md). Frozen-main acceptance #80. |
| [#62](https://github.com/shelfwise-medical/shelfwise-db/issues/62) | Smit / Anshpreet | T-29 | Pending | [Definitions](../queries/definitions.md); 50 reserved/30 eligible case; final rule, fixture and answer keys outstanding. |
| [#63](https://github.com/shelfwise-medical/shelfwise-db/issues/63) | Anshpreet | T-30 | Pending | [Order rules](../integrity/order-rules.md); atomic pick/status and held/expired refusal evidence outstanding. |
| [#64](https://github.com/shelfwise-medical/shelfwise-db/issues/64) | Smit | T-31 | Pending | [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83) lookup-plan foundation; controlled five interleaved before/after runs outstanding. |
| [#65](https://github.com/shelfwise-medical/shelfwise-db/issues/65) | Smit | T-32 | Pending | Bound vs naive injection test and receipt outstanding. |
| [#66](https://github.com/shelfwise-medical/shelfwise-db/issues/66) | Chanbopha | T-33 | Pending | [PR #49](https://github.com/shelfwise-medical/shelfwise-db/pull/49) preliminary; final equivalent-query comparison and recommendation depend on #62. |
| [#67](https://github.com/shelfwise-medical/shelfwise-db/issues/67) | Roberto | T-34 | Closed; contributor measurements | [PR #95](https://github.com/shelfwise-medical/shelfwise-db/pull/95); [concurrency evidence](../concurrency/README.md); SQLite decision recorded. |
| [#68](https://github.com/shelfwise-medical/shelfwise-db/issues/68) | Roberto | T-35 | Closed; independent suite passed | [PR #94](https://github.com/shelfwise-medical/shelfwise-db/pull/94); [receipt](../ingest/evidence/reliability-small-2026-12-10.txt); 53/53 local on `b4aeb2d`; regression on small/full still to repeat. |
| [#69](https://github.com/shelfwise-medical/shelfwise-db/issues/69) | Anshpreet | T-36 | Pending | [Order rules](../integrity/order-rules.md); full lifecycle/cancellation tests outstanding. |
| [#70](https://github.com/shelfwise-medical/shelfwise-db/issues/70) | Anshpreet | T-37 | Pending | FEFO named order query and planted-case test outstanding. |
| [#71](https://github.com/shelfwise-medical/shelfwise-db/issues/71) | Chengpu | T-38 | Pending | [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91) foundations; final incident replay and bound excursion/recall queries outstanding. |
| [#72](https://github.com/shelfwise-medical/shelfwise-db/issues/72) | Erick | T-39 | Open review | [PR #90](https://github.com/shelfwise-medical/shelfwise-db/pull/90) merged; [PR #96](https://github.com/shelfwise-medical/shelfwise-db/pull/96) open at `5a35a30`, 67/67 independently passed; normalization correction, compatibility and T-33 link outstanding. |
| [#73](https://github.com/shelfwise-medical/shelfwise-db/issues/73) | Smit | T-40 | Pending | All seven named queries/outputs depend on #62/#70/#71. |
| [#74](https://github.com/shelfwise-medical/shelfwise-db/issues/74) | Ian | T-41 | Pending | [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91), [PR #97](https://github.com/shelfwise-medical/shelfwise-db/pull/97) interface foundation; final query set and screenshots depend on #73. |
| [#75](https://github.com/shelfwise-medical/shelfwise-db/issues/75) | Leviscus | T-42 | Closed; report skeleton | [PR #84](https://github.com/shelfwise-medical/shelfwise-db/pull/84); [report](report.md); final section edit remains. |
| [#76](https://github.com/shelfwise-medical/shelfwise-db/issues/76) | Ian | T-43 | Merged playbook; review pending | [PR #97](https://github.com/shelfwise-medical/shelfwise-db/pull/97); [playbook](playbook.md); Ian review and independent story regression outstanding. |
| [#77](https://github.com/shelfwise-medical/shelfwise-db/issues/77) | Leviscus | T-44 | In preparation | [Decisions](decision-record.md), [contributions](team.md), this register; final #66 recommendation pending. |
| [#78](https://github.com/shelfwise-medical/shelfwise-db/issues/78) | Roberto | T-45 | Done | [PR #95](https://github.com/shelfwise-medical/shelfwise-db/pull/95) added Appendix B sentence; cut list recorded in the [charter](charter.md#agreement) as a Product Owner decision on 17 Dec. |
| [#79](https://github.com/shelfwise-medical/shelfwise-db/issues/79) | Ian | T-46 | Pending | [Playbook](playbook.md); two timed runs/reset/screenshots, no video; Chanbopha times, Leviscus records. |
| [#80](https://github.com/shelfwise-medical/shelfwise-db/issues/80) | Roberto | T-47 | Pending | Frozen-main fresh-clone receipts, small/full and all tests. |
| [#81](https://github.com/shelfwise-medical/shelfwise-db/issues/81) | Leviscus | T-48 | Pending | Final README and second rehearsal evidence. |
| [#82](https://github.com/shelfwise-medical/shelfwise-db/issues/82) | Everyone | T-49 | Pending | Individual `Reflections/ref07.md` and links in team record; internal 16 Dec target; final polishing deadline 9 Jan per TA briefing. |

**Current blockers:** T-29 is upstream of the final shortage query and T-33 benchmark; T-30/T-36/T-37 are upstream of atomic picking and FEFO; T-38 supplies incident/recall queries; two individual AI entries and charter/PO review remain. T-44 can be reviewed now, but final stock-design evidence must be added after T-33. The playbook is the current fair contract; end-to-end testing against the frozen main remains required.

## T-44 evidence register update - 14 December 2026

The 10 December register above remains a historical
snapshot. Merged implementation is distinguished from
issue closure and final acceptance.

| Issue / package | Updated evidence |
| --- | --- |
| #27 / T-22 | Anshpreet AI entry delivered in PR #107; Chengpu entry delivered in PR #120. |
| #30 | Closed; lifecycle and AI evidence delivered. |
| #60 / T-27 | PR #112 merged; [integrated receipt](../integrity/tests-t27.out); issue remains open. |
| #62 / T-29 | Closed; PRs #102/#103; all-held case fixed on 14 Dec (PR #117); [30/30 receipt](../integrity/tests-t29.out). |
| #63 / T-30 | Closed; PR #99; [23/23 receipt](../integrity/tests-t30.out). |
| #64 / T-31 | PR #104 merged; [index proof](benchmarks/IndexProof/index-proof-full.txt); owner closure pending. |
| #65 / T-32 | PR #104 merged; [injection evidence](benchmarks/Injection/injection-small.txt); owner closure pending. |
| #66 / T-33 | PR #106 merged; [final benchmark](benchmarks/Plan%26Report/benchmark_t33_report.md); calculated stock selected; owner closure pending. |
| #68 / T-35 | Small/full reliability regression 53/53 reported in PR #102. |
| #69 / T-36 | Closed; PR #100; [26/26 receipt](../integrity/tests-t36.out). |
| #70 / T-37 | Closed; PR #101; [15/15 receipt](../queries/tests-fefo-pick-list.out). |
| #71 / T-38 | Excursion and recall queries available in PR #105; final owner acceptance pending. |
| #72 / T-39 | PRs #96/#111 merged; [schema rationale](../schema/notes.md); owner closure pending. |
| #73 / T-40 | PR #105 merged; [named queries](../queries/queries.sql) and [outputs](../queries/outputs/); owner closure pending. |
| #74 / T-41 | PR #113 merged; [interface evidence](../interface/evidence/); owner closure pending. |
| #76 / T-43 | PRs #114/#115/#116 merged; [current playbook](playbook.md); rehearsal acceptance pending. |
| #77 / T-44 | PR #98 reconciles decisions, contributions and evidence. |
| #79 / T-46 | Full timed rehearsal including Q&A, deliberate failure and final phone recording per lecturer guidance. |
| #80 / T-47 | Frozen-main fresh-clone verification remains pending. |
| #81 / T-48 | Final README and rehearsal evidence remain pending. |
| #82 / T-49 | Anshpreet and Smit links delivered; see [reflection table](team.md#individual-reflections-t-49). |

Current remaining gates include owner acceptance,
final documentation,
frozen-main verification and rehearsals. The final
T-33 architecture decision is no longer a blocker.

## Final submission reconciliation — 22 December 2026

The historical sprint plans and evidence snapshots above remain intact. This is the post-fair reconciliation against `00f1b351` and actual repository artefacts; it does not rewrite issue history. The formal ILIAS submission deadline in Ulno's 20 December announcement is **8 January 2027 at 23:55**, superseding the earlier 9 January planning date.

| Open issue at review | Evidence-based disposition |
|---|---|
| #7 | Governance, eight issues and asynchronous [Sprint 1 review](meetings/2026-11-30.md) documented; all setup checkboxes checked. Process keeper confirmed on 22 December that all eight members accessed the GitHub project tracker. Eligible for closure after this reconciliation merges. |
| #27 | T-20 roles, T-21 decision record and all eight T-22 AI entries delivered; [team](team.md), [AI log](ai-log.md), [decisions](decision-record.md). Eligible for closure. |
| #29, #31 | Charter cut list agreed in #122; T-25 review recorded in earlier sprint history. Chengpu's final AI entry in #120 completes T-22; integrated cold-chain and hold audit checks passed. Reconcile grouped checklists using owner evidence. |
| #60 / T-27 | PR #112; 94/94 focused and 27/27 integrated checks rerun in [22 Dec source review](../ingest/evidence/source-snapshot-review-2026-12-22.md). Eligible for closure. |
| #64 / T-31, #65 / T-32 | [Index proof](benchmarks/IndexProof/index-proof-full.txt) and [injection proof](benchmarks/Injection/injection-small.txt); latest source repeat also passed. Eligible for closure. |
| #66 / T-33 | Final [benchmark and recommendation](benchmarks/Plan%26Report/benchmark_t33_report.md) plus revised answer equivalence following #117. Eligible for closure. |
| #71 / T-38 | Integrated UC3/UC4, tested SQLite incident replay and entry 013 in #120. Existing replay serves the same acceptance purpose; obsolete PostgreSQL script rejected. Eligible for closure with this documented scope adjustment. |
| #72 / T-39 | [ER diagram](../schema/er-diagram.md), [3NF notes](../schema/notes.md) and final T-33 decision; eligible for closure. |
| #73 / T-40 | Seven bound named queries and [committed outputs](../queries/outputs/); latest source 21/21 checks passed. Eligible for closure. |
| #74 / T-41, #76 / T-43 | Final named views and screenshots, [interface instructions](../interface/README.md), playbook and delivered pitch; PRs #113, #118, #123, #124. Eligible for closure. |
| #79 / T-46 | Process keeper confirmed on 22 December that two timed rehearsals were completed before the fair, the database was reset between runs and the screenshot fallback was checked. [Factual notes](meetings/2026-12-15.md); exact elapsed times not retained. Eligible for closure after this reconciliation merges. |
| #80 / T-47 | [Actual Python 3.14 fresh-clone receipt](../ingest/evidence/fresh-clone-2026-12-22.txt) records the selected verification suite and reachable interface; eligible for closure. |
| #81 / T-48 | PR #119 plus [rehearsal record](meetings/2026-12-15.md), final README and evidence index. Eligible for closure after this documentation merges. |
| #82 / T-49 | [Individual reflection links](team.md#individual-reflections-t-49), including Leviscus, Erick and Chengpu, Anshpreet and Smit. Remains shared until verified links are supplied by remaining authors. |

No new implementation was added during this documentation reconciliation. [Latest video](../demo/video/shelfwise-demo.mp4) is in the main README as requested by the professor.

**31 December status update:** Following the merge of PR #125, all 16 issues eligible for closure listed above were closed as completed. PR #126 subsequently linked Chanbopha's personal reflection. Six of eight reflection links are now recorded; Roberto's and Ian's links remain unconfirmed. Keep [#82](https://github.com/shelfwise-medical/shelfwise-db/issues/82) open until they are linked. The [reflection register](team.md#individual-reflections-t-49) is the current record.
