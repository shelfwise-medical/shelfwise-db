# ShelfWise Medical — AI Assistance and Verification Log

**Module 7 — Final Database Project**
**Work package:** T-22 · [Issue #27](https://github.com/shelfwise-medical/shelfwise-db/issues/27)
**Started:** 3 December 2026
**Coordinator:** Leviscus Njeru

[Project home](../README.md) · [Requirements](requirements.md) · [Team responsibilities](team.md)

## 1. Purpose

This log documents how the team uses AI tools during the project and, more importantly, how we evaluate their suggestions.

AI-generated material is treated as a proposal, not as verified evidence. Each entry should identify:

1. The task and AI tool used.
2. What the AI produced or recommended.
3. What was incorrect, incomplete or uncertain.
4. What the team accepted, corrected or rejected.
5. The evidence used to verify the final decision.

Only actual AI interactions and verification activities should be recorded. Team members remain responsible for their own contributions.

## 2. Recorded AI interactions

### Entry 001 — Benchmark documentation review

**Date:** 3 December 2026
**Member:** Leviscus Njeru
**AI tool:** ChatGPT
**Task:** Review Sprint 2 repository progress and Chanbopha's PR #35 against the course requirements.

**What AI produced:**

ChatGPT identified a possible documentation-maintenance concern: PR #35 introduced a benchmark plan under `docs/benchmarks/`, while the existing plan remained at `docs/benchmark.md`. It recommended establishing one canonical source before merging.

**What was challenged:**

The review risked treating the new directory as an obstacle to accepting Chanbopha's valid contribution without first giving sufficient weight to the professor's explicit evidence checklist.

**Human verification:**

I checked the official Module 7 workbook and identified its requirement for benchmark evidence under `docs/benchmarks/`.

I also examined the actual PR changes, including the numerical prediction and the existing benchmark plan.

**Correction and decision:**

I rejected any implication that Chanbopha's chosen directory was incorrect. The professor's guidance takes precedence over our earlier repository layout.

The remaining duplication concern is administrative: we should designate `docs/benchmarks/` as the canonical location and update references to the older plan as appropriate.

**Outcome:** AI recommendation corrected following source verification. At the time of this entry (3 December 2026), PR #35 was still awaiting review and merge.

**Follow-up — 4 December 2026:** PR #35 was reviewed and merged. The benchmark plan is at `docs/benchmarks/Plan&Report/benchmark_plan.md`, establishing the required documentation location without maintaining a duplicate plan. The numerical predictions were accepted as pre-measurement estimates; actual benchmark measurements were still pending under T-17 at that time.

**Verification evidence:**

- [Official Module 7 project brief](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md)
- [PR #35 — Chanbopha's benchmark prediction](https://github.com/shelfwise-medical/shelfwise-db/pull/35)
- [Benchmark plan](benchmarks/Plan%26Report/benchmark_plan.md)

**Lesson:** A plausible AI recommendation about repository organization must be checked against the instructor's requirements before it influences acceptance decisions.

### Entry 002: Generator INSERTs that broke on schema v2

**Date:** 3 December 2026
**Member:** Roberto Navia Guillen
**AI tool:** Claude (Claude Code)
**Task:** Write the data generator (T-00, T-07) and adapt it to schema v2 (T-09).

**What AI produced:**

The generator code loaded every table with positional inserts, for example `INSERT INTO customer_order VALUES (?, ?, ?, ?)`, without naming the columns. It worked on schema v1 and passed all its own checks.

**What was wrong, uncertain or incomplete:**

A positional insert depends on the exact number and order of the table's columns. When Erick added four columns to `customer_order` in schema v2 (PR #39), the generator stopped working. The AI's checks could not catch this, because they only ran against schema v1. Erick found it while testing his schema and told me in the group chat.

**What I accepted, corrected or rejected:**

I rejected positional inserts. Every INSERT in the generator now names its columns, built from the same column list as the raw CSV files. I applied this to all ten tables, not only `customer_order`, so the next new column cannot break the generator the same way. I also used Erick's notes to add the cancellation data (`cancelled_at`, `cancelled_by`, `cancel_reason`) that schema v2 expects for cancelled orders.

**How I verified the result:**

I ran the generator on schema v2, small and full: all internal checks PASS and the answer keys are unchanged (product 2 short by 32, product 7 by 50, product 8 by 20). Only `customer_order.csv` changed; the other nine raw files are byte-identical to the previous version. `ingest/check.py` shows a second load with 0 inserted, 0 updated and 0 rejected rows, and an ingested database equal to the generator's database.

**Evidence links:**

- [PR #41: generator and ingest.py on schema v2](https://github.com/shelfwise-medical/shelfwise-db/pull/41)
- [Schema v2 notes, "Effect on teammates"](../schema/notes.md)
- [Generator evidence on schema v2 (small)](../generator/evidence/seed42-small-2026-12-03-v2.txt) · [(full)](../generator/evidence/seed42-full-2026-12-03-v2.txt)
- [Ingestion evidence on schema v2 (small)](../ingest/evidence/seed42-small-2026-12-03-v2.txt) · [(full)](../ingest/evidence/seed42-full-2026-12-03-v2.txt)

**Lesson learned:** Code that passes its own checks can still break when another part of the system changes. Name the columns in every INSERT, and test against the teammates' newest version, not only against your own.

### Entry 003: Spanish column names in an AI-written query

**Date:** 3 December 2026
**Member:** Roberto Navia Guillen
**AI tool:** Claude (Claude Code)
**Task:** Explore the generated data in Datasette and run the shortage query by hand.

**What AI produced:**

A correct shortage query, but with Spanish column aliases (`pedido`, `disponible`, `faltan`), because I was talking to the AI in Spanish.

**What was wrong, uncertain or incomplete:**

The project language is English. The query was only used in Datasette and was never committed, but the same mistake in a committed file would break the consistency of the repository and the presentation.

**What I accepted, corrected or rejected:**

I rejected the Spanish aliases and asked for the query in English (`ordered`, `available`, `missing`). I set the rule that everything in the project (code, SQL, column names, documents) is in English, and Spanish is only for explanations to me.

**How I verified the result:**

The English query returns the same three products as the generator's answer key (32, 50 and 20 missing). I had the repository searched for Spanish words (`pedido`, `disponible`, `faltan`, `lote`, `cantidad`, `producto`): no matches.

**Evidence links:**

- [Generator answer key (small dataset)](../generator/evidence/seed42-small-2026-12-03-v2.txt)

**Lesson learned:** The language I use with the AI leaks into what it produces. Every output that may end up in the project has to be checked for language as well as for correctness.

### Entry 004 — Aligning safe-stock rules and diagnosing first-query baseline bottlenecks

**Date:** 5 December 2026
**Member:** Smit Vekariya
**AI tool:** Gemini
**Task:** T-02, T-14, and T-15 (Sprint 2 — Queries & indexes)

**What AI produced:**

Updated `queries/first-query.sql` and `queries/definitions.md` to enforce strict expiry eligibility (`expiry_date > :as_of_date`, Decision B) and count only `customer_order.status = 'allocated'` as reserved stock (Decision A). Also generated a Python `sqlite3` benchmark script to capture `EXPLAIN QUERY PLAN` and 5 timed runs (after 1 warm-up) on `generate.py --full`, plus candidate covering indexes for T-17.

**What was wrong, uncertain or incomplete:**

The initial draft of `docs/decision-record.md` updated the Sprint 1 close-out table on a branch behind `origin/main`, causing a merge conflict with `main`'s Decision C update. In addition, the first PowerShell command had an escaped quote (`\"`) syntax error inside a Python here-string before it was corrected and executed.

**What I accepted, corrected or rejected:**

I resolved the `docs/decision-record.md` conflict cleanly on GitHub, keeping both Decision B (`T-02`) and `main`'s Decision C reference. I accepted the updated `first-query.sql` and `definitions.md` changes, ran the fixed benchmark script locally on the full dataset, and recorded the measured baseline (`236.078 ms` median) in `docs/benchmarks/Plan&Report/first-query-baseline.md`.

**How I verified the result:**

I ran `py generator/generate.py` (small dataset, seed 42) and executed `queries/first-query.sql` with both `NULL` and `'2026-03-16'`, confirming exact agreement with the planted shortage key `[(7, 50), (2, 32), (8, 20)]`. I then ran `py generator/generate.py --full` (`117,993` stock movements, `14,755` order lines) and verified that all 11 shortage rows match `[(5, 60), (16, 14), (37, 42), (67, 50), (76, 40), (90, 51), (94, 22), (103, 27), (125, 43), (130, 59), (176, 56)]` while capturing `EXPLAIN QUERY PLAN` and 5 timings (`215.512 ms`–`307.855 ms`, median `236.078 ms`).

**Evidence links:**

- [`queries/first-query.sql`](../queries/first-query.sql)
- [`queries/definitions.md`](../queries/definitions.md)
- [`docs/decision-record.md`](decision-record.md)
- [`docs/benchmarks/Plan&Report/first-query-baseline.md`](benchmarks/Plan%26Report/first-query-baseline.md)

**Lesson learned:** Always pull `origin/main` right before editing shared tracking files (`docs/decision-record.md`, `docs/ai-log.md`), and inspect `EXPLAIN QUERY PLAN` on `--full` scale before designing indexes so every index targets a verified table scan or temp B-tree.
### Entry 005: Challenging Benchmark Predictions and Operational Trade-offs

**Date:** 3 December 2026
**Member:** Chanbopha Rin
**AI tool:** ChatGPT
**Task:** T-16, T-17 and T-22 (Sprint 2 — Benchmarking)

**What AI produced:**

ChatGPT proposed numerical predictions for Design B relative to Design A: 50% read time, 120% write time and 105% storage. It recommended testing whether a trigger-maintained stock summary could improve shortage-query performance while retaining the stock movement ledger.

**What was wrong, uncertain or incomplete:**

I questioned the reasoning behind the predicted percentages because they were estimates, not measured results. I also asked whether the additional trigger updates could delay sales or stock controllers, particularly when recording individual sales or bulk incoming and outgoing stock movements. The initial explanation did not sufficiently distinguish the extra cost of a stock movement from the response time of the entire sales workflow or possible SQLite write-lock contention.

**What I accepted, corrected or rejected:**

I accepted the numerical predictions as pre-measurement hypotheses, not guaranteed improvements. I clarified that Design B updates the stock summary when a stock movement is recorded, rather than for every item in its quantity. I rejected the assumption that a 20% increase in benchmark write time automatically means a 20% delay in the sales process. Concurrent writes may still have to wait for SQLite's write lock, so the operational impact cannot be guaranteed without further testing.

**How I verified the result:**

I implemented and tested both designs on the full dataset containing 117,993 stock movements. Stock verification returned 1,547 matching batch-location groups with no differences, and both shortage queries returned the same 11 rows. The trigger tests passed for receipts, outgoing stock, duplicate receipts and transaction rollback.

I completed five benchmark executions, each containing five interleaved measured runs per design. In the second execution, median read time decreased from 185.204 ms to 4.358 ms (97.65% reduction), while median write time for 10,000 movements increased from 67.458 ms to 83.303 ms (23.49% increase). Allocated storage increased by 0.31%. These measurements support the expected trade-off, but do not establish end-to-end sales latency or concurrent-user performance. The results remain preliminary until location-level quarantine and expiry boundary correctness are verified.

**Evidence links:**

- [PR #35  T-16 numerical prediction](https://github.com/shelfwise-medical/shelfwise-db/pull/35)
- [PR #49  T-17 preliminary benchmark](https://github.com/shelfwise-medical/shelfwise-db/pull/49)
- [Benchmark report](benchmarks/Plan%26Report/benchmark_report.md)
- [Second benchmark execution](benchmarks/Evidence/benchmark_2nd_Run_results.txt)
- [Stock verification](benchmarks/Evidence/benchmark_verification.txt)
- [Trigger test evidence](benchmarks/Evidence/benchmark_trigger_evidence.txt)
- [Query equivalence evidence](benchmarks/Evidence/benchmark_query_evidence.txt)

**Lesson learned:** AI predictions must be justified and verified through measurements before making a database design decision. Faster reads and acceptable bulk-write overhead do not automatically guarantee that sales and stock-control workflows will be unaffected under concurrent use.

### Entry 006 — Canned Datasette query and demo-plan structure

**Date:** 6 December 2026
**Member:** Ian Okach
**AI tool:** GitHub Copilot (VS Code)
**Task:** T-18 and T-19 — add the shortage list to Datasette and prepare the Module 7 presentation plan.

**What AI produced:**

Copilot proposed a `databases.shelfwise.queries` entry in `interface/metadata.yml` containing the shortage SQL and a `docs/demo-plan.md` with timed speaking segments for all eight team members.

**What was wrong, uncertain or incomplete:**

The proposal was not yet enough evidence that Datasette would load the metadata or execute the canned query. It also needed the repository's actual start command and parameter conventions checked rather than assumed.

**What I accepted, corrected or rejected:**

I kept the SQL structure aligned with `queries/first-query.sql`, retained the `:as_of_date` default and divided the presentation into the Module 7 segments required by the backlog. I accepted the interface configuration after starting Datasette and confirming the shortage endpoint and HTTP response.

**How I verified the result:**

I started Datasette with `uv run datasette shelfwise.db -m interface/metadata.yml --host 127.0.0.1 --port 8001`, confirmed HTTP 200 for both the root and canned-query pages, and fetched the JSON response for `as_of_date=2026-03-16`. The result contained 3 rows: products 7 (shortage 50), 2 (shortage 32) and 8 (shortage 20). I also saved the rendered Datasette page as a screenshot.

**Evidence links:**

- [Interface setup](../interface/README.md)
- [First shortage query](../queries/first-query.sql)
- [Demo plan](demo-plan.md)
- [T-18 Datasette screenshot](../interface/evidence/T-18-shortage-list.png)

**Lesson learned:** AI-generated configuration and presentation text must be compared with executable project evidence; a configuration draft is not complete until it starts successfully and returns the verified result.

**Follow-up — 7 December 2026:** After pulling the room-level quarantine update to `queries/first-query.sql`, I synchronized the SQL in `interface/metadata.yml`. I generated a fresh small schema-v2 database in a temporary directory, confirmed the three planted shortages still matched, and inserted a temporary open hold to verify that the held batch-location quantity was excluded. The metadata SQL now matches the query source.

### Entry 007 — Independent interface verification and Windows cleanup failure

**Date:** 7 December 2026
**Member:** Leviscus Njeru
**AI tool:** ChatGPT
**Task:** Review PR #55 before merge and independently check the merged integration.

**What AI produced:** Temporary-checkout Python verification scripts for the current main and Ian's Datasette PR, intended to avoid changing the working database.

**What was wrong, uncertain or incomplete:** The interface smoke-test script passed the functional checks but failed to remove its temporary database on Windows with `PermissionError: [WinError 32]`. A file handle was still open at cleanup. The process did not exit cleanly, so it would be incorrect to claim the entire script passed.

**What I accepted, corrected or rejected:** I distinguished the functional results from the cleanup failure; accepted the three observed interface checks, not a clean script exit. The temporary-file cleanup needs explicit connection/process closure before deletion in a future version. PR #55 was merged after the tested revision was confirmed unchanged.

**How I verified the result:** Executed the scripts locally. At `68c830e`, the supplied output contained 16 PASS checks, plus observations on atomic picking, reservation coverage and an invalid expiry CHECK. At PR head `0c8c5d4`, Datasette root and canned query both returned HTTP 200 and JSON equaled direct SQL: (7, 50), (2, 32), (8, 20). Cleanup failed after those checks. The review did not demonstrate automatic excursion-trigger-generated holds.

**Evidence:** [PR #55](https://github.com/shelfwise-medical/shelfwise-db/pull/55), [Issue #34 review comment](https://github.com/shelfwise-medical/shelfwise-db/issues/34), [Sprint 2 evidence review](meetings/2026-12-07.md).

**Lesson:** A test harness can fail independently of the functionality it tests. Report the exact observed result, its limits and any harness failure rather than collapsing everything into a single success claim.

### Entry 008 — Collaborative SQLite adaptation and regression testing

**Date:** 7 December 2026
**Member:** Leviscus Njeru
**AI tool:** ChatGPT
**Task:** Move beyond repeated review comments by helping Chengpu, Erick and Anshpreet resolve focused integration defects.

**What AI produced:** A candidate SQLite adaptation of Chengpu’s cold-chain design using schema v2, a disposable fixture/seeded replay test, and a separate date/time and standalone negative-stock replay correction with regression tests.

**What was uncertain or incomplete:** A syntactically plausible trigger was not sufficient proof of continuous excursions or the expected shortage. Installing triggers on a populated database would not replay existing readings. Changing the normal baseline could invalidate the generator answer key and earlier performance comparisons. Role-field checks do not authenticate the caller. The date CHECKs originally allowed invalid text through SQL NULL semantics; the standalone trigger lacked the canonical replay guard.

**What I accepted, corrected or rejected:** I kept the original baseline unchanged and tested an explicit replay on disposable copies. I used separate PRs rather than modifying Chengpu’s branch directly or presenting the work as already merged. I preserved existing tables, policy and contribution ownership. The narrower date/replay correction targets main, with both owners invited to review. I did not treat the combined count of checks as proof of full-system acceptance.

**How I verified:** SQLite 3.53.1: `uv run python integrity/test_cold_chain.py --seeded` returned 31/31 PASS, including 11/96 holds and 40-unit insulin shortage on both datasets. `uv run python integrity/test_integrity_corrections.py` returned 100/100 PASS. Small generation and two ingestion runs succeeded with unchanged shortages, zero rejected rows and zero FK problems. Full regression of the second PR and combined integration still need testing.

**Evidence:** [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56), [cold-chain receipt](https://github.com/shelfwise-medical/shelfwise-db/blob/29553b7a2833b14c29435843f80834d9f9ba81b4/integrity/tests-cold-chain.out), [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57), [integrity receipt](https://github.com/shelfwise-medical/shelfwise-db/blob/2358cf833461521806f90b4f51b577a0849af5e8/integrity/tests-integrity-corrections.out).

**Lesson:** A useful review should help a colleague reach acceptance. Test the proposal on the shared schema and seeded data, preserve ownership, and distinguish a passing candidate from an integrated deliverable.

### Entry 009 — Trigger consolidation, integrated verification and evidence boundaries

**Date:** 9 December 2026

**Member:** Leviscus Njeru

**AI tool:** ChatGPT

**Task:** Resolve T-27 and assist the cold-chain integration, then prepare the Appendix C report skeleton and the coordination handover.

**What AI produced:** Suggested retaining the canonical negative-stock trigger, removing the duplicate SQL file, adding a composite index and using disposable regression scripts. It also suggested relocating the cold-chain SQL and testing pre-load activation with the actual CSV loader, plus drafting report and evidence documentation.

**What was uncertain or incomplete:** A successful sensor-only replay did not establish the normal rebuild path. The earlier 100-check receipt included two implementations of the same trigger; after consolidation there are 94 distinct focused checks. Single-run elapsed times on separate runs cannot establish the isolated cost of a new trigger or replace T-31's controlled measurements. The AI-generated report is a skeleton, not evidence that its owners completed their sections.

**What I accepted, corrected or rejected:** I retained the historical 100-check receipt, but reported the new 94-check result separately. I tested explicit pre-load activation instead of claiming default rebuild integration, and kept the 73.132 s full-ingestion observation visible rather than treating the earlier sub-minute baseline as final. I preserved existing workstream ownership and the canonical schema triggers; the final trigger placement convention needs Product Owner confirmation. I did not declare Decision D agreed or broader audit and picking requirements complete.

**How I verified:** Ran the focused and T-27 integration suites (94/94 and 27/27), then both cold-chain suites (31/31 and 32/32) on SQLite 3.53.1. Verified 11/96 holds, 40-unit insulin shortage, replay stability and zero valid-load rejects. Reviewed published diffs and compared Git tree hashes before and after the cold-chain merges; the trees matched. Reviewed report headings and all 41 relative repository links before merging PR #84. No new test run is implied by this entry.

**Evidence:** [T-27 receipt](../integrity/tests-t27.out), [cold-chain receipt](../integrity/tests-cold-chain-integrated.out), [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83), [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), [PR #84](https://github.com/shelfwise-medical/shelfwise-db/pull/84), [T-28 handover](https://github.com/shelfwise-medical/shelfwise-db/issues/61#issuecomment-7554030459).

**Lesson:** A merged component is not automatically an accepted system. Test the actual integration boundary, retain adverse observations and link evidence to the responsible owner.

### Entry 010 — Date CHECKs that accepted 'hola', and a fix that never reached the file

**Date:** 3 and 10 December 2026
**Member:** Erick Liebisch
**AI tool:** Claude (Claude Code)
**Task:** Schema v2 (T-05) and its constraint tests (T-06).

**What AI produced:**

For schema v2 the AI wrote the nine date/time format checks with `=`, for example `CHECK (expiry_date = date(expiry_date))`. While testing them with bad values on 3 December, the AI noticed that `'hola'` was accepted, explained why, and told me it had changed the checks to `IS`. I opened PR #39 believing the corrected version was in it.

**What was wrong, uncertain or incomplete:**

Two things. First, the original checks were wrong: for text that is not a date, `date()` returns NULL, `'hola' = NULL` is also NULL, and SQLite only rejects a CHECK that is false, so the row got through. Second, the statement "it is fixed" was not true for the repository: the `IS` version was only in the AI's working copy and never reached my branch, so PR #39 was merged with `=`, while `schema/notes.md` already described the `IS` version. Leviscus found the mismatch when he reviewed the schema.

**What I accepted, corrected or rejected:**

I accepted the explanation of the NULL behaviour, because I could see it in SQLite's results. I rejected the claim that the fix was done: Leviscus's correction (PR #57) is the one in `main`. I then had the AI write one test per constraint (`schema/tests.sql`) so that the behaviour is checked by running the schema, not by trusting a description. I also added the reverse cancellation rule (a cancelled order must have `cancelled_at`).

**How I verified the result:**

I ran `uv run python schema/run_tests.py` myself on my machine: 49 of 49 tests as expected. The same tests against the schema from PR #39 give 38 of 49 (`'hola'` accepted in six columns, `'30.09.2026'`, `'zzz'` in `to_ts`, a cancelled order without a date), so the tests do catch the original defect. The generator, ingestion and cold-chain checks on the small and full datasets still pass.

**Evidence links:**

- [PR #39: schema v2 (with `=`)](https://github.com/shelfwise-medical/shelfwise-db/pull/39)
- [PR #57: Leviscus's date/time correction](https://github.com/shelfwise-medical/shelfwise-db/pull/57)
- [PR #87: constraint tests and output (T-06)](https://github.com/shelfwise-medical/shelfwise-db/pull/87)
- [Schema notes, section "T-06"](../schema/notes.md)

**Lesson learned:** I should check the result myself first, without the AI, before accepting what it says it did: open the file, run the test. The AI is there to help me learn and understand, not to do everything for me.

### Entry 011 — Sprint 3 covering index proof (T-31), injection self-test (T-32), and named queries (T-40)

**Date:** 12 December 2026
**Member:** Smit Vekariya
**AI tool:** Gemini
**Task:** T-29 review/confirmation, T-31 covering index benchmark, T-32 SQL injection self-test, T-40 named queries (`UC1`–`UC7`), and T-42 report Sections 4–5.

**What AI produced:**

Generated `docs/benchmarks/IndexProof/index_proof.py` to benchmark `ix_movement_batch_location_qty ON stock_movement(batch_id, location_id, qty)` across 5 interleaved runs on the full dataset, `docs/benchmarks/Injection/test_injection.py` for T-32, and `queries/queries.sql` + `queries/run_queries.py` for all seven charter use cases (`UC1`–`UC7`).

**What was wrong, uncertain or incomplete:**

Two schema assumptions in the initial test scripts failed on first execution:
1. `test_injection.py` initially queried `product.code`, which does not exist in `schema/schema.sql` (`product` has `product_id` and `name`).
2. `UC4_recall_trace` in `queries/queries.sql` initially selected `c.city` from `customer`, which does not exist in `schema/schema.sql` (`customer` has `customer_id` and `name`), and `run_queries.py` initially asserted `len(full_shortages) == 12` before checking the integrated full dataset's 96 Cold Room 2 quarantine holds.

**What I accepted, corrected or rejected:**

I corrected `test_injection.py` to filter on `product.name`, removed the nonexistent `c.city` column from `UC4_recall_trace`, updated `run_queries.py` to verify the integrated full dataset shortage count and the Monday insulin shortage (`product 1 = 40`), and confirmed Anshpreet's T-29 reservation-cap proposal in `docs/decision-record.md` before merging it into `main`.

**How I verified the result:**

- **T-29:** Verified 29/29 checks in `integrity/tests-t29.out` and merged `anshpreet/T-29-reservation-cap` into `main` (`9f7af08`).
- **T-31:** Executed `uv run python docs/benchmarks/IndexProof/index_proof.py` on `--full` (`117,993` movements), confirming `USING COVERING INDEX ix_movement_batch_location_qty`, 8.63× median speedup (`256.227 ms` -> `29.701 ms`), +2.56 MiB storage delta, and identical 11 shortage rows (`58f0652`).
- **T-32:** Executed `uv run python docs/benchmarks/Injection/test_injection.py`, passing 9/9 checks (`20/20` and `170/170` rows leaked on unsafe string-built queries vs. `0` rows leaked and intact schema on bound parameters).
- **T-40:** Executed `uv run python queries/run_queries.py` across both integrated small and full builds, passing 21/21 checks and writing `queries/outputs/UC1_shortage_list.txt` through `queries/outputs/UC7_stock_by_location.txt`.

**Evidence links:**

- [`docs/benchmarks/IndexProof/index-proof-full.txt`](benchmarks/IndexProof/index-proof-full.txt)
- [`docs/benchmarks/Injection/injection-small.txt`](benchmarks/Injection/injection-small.txt)
- [`queries/queries.sql`](../queries/queries.sql) and [`queries/outputs/`](../queries/outputs/)
- [`docs/report.md`](report.md) (Sections 4 and 5)

**Lesson learned:** Always verify exact column names directly against `schema/schema.sql` and test queries against the integrated post-quarantine dataset rather than assuming pre-quarantine row counts.

### Entry 012 — Atomic picking, and tests that were wrong in two different ways

<!-- Drafted with Claude (Claude Code) from the session record; the 'Lesson learned' wording was drafted by Claude at Anshpreet's request on 12 December. -->

**Date:** 10 December 2026
**Member:** Anshpreet Singh
**AI tool:** Claude (Claude Code)
**Task:** Atomic picking (T-30), cancellation (T-36) and the `fefo_pick_list` query (T-37).

**What AI produced:**

The triggers for `allocated → picked` and for cancellation, the `fefo_pick_list` query, and one test script per task that builds a small fixture and then runs real orders from the generated small dataset.

**What was wrong, uncertain or incomplete:**

Two things, in opposite directions. First, the AI's first run of the T-30 test failed on my old T-10 test. The cause was not T-30: since the cold chain was switched on (T-28), the first batch that `test_t10.py` picks is under a quarantine hold, so the held-pick trigger refused it before the negative-stock rule was even reached. The test had been failing on `main` without anyone noticing. Second, in T-37 two of the AI's own expected results were wrong while the query was right: it expected stock that another order had already reserved, and its "injection" input `1 OR 1=1` was not an injection at all, because `CAST(... AS INTEGER)` simply reads the leading `1`.

**What I accepted, corrected or rejected:**

I accepted the T-10 fix (choose stock without an open hold) after seeing the same failure on `main`. I rejected the two wrong T-37 expectations: the test now expects the reserved stock to be skipped and uses the standard injection string `' OR '1'='1`, which returns no rows.

**How I verified the result:**

I ran `integrity/test_t30.py` myself in my own terminal on 10 December: 23/23 PASS, including the all-or-nothing case (a good line and a held line: the order stays `allocated`, 9 movements before and after) and the T-10 regression, which passes again with the fix. The `.venv` Python is blocked on my laptop by an application-control policy, so I ran it with uv's own Python 3.14 (SQLite 3.53.1).

**Evidence links:**

- [PR #99: T-30 atomic picking](https://github.com/shelfwise-medical/shelfwise-db/pull/99)
- [PR #100: T-36 lifecycle and cancellation](https://github.com/shelfwise-medical/shelfwise-db/pull/100)
- [PR #101: T-37 fefo_pick_list](https://github.com/shelfwise-medical/shelfwise-db/pull/101)

**Lesson learned:** A test result is only as good as what the check really proves. The T-10 test failed, but the code was right: the test had become wrong when the cold chain was switched on. And in T-37 two of the AI's expected results would have made a correct query look broken, while its "injection" check would have passed without testing anything. So before I accept a PASS or a FAIL, from the AI or from my own script, I read the check and ask what situation it actually puts the database in. I also run the same test on `main`, because that shows whether a failure comes from my change or was already there.

### Entry 013 — T-38 incident replay, UC3 and UC4 named queries

**Date:** 14 December 2026
**Member:** Chengpu Li
**AI tool:** Doubao
**Task:** Prepare incident replay script and named queries UC3 excursion_batches, UC4 recall_trace for cold-chain traceability as part of T‑38.

**What AI produced:** PostgreSQL incident replay script, parameterised SQL drafts for UC3 and UC4, plus guidance for running and validating the cold-chain workflow.

**What was uncertain or incomplete:** The replay script relied on PostgreSQL-specific features such as timestamptz, functions and \i includes; it referenced tables and files not present in our SQLite schema. The first UC3 draft lacked bind parameters and returned all holds, while the early UC4 query used the wrong audit column name and did not match the required customer recall scope.

**What I accepted, corrected or rejected:** The core UC3 / UC4 query ideas were retained and later collected into queries/queries.sql in T‑40. The PostgreSQL replay script was not merged, since the incident flow is already covered by the existing demo and test suite.

**How I verified:** The final UC3 and UC4 versions pass the T‑40 test suite with bound parameters and Datasette integration. The cold-chain ingestion and excursion tests still produce the expected 96 holds and insulin shortage of 40.

**Evidence:** [PR #120](https://github.com/shelfwise-medical/shelfwise-db/pull/120), T‑40 query collection, cold-chain test outputs.

**Lesson:** Scripts must match the target database engine (SQLite in our project). Draft queries need to align with agreed schema column names, bind parameters and the exact business definition of each use case before merging.


## 3. Team contributions — all eight entries delivered

Each member should contribute at least one genuine example from their own project work.

| Member | Workstream | AI-log entry |
|---|---|---|
| Leviscus Njeru | Coordination and documentation | Entries 001, 007, 008, 009 |
| Erick Liebisch | Schema and constraints | Entry 010 |
| Roberto Navia Guillen | Generator and ingestion | Entries 002, 003 |
| Anshpreet Singh | Order and stock integrity | Entry 012 |
| Chengpu Li | Cold-chain integrity | Entry 013 |
| Smit Vekariya | Queries and indexes | Entries 004, 011 |
| Chanbopha Rin | Benchmarking | Entry 005 |
| Ian Okach | Interface and demonstration | Entry 006 |

**Original target:** Monday, 7 December 2026. All eight individual entries are present as of PR #120 (15 December).

## 4. Template for additional entries

### Entry NNN — Short descriptive title

**Date:**
**Member:**
**AI tool:**
**Task:**

**What AI produced:**

**What was wrong, uncertain or incomplete:**

**What I accepted, corrected or rejected:**

**How I verified the result:**

**Evidence links:**

**Lesson learned:**

---

**Completion rule:** An AI entry is accepted only when it describes an actual interaction and a real verification action. Do not invent mistakes, test results or conversations to fill the log.
