# ShelfWise Medical — Projektbericht

**Databases (10D) · HSBI · Winter semester 2026/27**
**T-42:** [Report skeleton #75](https://github.com/shelfwise-medical/shelfwise-db/issues/75)
**Status:** Working skeleton, 9 December 2026; not the final report.
**Section contributions due:** Sunday, 13 December 2026. **Final edit:** Leviscus, Monday, 14 December 2026. **Table fair:** Thursday, 17 December 2026.

[Project README](../README.md) · [Requirements](requirements.md) · [Backlog](backlog.md) · [Sprint plan](sprint-plan.md) · [Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1) · [Module 7 brief, Appendix C](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md#c-repository-and-report-template)

This report summarizes the repository evidence using the five headings required in Appendix C. Each named owner writes their own concise contribution, links the relevant commit, test receipt or measurement, and identifies any remaining limitation. Work on branches and use pull requests. The repository and README remain the primary evidence. The prompts and starting evidence below are not claims of final acceptance. Replace prompts with verified results before the final edit; retain unresolved limitations explicitly.

## 1. Story and contributions

**Owners: Roberto Navia Guillen (story and scope), Leviscus Njeru (contributions and coordination).**

### Story and scope (Roberto Navia Guillen, Product Owner)

**ShelfWise Medical** is a fictional regional distribution warehouse in Bielefeld that supplies pharmacies, clinics and hospitals in Ostwestfalen-Lippe. About a third of its products are cold-chain goods (vaccines, insulin, biologics) that must stay between 2 °C and 8 °C. On a Saturday in March the compressor of cold room 2 fails: the temperature reaches 14.0 °C and stays out of range from 03:05 to 06:55. On Monday the old system still lists the insulin as available, it is shipped, and the quality manager has to recall the whole batch.

The people in the story are played by team members, so each of us presents the part we own ([story](story.md), [PR #88](https://github.com/shelfwise-medical/shelfwise-db/pull/88)): **Leviscus**, the inventory planner and main person, decides what to reorder; **Roberto**, the quality manager, releases or destroys quarantined stock and runs recalls; **Erick**, the receiving clerk, books deliveries; **Anshpreet**, the warehouse picker, picks orders first expiring, first out.

**The decision the data changes:** what to reorder, and what may be allocated, picked and shipped. The headline query asks: *"Which products have insufficient safe available stock to fulfil outstanding customer orders, and how much more is needed?"* Safe means released, not expired on the reference date and not in a room with an open quarantine hold, after allocated reservations are subtracted (decisions A to C in the [decision record](decision-record.md)).

**Data source:** a seeded generator (seed 42) writes the warehouse's raw CSV files: deliveries, picks, sensor readings every 5 minutes, orders. A small dataset (1,002 movements) and a full one (117,993 movements) contain planted answers, so every result can be checked against a known key (section 3).

**The delivered slice** runs end to end from a fresh clone with three commands ([README](../README.md#rebuild-everything)): generator, raw files, `ingest/ingest.py --rebuild` with every trigger installed before the load, `shelfwise.db`, the `shortage_list` query, Datasette. On the integrated build the sensor file opens 11 quarantine holds (96 on the full dataset), each with an audit row, and the shortage list shows the Monday insulin order short by 40 before it is shipped ([T-28 evidence](../ingest/README.md#evidence-10-december-2026-t-28-integrated-build-seed-42)).

**Cut list** ([charter section 7](charter.md#7-cut-list-what-we-will-not-build)): no real sensor hardware, no user accounts or logins, one warehouse only, no purchasing, prices or invoices, no transport or returns, no custom web app (Datasette with canned queries instead; `app.py` cut in the Sprint 3 plan), no real customer or patient data, no regulatory forms, no second dataset. Proposed but not delivered unless evidence is added before the final edit: the nightly Parquet export and a tested backup and restore.

**Why it matters to us:** the problem is invisible from outside (insulin stored at 14 °C looks the same), so only the data can protect the patient at the end of the chain. For Roberto: "we are building a scenario very close to reality, and I think it prepares me well for my future as an industrial engineer."

**How the work was planned:** as Product Owner, Roberto reviewed every Sprint 2 package against its acceptance line on a fresh clone (T-25), carried unfinished work under its original ID, and set the Sprint 3 packages T-27 to T-49 with one owner, dependencies, an acceptance line and a date each ([backlog](backlog.md), [PR #59](https://github.com/shelfwise-medical/shelfwise-db/pull/59)). The review found that the negative-stock trigger existed in two versions and had no index to use (full generator about 7 minutes instead of under 40 seconds); both were fixed in T-27.
### Contributions and coordination (Leviscus Njeru, process keeper)

The eight-member project team combines Pod 16 (Leviscus, Erick, Roberto, Chanbopha, Ian; lead Erick) and Pod 06 (Anshpreet, Chengpu, Smit; lead Anshpreet). Roberto owns scope and acceptance; Leviscus maintains the board, decision record, evidence and integration handovers. We use small work packages with an owner, dependency, acceptance criterion and due date; changes are reviewed through pull requests rather than directly editing main. Sprint 1's missed meeting was documented as an asynchronous evidence review, not invented minutes. Sprint 2 carry-overs and Sprint 3 work remain separately traceable.

| Member | Delivered contribution / evidence |
|---|---|
| Leviscus | Governance and sprint coordination; collaborative date/trigger corrections, report skeleton, independently verified integrated ingestion and interface; PRs #57, #83, #84, #85, #91. |
| Erick | Schema v2, room-level design, ER diagram and expanded constraint suite; PRs #39, #87, #90, #92, #93. |
| Roberto | Seeded generator and loader, planning, integrated rebuild, reliability and concurrency experiments, report and fair playbook; PRs #59, #86, #94, #95, #97. |
| Anshpreet | Order rules and negative-stock/status triggers; PRs #21, #53, #54. |
| Chengpu | Cold-chain policy and hold/audit triggers, collaborative integration and Decision D; PRs #16, #56, #93. |
| Smit | Safe-stock definitions, initial query, strict expiry, preliminary baseline and room-level filtering; PRs #47, #48, #52. |
| Chanbopha | Benchmark protocol, pre-measurement prediction and preliminary results; PRs #19, #35, #49. |
| Ian | Datasette setup, proposed views, initial canned query and demo plan; PRs #20, #38, #55. |

The [dated contribution register](team.md#sprint-3-contribution-reconciliation--10-december-2026) links each person's evidence and outstanding responsibilities. The [T-44 issue register](backlog.md#t-44-issue-to-evidence-register--10-december-2026) distinguishes merged work, independent verification and final acceptance. Examples of our review practice include retaining nine corrected date/time checks after rejection tests, consolidating duplicate triggers, verifying the integrated small/full answer keys, and identifying the allocation product/batch consistency gap (corrected in merged PR #96). Our individual AI entries and portfolio reflections document the human verification of AI assistance.

The fair now follows the [playbook](playbook.md) introduced by Roberto in PR #97; all eight members have named responsibilities. The live path and final technical proofs must still be verified, and every member will identify their own contribution at the fair. This section records evidence as of 10 December, not final team acceptance.

**Starting evidence:** [Story](story.md), [Charter](charter.md), [Team and contribution record](team.md), [Sprint plan](sprint-plan.md), [Requirements](requirements.md), [Current playbook](playbook.md). The story is fictional and the data are seeded; do not present either as actual patient or warehouse data.

**14 December contribution update:** See the
[latest contribution reconciliation](team.md#contribution-reconciliation---14-december-2026)
and [updated evidence register](backlog.md#t-44-evidence-register-update---14-december-2026).
T-29 through T-37 implementation evidence, the final
T-33 calculated-stock decision, final schema refinements
and interface evidence have now been incorporated.
Final owner acceptance and frozen-main verification
remain separate.

## 2. Schema

**Owner: Erick Liebisch.**

- [x] Explain the final ER model, primary and foreign keys, `STRICT` tables, key constraints and natural keys; justify normalization (3NF) and the eventual stored/calculated-stock choice with T-33 evidence.
- [x] Explain room-level quarantine, the movement ledger, order/line/allocation relationships, and the final constraint and trigger installation contract. Link the final diagram and schema notes.
- [x] Link the constraint rejection suite and exact SQLite errors; distinguish focused date/time tests from the broader T-06 suite. Record any intentionally unenforced rule.

**Work packages:** [T-39 #72](https://github.com/shelfwise-medical/shelfwise-db/issues/72), [T-27 #60](https://github.com/shelfwise-medical/shelfwise-db/issues/60), [T-06 carry-over #28](https://github.com/shelfwise-medical/shelfwise-db/issues/28), [T-33 #66](https://github.com/shelfwise-medical/shelfwise-db/issues/66).

### The batch is the heart of the model

Every question in our story ends at the **batch** (one delivery lot of one product, with its own expiry date): the catalogue says *what* it is, the ledger says *where* it is and how much, the cold chain says whether it is *safe*, and the orders say *who* it is reserved for. The final model has **14 `STRICT` tables** ([schema](../schema/schema.sql), [ER diagram](../schema/er-diagram.md), [schema notes](../schema/notes.md)):

| Group | Tables | What they record |
|---|---|---|
| Catalogue and people | `product`, `supplier`, `location`, `customer`, `staff` | One row per real thing; names are `UNIQUE`; every "who" column points to `staff` (row `0` = the sensor system) |
| Stock | `batch`, `stock_movement` | The lot, and every change of its stock in one room (receipt, pick, adjustment, destruction) |
| Cold chain | `sensor_reading`, `quarantine_hold`, `audit_log` | Room temperatures, holds per batch **and** room, and who opened or closed them, when and why |
| Orders | `customer_order`, `order_status_transition`, `order_line`, `allocation` | The order, its allowed status steps, the products ordered, and the batches reserved for them |

**Keys.** Every table has a primary key and every reference is a declared foreign key (18 in total, checked with `PRAGMA foreign_key_check` after every load). Natural keys stop the same fact from entering twice: `stock_movement.source_ref` (the delivery note or pick reference) and `sensor_reading (location_id, ts)`. This is what the demo shows at 4:00: the driver's scanner sends the same delivery note again, the insert affects **0 rows**, and the stock stays 100, not 200. `STRICT` makes SQLite refuse a value of the wrong type instead of silently storing it.

### Three design decisions

1. **Stock is a ledger, not a number.** Stock on hand is `SUM(stock_movement.qty)` per batch and room. Nobody edits a stock figure; a correction is a new row. So the stock can never disagree with its history, and a recall can trace every unit. The location lives on the movement, not on the batch, because a lot can be split between rooms.
2. **Quarantine is per batch and room (Decision C, T-03, agreed with Chengpu).** Batches 216, 511 and 1470 had part of their stock moved to cold room 1 before the cold room 2 excursion. A status on `batch` would have blocked good stock too, so `batch.status` only knows `released` and `destroyed`, and a hold is a row in `quarantine_hold`. A partial unique index (`ux_hold_open`) allows at most one open hold per batch and room. On the integrated build the sensor data opens 11 holds (small) and 96 (full).
3. **Orders through bridge tables.** `order_line` resolves order ↔ product and `allocation` resolves order line ↔ batch (both m:n). Status changes are only legal if they are a row of `order_status_transition` (8 allowed steps).

### Normalization (3NF) and the one exception

The rule we checked table by table is that **every fact is written in one place**: each non-key column depends on the key, the whole key and nothing but the key ([notes, 3NF table](../schema/notes.md#why-this-is-in-3nf-with-one-documented-exception-final-t-39)). Example: the expiry date lives on `batch`, not on `product`, because every lot expires on its own day; the product of a hold is reached through `batch_id` and is never copied, so it cannot disagree.

**One deliberate exception: `allocation`.** Its row is identified by order + batch, because the batch already determines the product. So `(order_id, batch_id)` is the candidate key and the primary key `(order_id, product_id, batch_id)` is only a superkey. `product_id` is therefore a copy of `batch.product_id`, and `allocation` is not in 2NF/3NF: we say so instead of claiming it is. We keep the copy because it is needed for the foreign key to `order_line (order_id, product_id)`. Its risk (an insulin line served with a paracetamol batch) is closed by a composite foreign key `allocation (batch_id, product_id)` → `batch (batch_id, product_id)`, with its own test ([PR #96](https://github.com/shelfwise-medical/shelfwise-db/pull/96), reviewed by Leviscus, who corrected our first "3NF" claim).

**Stored versus calculated stock.** The schema stores no stock total. Chanbopha's final benchmark (T-33, [report](benchmarks/Plan%26Report/benchmark_t33_report.md)) measured both designs on the full dataset with identical answers: a trigger-maintained stock table reads the shortage list 4.8 times faster (30 ms to 6 ms), costs 6 to 14% more per bulk write and 0.26% more storage. **We kept stock calculated** ([decision record](decision-record.md#stock-design-decision-calculated-versus-stored-t-33-14-december-2026)): it cannot disagree with its history, which matters for medicines, and with the covering index (T-31) 30 ms is already instant for a list the planner opens a few times a day. The stored design would be a second deliberate copy of `SUM(qty)` like `allocation`; it stays ready if the volume grows.

### Constraint and trigger installation contract

`schema/schema.sql` creates the tables, indexes and the order triggers (no negative stock T-10, status steps T-11, atomic picking T-30, cancellation T-36). `integrity/cold-chain.sql` adds the cold-chain triggers (excursion opens a hold, only `quality` staff close it, audit rows on open and close, no pick from held stock). `ingest/ingest.py --rebuild` installs **both before loading any data** (T-28, [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86)), so the generated data passes through the same rules as a live write. T-27 ([PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57), [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83)) left one definition per trigger and added the index `stock_movement (batch_id, location_id)` that the negative-stock trigger needs: the full generator went from about 7 minutes to 38 s, and a second load rejects 0 rows. The [T-27 receipt](../integrity/tests-t27.out) shows **27/27** on the small and full datasets. It was renewed on 13 December for the integrated build ([PR #112](https://github.com/shelfwise-medical/shelfwise-db/pull/112)): the 9 December version compared a build with quarantine holds against the generator's database without holds, so it reported 19/27 once the cold chain was switched on, although nothing was rejected.

### Evidence: the rejection suite

- **T-06, the broad suite** ([`schema/tests.sql`](../schema/tests.sql), receipt [`tests-output.txt`](../schema/tests-output.txt)): **67 of 67 as expected**, 61 bad `INSERT`s rejected with the exact SQLite error and 6 valid rows accepted. Every `UNIQUE`, `CHECK` and all 18 foreign keys have at least one test, each against a valid fixture so that only one constraint can fail. The suite also caught real defects: against the schema merged in PR #39 it passed only 38 of 49, because the date checks used `=` instead of `IS` and accepted `'hola'` as a date.
- **Focused date/time tests** ([`integrity/test_integrity_corrections.py`](../integrity/test_integrity_corrections.py), PR #57): 94/94, every date and time column against leap days, impossible dates, wrong separators and time zones.
- **Trigger tests** live with their owners in `integrity/` (T-10, T-11, T-29, T-30, T-36, cold chain); the schema section only relies on them.

**Rules we deliberately do not enforce in the schema:**
- `audit_log` is meant to be insert-only, but a manual `UPDATE` or `DELETE` would be accepted.
- The role of the person ("only quality closes a hold") is checked by triggers on a typed name, not an authenticated user (no logins, cut list).
- A hold may be closed as `destroyed` once the stock in that room is zero; the trigger checks `SUM(qty) = 0`, so a transfer out also satisfies it (known limit, Decision D).

## 3. Ingestion

**Owner: Roberto Navia Guillen.**

**Raw files and reproducibility.** The generator ([generator/generate.py](../generator/generate.py), seed 42) plays the outside world: it writes one CSV file per table into `data/raw/`, including deliveries and sensor readings that are deliberately sent twice. Running it twice gives byte-identical files (SHA-256 of every file and one fingerprint of all files; small `e2c3aa52387dfd10...`, full `920f534c4a1f8393...`).

| Dataset | Movements read / stored | Sensor readings read / stored | Re-sent rows absorbed |
|---|---|---|---|
| Small | 1,003 / 1,002 | 289 / 288 | 1 + 1 |
| Full | 118,008 / 117,993 | 64,548 / 64,227 | 15 + 321 |

**Build and load order.** `ingest/ingest.py --rebuild` builds a new database from `schema/schema.sql` (tables, `STRICT`, keys, `CHECK`s, indexes, the negative-stock and order-status triggers) and then `integrity/cold-chain.sql` (excursion, hold audit, authorised close and held-pick triggers), before any row is loaded. Each trigger is defined in exactly one file. Files load parents before children with `PRAGMA foreign_keys = ON`; the stock file loads before the sensor file, so the excursion trigger sees the stock of every room when it opens a hold.

**Bound parameters and idempotence.** Every value reaches SQLite as a named bound parameter, never pasted into SQL text. Every `INSERT` is an `UPSERT` on the natural key: movements and readings are facts (`ON CONFLICT DO NOTHING`, keys `source_ref` and `(location_id, ts)`), master data is updated only when a value really changed (`DO UPDATE ... WHERE (row) IS NOT (excluded)`), and workflow state (`batch.status`, order status and cancellation) is set only on the first insert, so a re-load can never undo a destruction or move an order back. Each file is one transaction.

**Verified result** ([ingest/check.py](../ingest/check.py), receipts [small](../ingest/evidence/seed42-small-2026-12-10-t28.txt) and [full](../ingest/evidence/seed42-full-2026-12-10-t28.txt), 10 December; the README's three commands were also run on a fresh clone with the small dataset):

| Check | Small | Full |
|---|---|---|
| Rejected rows, first / second load | 0 / 0 | 0 / 0 |
| Second load: inserted / updated | 0 / 0, every row absorbed | 0 / 0 |
| Foreign key problems | 0 | 0 |
| Source tables equal to the generator's own database (`EXCEPT` both ways) | equal | equal |
| Open quarantine holds, each with exactly one opening audit row; unchanged by the second load | 11 | 96 |
| First query: insulin (product 1) short by | 40 | 40 |
| `PRAGMA integrity_check` | ok | ok |

The generator's own database is the **pre-quarantine** baseline (no cold-chain triggers): there the first query gives the planted keys `(2, 32), (7, 50), (8, 20)` on the small dataset. The **integrated** build applies the holds, so held stock no longer counts: `(1, 40), (2, 207), (3, 12), (5, 20), (6, 21), (7, 50), (8, 20)` on the small dataset. Leviscus reproduced both datasets independently in their own checkout ([verification record](../ingest/evidence/T-28-independent-review-2026-12-10.md)).

**Reliability** (T-35, details in section 5): every raw file is read and checked before anything is written, so a damaged delivery is reported and the database is never half loaded.

**Limitations:** the raw files are seeded, not a real feed; the cut-off-line rule relies on the generator ending every line with a line break; the final fresh-clone verification of the frozen `main` is T-47 (Tue 15 Dec).

**Work packages:** [T-28 #61](https://github.com/shelfwise-medical/shelfwise-db/issues/61), [T-35 #68](https://github.com/shelfwise-medical/shelfwise-db/issues/68), [T-47 #80](https://github.com/shelfwise-medical/shelfwise-db/issues/80).

**Starting evidence:** [Generator](../generator/generate.py), [Generator instructions](../generator/README.md), [Loader](../ingest/ingest.py), [Ingestion check](../ingest/check.py), [Ingestion evidence](../ingest/evidence/), [Explicit cold-chain CSV compatibility test](../integrity/test_cold_chain_ingest.py), [Compatibility receipt](../integrity/tests-cold-chain-integrated.out). Normal `--rebuild` activation was independently verified on 10 December (T-28, PR #91); the final frozen-main fresh-clone verification remains T-47.

## 4. Queries and index evidence

**Owner: Smit Vekariya.**

### Headline query and safe-stock rules (`UC1_shortage_list`)

The inventory planner's primary question (*"Which products have insufficient safe available stock for outstanding customer orders, and how much more is needed?"*) is implemented in [`queries/first-query.sql`](../queries/first-query.sql) and documented in [`queries/definitions.md`](../queries/definitions.md). Every rule from the [decision record](decision-record.md) is enforced in SQL:

- **Strict expiry boundary (Decision B / T-02):** only batches with `batch.status = 'released'` and `batch.expiry_date > :as_of_date` (default `'2026-03-16'`) contribute to `eligible_stock_qty`.
- **Room-level quarantine holds (Decision C / T-03):** stock in a `(batch_id, location_id)` slice is excluded via a single `NOT EXISTS` predicate against `quarantine_hold` (`to_ts IS NULL`), so stock that is both expired and quarantined is never subtracted twice, while unquarantined rooms of a multi-room batch remain available.
- **Allocated-only reservations & T-29 reservation cap (Decision A / T-14 / T-29):** only `customer_order.status = 'allocated'` reserves stock (`picked` and `packed` orders are already deducted in `stock_movement`). Under the agreed **T-29 rule**, each batch's reservation counts only up to that batch's eligible stock (`allocated_qty`); any excess reserved on stock that later became held or expired is isolated in `unsafe_reserved_qty` and added to `shortage_qty`, keeping `safe_available_qty >= 0` across all products (verified 29/29 checks in [`integrity/test_t29.py`](../integrity/test_t29.py) and receipt [`integrity/tests-t29.out`](../integrity/tests-t29.out)).

| Build mode | Small dataset (`seed 42`) shortage key `(product_id, shortage_qty)` | Full dataset (`seed 42`) |
|---|---|---|
| **Pre-quarantine baseline** (generator DB, no cold-chain triggers) | `(2, 32), (7, 50), (8, 20)` | 11 planted shortages (`(5, 60)` highest; insulin product 1 not yet short) |
| **Integrated build** (`ingest.py --rebuild`, triggers active) | `(2, 207), (7, 50), (1, 40), (6, 21), (5, 20), (8, 20), (3, 12), (4, 8)` | Cold room 2 excursion opens 96 holds; Monday insulin order (product 1) is short by **40** |

**T-29 edge case, fixed on 14 December 2026:** a reservation on a batch whose rooms are **all** under an open quarantine hold used to drop out of `reserved_by_batch` (1 batch on small, 17 on full). It now counts in full as `unsafe_reserved_qty`, because that stock cannot be picked. The small key gains product 4 (short by 8); the full key keeps 17 rows and the insulin shortage of 40, and its total deficit goes from 738 to 827 units ([decision record](decision-record.md#t-29-reservations-on-batches-whose-rooms-are-all-held-14-december-2026)).

### Named queries UC1–UC7 (`queries/queries.sql`)

All seven charter use cases are collected with bound parameters (`:name`) in [`queries/queries.sql`](../queries/queries.sql), executed by [`queries/run_queries.py`](../queries/run_queries.py) on the integrated small and full datasets (21/21 checks pass), and saved in [`queries/outputs/`](../queries/outputs/):

| Use case | Named query | Owner | Bound parameters | Committed output |
|---|---|---|---|---|
| UC1 | `shortage_list` | Smit Vekariya (T-14, T-29) | `:as_of_date` | [`queries/outputs/UC1_shortage_list.txt`](../queries/outputs/UC1_shortage_list.txt) |
| UC2 | `fefo_pick_list` | Anshpreet Singh (T-37) | `:order_id`, `:as_of_date` | [`queries/outputs/UC2_fefo_pick_list.txt`](../queries/outputs/UC2_fefo_pick_list.txt) |
| UC3 | `excursion_batches` | Chengpu Li (T-38 draft, T-40) | `:location_id`, `:from_ts`, `:to_ts` | [`queries/outputs/UC3_excursion_batches.txt`](../queries/outputs/UC3_excursion_batches.txt) |
| UC4 | `recall_trace` | Chengpu Li (T-38 draft, T-40) | `:batch_id` | [`queries/outputs/UC4_recall_trace.txt`](../queries/outputs/UC4_recall_trace.txt) |
| UC5 | `expiring_soon` | Smit Vekariya (T-40) | `:as_of_date`, `:days` | [`queries/outputs/UC5_expiring_soon.txt`](../queries/outputs/UC5_expiring_soon.txt) |
| UC6 | `quarantine_queue` | Chengpu Li / Ian Okach (T-40) | none | [`queries/outputs/UC6_quarantine_queue.txt`](../queries/outputs/UC6_quarantine_queue.txt) |
| UC7 | `stock_by_location` | Erick Liebisch / Ian Okach (T-40) | `:product_id` | [`queries/outputs/UC7_stock_by_location.txt`](../queries/outputs/UC7_stock_by_location.txt) |

The Datasette interface configuration in [`interface/metadata.yml`](../interface/metadata.yml) uses the same parameterized SQL (synchronized with T-29); final interface screenshots are supplied by Ian Okach under [T-41 #74](https://github.com/shelfwise-medical/shelfwise-db/issues/74).

### Controlled before/after index proof (T-31)

- **Tested index (added to [`schema/schema.sql`](../schema/schema.sql)):** `CREATE INDEX ix_movement_batch_location_qty ON stock_movement(batch_id, location_id, qty);`
- **Dataset & method:** Full dataset (`seed 42`, `117,993` `stock_movement` rows, `14,755` `order_line` rows) via [`docs/benchmarks/IndexProof/index_proof.py`](benchmarks/IndexProof/index_proof.py) and receipt [`docs/benchmarks/IndexProof/index-proof-full.txt`](benchmarks/IndexProof/index-proof-full.txt). One warm-up run followed by **5 interleaved runs** (`before` vs. `after`) on identical database copies, verifying identical query output (11 shortage rows).

| Metric | Before (`ix_movement_batch_location`) | After (`ix_movement_batch_location_qty`) | Difference / impact |
|---|---|---|---|
| `EXPLAIN QUERY PLAN` on `sm` | `SEARCH sm USING INDEX ix_movement_batch_location (batch_id=?)` | `SEARCH sm USING COVERING INDEX ix_movement_batch_location_qty (batch_id=?)` | Eliminates 117,993 table heap lookups |
| Median query time (5 interleaved runs) | **256.227 ms** | **29.701 ms** | **8.63× faster** (-88.4 %) |
| Min – max query time | 223.740 – 291.442 ms | 28.744 – 33.645 ms | Tighter tail latency |
| Database file size | 17,625,088 bytes | 20,307,968 bytes | **+2.56 MiB** |
| Bulk insert cost (5,000 movements) | 6.04 µs/row | 26.93 µs/row | +20.89 µs/row |

**Conclusion:** Including `qty` as the third column turns the `(batch_id, location_id)` B-tree into a **covering index** for `eligible_batch_location_stock`, allowing SQLite to aggregate `SUM(sm.qty)` directly from index pages without reading `stock_movement` table rows and cutting median latency from 256.23 ms to 29.70 ms for a modest +2.56 MiB storage cost.

**Work packages:** [T-29 #62](https://github.com/shelfwise-medical/shelfwise-db/issues/62), [T-31 #64](https://github.com/shelfwise-medical/shelfwise-db/issues/64), [T-40 #73](https://github.com/shelfwise-medical/shelfwise-db/issues/73), [T-37 #70](https://github.com/shelfwise-medical/shelfwise-db/issues/70), [T-38 #71](https://github.com/shelfwise-medical/shelfwise-db/issues/71), [T-41 #74](https://github.com/shelfwise-medical/shelfwise-db/issues/74).
## 5. Security, integrity and evaluation

**Owners: Anshpreet Singh (order integrity), Chengpu Li (cold-chain integrity), Smit Vekariya (injection), Chanbopha Rin (benchmark), Roberto Navia Guillen (concurrency and reliability).**

- [x] **Anshpreet:** Explain atomic picking, allowed transitions, FEFO and cancellation compensation. Show the accepted and rejected cases, including held/expired stock and all-or-nothing transaction behavior. Link [T-30 #63](https://github.com/shelfwise-medical/shelfwise-db/issues/63), T-29 ([PR #102](https://github.com/shelfwise-medical/shelfwise-db/pull/102)), [T-36 #69](https://github.com/shelfwise-medical/shelfwise-db/issues/69) and [T-37 #70](https://github.com/shelfwise-medical/shelfwise-db/issues/70). Starting evidence: [Order rules](../integrity/order-rules.md), [T-10/T-11 receipts](../integrity/), [T-27 receipt](../integrity/tests-t27.out).
- [ ] **Chengpu:** Explain the product-specific 30-minute excursion rule, room-level hold, quality closure, release/destruction audit and incident/recall queries. Link the agreed Decision D and integrated small/full evidence; distinguish role-field checks from authenticated identity and record any remaining audit limitation. Link [T-04/T-12/T-13 carry-over #31](https://github.com/shelfwise-medical/shelfwise-db/issues/31) and [T-38 #71](https://github.com/shelfwise-medical/shelfwise-db/issues/71). Starting evidence: [Cold-chain rules](../integrity/cold-chain-rules.md), [SQL](../integrity/cold-chain.sql), [Integration notes](../integrity/cold-chain-integration.md), [63-check receipt](../integrity/tests-cold-chain-integrated.out), [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16).
**SQL injection self-test (Smit Vekariya, [T-32 #65](https://github.com/shelfwise-medical/shelfwise-db/issues/65)):** Every named query in [`queries/queries.sql`](../queries/queries.sql) and every Datasette query/form in [`interface/metadata.yml`](../interface/metadata.yml) binds external input through SQLite named parameters (`:as_of_date`, `:order_id`, `:batch_id`, `:location_id`, `:product_id`, `:days`), never string interpolation. In [`docs/benchmarks/Injection/test_injection.py`](benchmarks/Injection/test_injection.py) (receipt [`docs/benchmarks/Injection/injection-small.txt`](benchmarks/Injection/injection-small.txt), 9/9 checks pass on the small dataset), string-concatenated control queries exposed to `' OR '1'='1` leak every row in `product` (20/20 rows) and `order_line` (170/170 rows), whereas the bound queries treat `' OR '1'='1`, `2026-03-16' OR '1'='1' --`, `UNION SELECT`, and `'; DROP TABLE product; --` strictly as literal data values, returning 0 matching rows and leaving all 20 `product` rows intact. **Limit:** parameterization protects SQL parsing against tainted values, but application-level authentication and authorization are out of scope (cut list).
- [x] **Chanbopha:** Compare calculated versus stored stock under the final rules. Establish identical answers before comparing read time, write cost and storage; report measured values and recommendation. Link [T-33 #66](https://github.com/shelfwise-medical/shelfwise-db/issues/66), [preliminary report](benchmarks/Plan%26Report/benchmark_report.md) and final benchmark evidence separately.
### Order integrity (Anshpreet Singh)

The database itself refuses an impossible order or stock change, whichever program writes it: every rule below is a trigger in [`schema/schema.sql`](../schema/schema.sql), and SQLite undoes the whole statement when one of them raises an error. Stock is not a stored number but the sum of an append-only ledger (`stock_movement`), so corrections are new rows, never edits ([order rules](../integrity/order-rules.md), sections 3, 4 and 7).

| Rule | Trigger | Accepted | Rejected (message) | Evidence |
|---|---|---|---|---|
| No negative stock (T-10) | `trg_no_negative_stock`, before a movement | a pick of exactly the stock on hand | one unit more: *Negative stock: movement exceeds stock of this batch in this location* | [T-10](../integrity/test_t10.py), [T-27 receipt](../integrity/tests-t27.out) |
| Only allowed status steps (T-11) | `trg_order_status_transition`; the pairs are rows of `order_status_transition` | `created → allocated` | `created → shipped`, any step backwards, anything out of `shipped` or `cancelled`: *Invalid order status transition* | [T-11](../integrity/tests-t11.out) |
| Atomic picking (T-30, decision A) | `trg_pick_order_check` + `trg_pick_order_movements` | `allocated → picked` writes one pick row per allocation and room, in the same statement | expired or destroyed lot; held stock: *Cannot pick stock under active quarantine hold*; too little stock; no pick time; no allocations; since T-29 also a line not fully allocated (*Order is not fully allocated*) and stock that other allocated orders reserve (*other allocated orders reserve part of it*) | [23/23](../integrity/tests-t30.out), [PR #99](https://github.com/shelfwise-medical/shelfwise-db/pull/99); T-29: [test_t29.py](../integrity/test_t29.py), [PR #102](https://github.com/shelfwise-medical/shelfwise-db/pull/102) |
| Cancellation puts stock back (T-36) | `trg_cancel_restock` | cancelling a picked or packed order writes one `adjustment` per pick row (`cancel:` + pick reference, opposite qty) | cancelling a shipped order; a cancel without `cancelled_at` changes neither the order nor the stock | [26/26](../integrity/tests-t36.out), [PR #100](https://github.com/shelfwise-medical/shelfwise-db/pull/100) |
| First expiring, first out (T-37, UC2) | named query `fefo_pick_list` with bound `:order_id`, `:as_of_date` | lots in expiry order, split over rooms | never an expired, destroyed or held lot, never stock reserved by another allocated order; a `SHORT` row for what is missing | [15/15](../queries/tests-fefo-pick-list.out), [PR #101](https://github.com/shelfwise-medical/shelfwise-db/pull/101) |

**All or nothing.** The key test of T-30 is an order with a good line and a line on held insulin: the pick is refused, the order stays `allocated` and *no* movement is written, not even for the good line. The same holds for a cancel that fails a `CHECK`. This is what decision A asked for: a reservation becomes a physical deduction in one step, so stock is never counted twice (reserved *and* picked) or lost (status changed, movement missing).

**Reservation versus deduction.** Only `allocated` orders reserve stock. Once picked, the stock is deducted in the ledger and the allocation stops counting. A cancelled order nets to zero in the ledger: its pick rows stay and its cancel rows balance them, so the history of who took what and when is kept ([T-36 receipt](../integrity/tests-t36.out), generated small dataset: every cancelled order nets to zero).

**One rule in three places (T-29).** The shortage query, `fefo_pick_list` and the picking trigger used to disagree in two cases reported on 11 December. With 100 ordered and 60 allocated, FEFO listed PICK 60 and the order could be picked as if it were complete. With 30 eligible units of which another order reserved 25, FEFO showed PICK 5 / SHORT 5 for a second order allocated 10, but the trigger accepted it and deducted 10. Now all three use the same rule: the free stock of a batch for an order is its eligible stock minus what *other* allocated orders reserve, never below zero, and only allocated units count toward a line. So both orders are refused, FEFO shows the missing units as `SHORT`, the first query counts them as shortage, and an accepted pick writes exactly the rooms FEFO lists. `integrity/test_t29.py` runs every allocated order of the small and full datasets through both FEFO and the trigger: they agree on every one, and both answer keys are unchanged.

**Planted cases.** On the generated small dataset the Monday insulin order (40 pens, case 6) gets an empty pick list and a `SHORT 40` row, because its only lot is held in cold room 2; the expired *hidden* batch (250 units) is never offered; the 4 batches expiring within 30 days are offered first.

**Limits.** Pick rows carry `created_by = 0` (system), because `customer_order` has no picker column yet. SQLite does not authenticate the caller: the application must pass the real staff member. The rules rely on SQLite running one writer at a time; on PostgreSQL the negative-stock check would need a row lock or a stored balance (order rules, section 3). For stock that became unsafe after it was allocated (T-29), the proposal is that the first query counts a reservation only up to the eligible stock of its batch and reports the rest as shortage (the 50 / 30 case: safe available 0 instead of −20, 20 unsafe), as `fefo_pick_list` already does; it is in review with Smit, who owns T-29 ([decision record](decision-record.md)). Still open: a batch whose rooms are all held drops out of the first query with its reservation; counting it would change the answer keys.

### Concurrency and reliability (Roberto Navia Guillen)

**Concurrency** ([T-34 #67](https://github.com/shelfwise-medical/shelfwise-db/issues/67), [test and explanation](../concurrency/README.md), receipts [small](../concurrency/evidence/concurrency-small-2026-12-10.txt) and [full](../concurrency/evidence/concurrency-full-2026-12-10.txt)). Four separate processes worked on one database file at the same time for 10 s per configuration: a sensor writer, a receiving writer, a picker that reads the stock and then picks in one transaction, and the planner running the first query. All triggers were installed.

| Full dataset | `database is locked` | Committed writes/s |
|---|---|---|
| Rollback journal (default), no `busy_timeout` | 99.4 % of attempts | 2 |
| Rollback journal, `busy_timeout` 5000 ms | 0 | 12 |
| WAL, no `busy_timeout` | 70.6 % | 467 |
| **WAL, `busy_timeout` 5000 ms, `BEGIN IMMEDIATE`** | **0 of 3,906** | **388** |
| WAL, `busy_timeout` 5000 ms, plain `BEGIN` for the picker | 24.8 % (all picker) | 371 |

Three findings. Without `busy_timeout` a busy writer gives up at once, so most writes are refused. With the rollback journal the planner's half-second query blocks every writer; WAL lets reads and writes run side by side. A transaction that reads and then writes must start with `BEGIN IMMEDIATE`: with plain `BEGIN` SQLite cannot upgrade it to a writer after another write, and `busy_timeout` does not help. No configuration lost or corrupted data: every committed row was present, no stock was negative, the 96 holds were unchanged and `integrity_check` was ok. The small dataset gave the same pattern.

**Engine decision** ([decision record](decision-record.md#engine-decision-concurrency-test-t-34-10-december-2026)): keep SQLite, with WAL, `busy_timeout` = 5000 ms and `BEGIN IMMEDIATE`. The recommended setting committed about 100 times the busiest minute of the full dataset (233 movements) with zero errors. PostgreSQL would be needed only for several warehouses or writers on other machines, which the charter excludes. **Limits:** one laptop, four processes, seeded data, timings vary between runs; backup and recovery after a disk failure were not tested.

**Reliability** ([T-35 #68](https://github.com/shelfwise-medical/shelfwise-db/issues/68), [PR #94](https://github.com/shelfwise-medical/shelfwise-db/pull/94), [evidence table](../ingest/README.md#evidence-10-december-2026-t-35-reliability-small-dataset), [receipt](../ingest/evidence/reliability-small-2026-12-10.txt)). The loader now reads and checks every raw file before it writes anything. `ingest/test_reliability.py` damages copies of the raw files and passes 53 of 53 checks:

- **Missing file, empty file, wrong header, damaged bytes:** the run stops with "Nothing was loaded", and the database is byte-for-byte unchanged (SHA-256), also with `--rebuild`. Before T-35, a wrong header in the last file stopped the run after the first nine files were already committed.
- **Corrupt rows** (too few or too many fields, text in a number, unknown batch, impossible timestamp): each one is skipped and written to `data/rejects.csv` with file, line and reason; every other row is stored, so the content equals the clean load.
- **Cut-off last line:** a cut can leave a row that still looks valid (`PCK-000571` received as `PCK-000`). The loader rejects a last line without a line break. When the complete file arrives, the row is stored once, with 0 rejects.

Each file is one transaction, and the preflight check runs before the first one, so a load is never half done. **Limit:** a damaged row in the middle of a file is detected only if it breaks a type, key or `CHECK` rule; a wrong but valid-looking value (for example 12 instead of 21) cannot be detected by the database.

**Historical handover for shared evidence and final evaluation:** Link the [AI verification log](ai-log.md), [Requirements](requirements.md), [Demo plan](demo-plan.md) and [T-47 frozen-main verification #80](https://github.com/shelfwise-medical/shelfwise-db/issues/80) when available. Ian supplies the final interface/demo and rehearsal evidence ([T-41 #74](https://github.com/shelfwise-medical/shelfwise-db/issues/74), [T-43 #76](https://github.com/shelfwise-medical/shelfwise-db/issues/76), [T-46 #79](https://github.com/shelfwise-medical/shelfwise-db/issues/79)); Leviscus integrates the summary during the final edit. Each member writes their own authentic AI-log and portfolio reflection contribution; link the actual reflection file under [T-49 #82](https://github.com/shelfwise-medical/shelfwise-db/issues/82).

**Historical starting verification boundary (9 December):** PRs #57, #83, #56 and #16 are merged; `main` at `f609f09` matches the tested cold-chain candidate. T-27 recorded 94/94 focused and 27/27 integration checks, full baseline generation 38.268 s, rebuild 34.478 s, repeat 3.222 s. Cold-chain checks recorded 31/31 replay/fixture and 32/32 CSV compatibility checks (overlapping scenarios), 11/96 holds, one opening audit per hold, insulin shortage 40 in both datasets, zero valid-load rejects and exact replay stability. Full explicitly activated ingestion took 73.132 s, not a controlled comparison with the earlier baseline. Final T-28 default integration, T-04 formal agreement, broader T-06/T-13 coverage, T-29/T-30 and final measured proof remain outstanding. These observations are starting evidence, not final system acceptance or a production safety guarantee.


## Final submission update — 22 December 2026

The project presented on 17 December, and the team recorded the final pitch with the live interface on 21 December. [Final video](../demo/video/shelfwise-demo.mp4) is now linked from the main README (PR #124); Ian's refined interface is merged (PR #123). The final [README](../README.md) contains the seven must-have criteria, owners, milestones and delivered evidence, and [docs/evidence.md](evidence.md) indexes the measured proofs. The Product Owner cut list is recorded in the charter (PR #122). All eight AI-log entries are delivered (PR #120). The supplemental [22 December review](../ingest/evidence/source-snapshot-review-2026-12-22.md) reproduces core results from verified source files; see also the [actual Python 3.14 fresh-clone receipt](../ingest/evidence/fresh-clone-2026-12-22.txt). Team members submit their own portfolio and project URLs by **8 January 2027, 23:55** and make sure Ulno can read both repositories and the video. [Contribution and reflection links](team.md#individual-reflections-t-49).
