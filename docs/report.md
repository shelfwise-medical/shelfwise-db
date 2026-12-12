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
- [ ] **Leviscus:** Summarize the eight members' actual contributions and ownership, including both pods, Product Owner and process keeper. Link the contribution record and evidence of implementation, testing, review, debugging and demonstration; do not treat an assignment alone as a completed contribution. Related final evidence register: [T-44 #77](https://github.com/shelfwise-medical/shelfwise-db/issues/77).

**Starting evidence:** [Story](story.md), [Charter](charter.md), [Team and contribution record](team.md), [Sprint plan](sprint-plan.md), [Requirements](requirements.md), [Demo plan](demo-plan.md). The story is fictional and the data are seeded; do not present either as actual patient or warehouse data.

## 2. Schema

**Owner: Erick Liebisch.**

- [ ] Explain the final ER model, primary and foreign keys, `STRICT` tables, key constraints and natural keys; justify normalization (3NF) and the eventual stored/calculated-stock choice with T-33 evidence.
- [ ] Explain room-level quarantine, the movement ledger, order/line/allocation relationships, and the final constraint and trigger installation contract. Link the final diagram and schema notes.
- [ ] Link the constraint rejection suite and exact SQLite errors; distinguish focused date/time tests from the broader T-06 suite. Record any intentionally unenforced rule.

**Work packages:** [T-39 #72](https://github.com/shelfwise-medical/shelfwise-db/issues/72), [T-27 #60](https://github.com/shelfwise-medical/shelfwise-db/issues/60), [T-06 carry-over #28](https://github.com/shelfwise-medical/shelfwise-db/issues/28), [T-33 #66](https://github.com/shelfwise-medical/shelfwise-db/issues/66).

**Starting evidence:** [Schema](../schema/schema.sql), [ER diagram](../schema/er-diagram.md), [Schema notes](../schema/notes.md), [Decision record](decision-record.md), [PR #57 date/replay corrections](https://github.com/shelfwise-medical/shelfwise-db/pull/57), [PR #83 trigger/index consolidation](https://github.com/shelfwise-medical/shelfwise-db/pull/83), [T-27 test receipt](../integrity/tests-t27.out). The canonical T-10/T-11 triggers remain in the schema; cold-chain SQL resides in `integrity/`. The final location convention is subject to Product Owner confirmation.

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

**Starting evidence:** [Generator](../generator/generate.py), [Generator instructions](../generator/README.md), [Loader](../ingest/ingest.py), [Ingestion check](../ingest/check.py), [Ingestion evidence](../ingest/evidence/), [Explicit cold-chain CSV compatibility test](../integrity/test_cold_chain_ingest.py), [Compatibility receipt](../integrity/tests-cold-chain-integrated.out). At 9 December, explicit pre-load activation has been verified, but normal `--rebuild` activation and final fresh-clone evidence are pending T-28/T-47.

## 4. Queries and index evidence

**Owner: Smit Vekariya.**

- [ ] State the headline query and explain safe available stock, strict expiry, allocated-only reservations, room-level holds and the agreed T-29 rule for invalidated reservations. Link the fixture and final small/full answer keys, clearly identifying baseline versus post-excursion results.
- [ ] Collect the named UC1–UC7 queries from their owners into `queries/queries.sql`, with bound parameters and one committed output for each. Link the final Datasette interface evidence supplied by Ian (T-41); Ian remains the interface/demo owner.
- [ ] Present a controlled before/after index comparison using `EXPLAIN QUERY PLAN`, five interleaved full-dataset timings, median and min–max. State the tested index, dataset, method, units and conclusion. Explain the result rather than just pasting a timing.

**Work packages:** [T-29 #62](https://github.com/shelfwise-medical/shelfwise-db/issues/62), [T-31 #64](https://github.com/shelfwise-medical/shelfwise-db/issues/64), [T-40 #73](https://github.com/shelfwise-medical/shelfwise-db/issues/73), [T-37 #70](https://github.com/shelfwise-medical/shelfwise-db/issues/70), [T-38 #71](https://github.com/shelfwise-medical/shelfwise-db/issues/71), [T-41 #74](https://github.com/shelfwise-medical/shelfwise-db/issues/74).

**Starting evidence:** [Query definitions](../queries/definitions.md), [First query](../queries/first-query.sql), [Decision record](decision-record.md), [Benchmark directory](benchmarks/), [T-27 lookup plan and single-run measurements](../integrity/tests-t27.out), [Datasette configuration](../interface/metadata.yml), [Interface instructions](../interface/README.md). T-27 is not the final five-run T-31 index proof. Do not claim the reservation rule or all seven named queries are complete until the corresponding evidence exists.

## 5. Security, integrity and evaluation

**Owners: Anshpreet Singh (order integrity), Chengpu Li (cold-chain integrity), Smit Vekariya (injection), Chanbopha Rin (benchmark), Roberto Navia Guillen (concurrency and reliability).**

- [x] **Anshpreet:** Explain atomic picking, allowed transitions, FEFO and cancellation compensation. Show the accepted and rejected cases, including held/expired stock and all-or-nothing transaction behavior. Link [T-30 #63](https://github.com/shelfwise-medical/shelfwise-db/issues/63), T-29 ([PR #102](https://github.com/shelfwise-medical/shelfwise-db/pull/102)), [T-36 #69](https://github.com/shelfwise-medical/shelfwise-db/issues/69) and [T-37 #70](https://github.com/shelfwise-medical/shelfwise-db/issues/70). Starting evidence: [Order rules](../integrity/order-rules.md), [T-10/T-11 receipts](../integrity/), [T-27 receipt](../integrity/tests-t27.out).
- [ ] **Chengpu:** Explain the product-specific 30-minute excursion rule, room-level hold, quality closure, release/destruction audit and incident/recall queries. Link the agreed Decision D and integrated small/full evidence; distinguish role-field checks from authenticated identity and record any remaining audit limitation. Link [T-04/T-12/T-13 carry-over #31](https://github.com/shelfwise-medical/shelfwise-db/issues/31) and [T-38 #71](https://github.com/shelfwise-medical/shelfwise-db/issues/71). Starting evidence: [Cold-chain rules](../integrity/cold-chain-rules.md), [SQL](../integrity/cold-chain.sql), [Integration notes](../integrity/cold-chain-integration.md), [63-check receipt](../integrity/tests-cold-chain-integrated.out), [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16).
- [ ] **Smit:** Describe bound parameters at the external input boundary and show the injection self-test: vulnerable string-built query versus safe bound query in a disposable test. Link [T-32 #65](https://github.com/shelfwise-medical/shelfwise-db/issues/65), the script and committed output; check the final named queries and interface inputs. Do not claim security of untested inputs.
- [ ] **Chanbopha:** Compare calculated versus stored stock under the final rules. Establish identical answers before comparing read time, write cost and storage; report measured values and recommendation. Link [T-33 #66](https://github.com/shelfwise-medical/shelfwise-db/issues/66), [preliminary report](benchmarks/Plan%26Report/benchmark_report.md) and final benchmark evidence separately.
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

**Shared evidence and final evaluation:** Link the [AI verification log](ai-log.md), [Requirements](requirements.md), [Demo plan](demo-plan.md) and [T-47 frozen-main verification #80](https://github.com/shelfwise-medical/shelfwise-db/issues/80) when available. Ian supplies the final interface/demo and rehearsal evidence ([T-41 #74](https://github.com/shelfwise-medical/shelfwise-db/issues/74), [T-43 #76](https://github.com/shelfwise-medical/shelfwise-db/issues/76), [T-46 #79](https://github.com/shelfwise-medical/shelfwise-db/issues/79)); Leviscus integrates the summary during the final edit. Each member writes their own authentic AI-log and portfolio reflection contribution; link the actual reflection file under [T-49 #82](https://github.com/shelfwise-medical/shelfwise-db/issues/82).

**Starting verification boundary (9 December):** PRs #57, #83, #56 and #16 are merged; `main` at `f609f09` matches the tested cold-chain candidate. T-27 recorded 94/94 focused and 27/27 integration checks, full baseline generation 38.268 s, rebuild 34.478 s, repeat 3.222 s. Cold-chain checks recorded 31/31 replay/fixture and 32/32 CSV compatibility checks (overlapping scenarios), 11/96 holds, one opening audit per hold, insulin shortage 40 in both datasets, zero valid-load rejects and exact replay stability. Full explicitly activated ingestion took 73.132 s, not a controlled comparison with the earlier baseline. Final T-28 default integration, T-04 formal agreement, broader T-06/T-13 coverage, T-29/T-30 and final measured proof remain outstanding. These observations are starting evidence, not final system acceptance or a production safety guarantee.
