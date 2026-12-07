# Backlog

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

[PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56) (T-04/T-12/T-13, 31 checks) and [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57) (T-06/T-10, 100 checks) are tested review candidates, not accepted work packages. Roberto has received the detailed planning handover; refinement with the pod leads remains pending.

## Sprint 3 and final sprint (planned priorities; team confirmation pending)

Already planned, from [requirements.md](requirements.md): the index proof (before/after plan and timing), the injection self-test, the parameterized interface (`app.py` or Datasette), recovery from a corrupt or missing row, the nightly export, `docs/report.md` (Projektbericht), the fallback video, `Reflections/ref07.md` in each portfolio, and two rehearsals.
