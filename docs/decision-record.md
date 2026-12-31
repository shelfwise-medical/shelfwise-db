# ShelfWise Medical — Engineering decision record

[Project home](../README.md) · [Project story](story.md) · [Sprint plan](sprint-plan.md)

**Purpose:** Make the design choices for the final database project inspectable and revisable. Record evidence from *this project* as it becomes available; do not substitute benchmark numbers from individual portfolios for project results.

**Status:** This record includes the asynchronous Sprint 1 review compiled on 1 December 2026 and subsequent Sprint 2 decisions. Decisions A (picking and reservation), B (expiry eligibility) and C (room-level quarantine) were agreed during 1–3 December 2026, as documented below. Agreement does not imply that all associated queries, constraints or triggers have been implemented and verified. Decision D (temperature excursion and release) was agreed by Erick and Chengpu on 10 December 2026 (T-04). No in-person Sprint 1 review took place on 30 November.


| Decision | Options | Choice | Evidence | Cost accepted |
| --- | --- | --- | --- | --- |
| Operational database location and engine | Local SQLite; cloud database; on-premises PostgreSQL | **Decided by measurement (T-34, 10 Dec 2026):** one local SQLite file on the warehouse machine, with `journal_mode = WAL`, `busy_timeout` = 5000 ms on every connection and `BEGIN IMMEDIATE` for every read-then-write transaction. PostgreSQL is not needed for one warehouse. | [Story and offline requirement](story.md); [concurrency test](../concurrency/README.md): four processes (sensor, receiving, picker, planner) at once on the full dataset. Without `busy_timeout` 70.6 % (WAL) to 99.4 % (rollback journal) of attempts got `database is locked`; with WAL and `busy_timeout` 0 of 3,906, 388 committed writes per second (about 100 times the busiest minute of the seeded data), no write lost, `integrity_check` ok. With plain `BEGIN` and `busy_timeout`, the picker encountered 1,232 lock errors in 3,790 attempts (32.5 %); across all four processes the rate was 24.8 % (1,232 of 4,963 attempts). Recovery (backup and restore) not tested. | One writer at a time (writes queue for milliseconds, in rare cases over one second); database must stay on a local disk (WAL does not work on a network share); one machine is a single point of failure, so a tested backup is still needed; would need PostgreSQL for several warehouses or writers on other machines |
| What constitutes safe available stock? | Raw on-hand count; on-hand minus exclusions and prior reservations; lot-by-lot eligibility | **Agreed rules A-C:** strict expiry, allocated-only reservations, and room-level quarantine without double-counting exclusions. | [Definitions](../queries/definitions.md), [first query](../queries/first-query.sql), [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47). A/B and the room-level physical-stock filter are merged ([PR #52](https://github.com/shelfwise-medical/shelfwise-db/pull/52)). Independent small/full and manual-hold tests passed on `68c830e`; reservation reconciliation merged in PRs #102 and #103 (T-29, subject to the all-held reservation limitation documented below); automatic excursion integration is delivered in [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86) and independently verified in [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91). Earlier Sprint 1 results are preserved below. | More complex lot/location accounting and reservation state changes |
| How to handle cold-room excursions? | Alert only; automatically quarantine affected stock until documented release | **Agreed (Erick Liebisch, Chengpu Li, 10 Dec 2026, T-04):** room-level holds (Decision C); 30 continuous minutes out of range open a hold; only `quality` staff close it, with a new reason; `destroyed` only after the destruction movements; one audit row on open and one on close (Decision D). | [Schema v2](../schema/schema.sql); SQLite adaptation [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56) merged through [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16) on 9 December. [Evidence](../integrity/tests-cold-chain-integrated.out): 31/31 regression and 32/32 CSV compatibility checks; 11/96 holds, insulin shortage 40 in both. Owner agreement: Erick and Chengpu, 10 December (T-04, see Decision D). Normal rebuild activation: done in T-28, [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86) (`ingest.py --rebuild` installs the schema and `integrity/cold-chain.sql` before loading; `check.py` verifies the cold chain), independently verified in [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91) ([review](../ingest/evidence/T-28-independent-review-2026-12-10.md); receipts `ingest/evidence/seed42-small-2026-12-10-t28.txt` and `seed42-full-2026-12-10-t28.txt`: 11/96 holds, insulin short by 40). | False positives, audit/release workflow, validation and recovery effort |
| Quarantine granularity (decision C, T-03) | Whole batch (`batch.status`); only the stock in the affected room | **Agreed (Erick Liebisch, Chengpu Li, 3 Dec 2026):** quarantine only the stock of a batch **in the room that had the excursion**, stored in `quarantine_hold(batch_id, location_id, from_ts, to_ts, reason, opened_by, closed_by, outcome)`; open hold = `to_ts IS NULL`. `batch.status` keeps only whole-batch facts (`released`, `destroyed`), so the quarantine fact lives in one place. Moving held stock is a normal `transfer`. | Generator v1.1, full dataset: cold room 2 was out of 2-8 °C on 14 March 03:05-06:55 (47 readings, peak 14.0 °C); batches 511, 216 and 1470 had moved part of their stock to cold room 1 on 4, 6 and 8 March, before the excursion, so batch-wide quarantine would block good stock. 96 cold room 2 batches → 96 holds (11 small); the Monday insulin order is still short by 40 (its only batch is in cold room 2). Schema change merged in [PR #39](https://github.com/shelfwise-medical/shelfwise-db/pull/39); details in [schema notes](../schema/notes.md). | One more table and join in every availability query; the excursion trigger must find the stock per batch and location at the reading time; release is per hold, not per batch |
| Historical reporting and backups | Report directly on operational file; scheduled snapshot/export; remote operational DB | **Proposed:** report export (Parquet/DuckDB) only if workload justifies it; independent backup/recovery procedure required | [Sprint 3 plan](sprint-plan.md). **Export/backup not implemented or measured.** | Stale snapshots, refresh validation and monitoring; reporting export is not a backup by itself |

## How to add or change a decision

1. Name the decision, alternatives and the person proposing it.
2. Link a **project** issue, PR, code/test output, query plan or measured timing; if none exists, label the claim **proposal**.
3. State the failure mode or cost the team accepts, not only the benefit.
4. Record the team review date and whether the decision was approved, revised or rejected.
5. When superseded, keep a short dated note; do not silently overwrite the reasoning.


## Sprint 1 review — asynchronous close-out (compiled 1 December 2026)

**Review method:** Coordinator-led evidence assessment using GitHub, the Sprint Tracker and independent local tests. The planned 30 November meeting did not take place.

**Team approval:** No unanimous decisions or meeting attendance are claimed.

**Full close-out record:** [Sprint 1 asynchronous review](meetings/2026-11-30.md).

### Verified technical evidence

- Schema v1 and its ER diagram are merged.
- The seeded SQLite generator produces 174 order lines and 6 allocations in the small dataset. Its internal shortage and non-negative stock checks passed.
- The independently executed first shortage query returned product shortages of `(2, 58)`, `(7, 50)` and `(8, 34)` using both the explicit and fallback reference dates.
- Datasette startup was independently verified; all ten table JSON endpoints returned HTTP 200.
- Ian's Issue #14 was accepted and closed following the independent checks.

These results verify the small dataset and current implementation assumptions, not full-scale performance or final agreement on every operational policy.

### Design decisions open at Sprint 1 close-out

| Decision | Current position | Required agreement |
| --- | --- | --- |
| Picking versus reservation | **Proposed:** `allocated` reserves stock; `picked` deducts physical stock atomically | Anshpreet, Smit, Roberto, Erick |
| Expiry-date eligibility | **Agreed (T-02, 3 Dec 2026):** Batches are eligible only when `expiry_date > :as_of_date` (batches expiring on or before the reference date are excluded). Recorded in `queries/definitions.md` and `queries/first-query.sql`, and verified against generator v1.1 | Smit, Anshpreet, Erick, Chengpu |
| Cold-chain quarantine granularity | Unresolved at Sprint 1 close-out; subsequently agreed on 3 December 2026 (see Decision C below) | Erick, Chengpu |
| Calculated versus stored stock | Benchmark protocol exists; performance decision awaits project measurements; **decided 14 December 2026: calculated (see the T-33 decision below)** | Chanbopha, Erick |
| Temperature excursion and release | Proposed in Chengpu's PR #16; **agreed on 10 December 2026 (see Decision D below)** | Chengpu, Erick |

### Pending review at Sprint 1 close-out

- [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16): cold-chain schema compatibility and quarantine decision.
- [PR #23](https://github.com/shelfwise-medical/shelfwise-db/pull/23): generator documentation correction and archived seed-42 verification receipt. Awaiting review at Sprint 1 close-out; subsequently merged on 2 December 2026.
- [Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1): outstanding issue statuses and named owners.

**Conclusion:** Sprint 1 is closed for reporting purposes, with unfinished work explicitly carried forward. The unresolved decisions remain open until the responsible team members document their agreement and supporting evidence.


---

## Sprint 2 — Team decision updates (1–3 December 2026)

**Evidence source:** Team WhatsApp discussions reported by the project coordinator. These decisions are documented with their participants and dates. Agreement on a rule does not imply that its implementation has been merged or independently verified.

### Decision A — Picking and reservation accounting

**Status (7 December):** Agreed; generator and shortage-query accounting aligned. Negative-stock and status-transition triggers merged and independently tested; atomic pick/status behavior remains pending.

**Evidence:** Smit, 1 December at 14:52, confirmed alignment with Anshpreet's order rules. Roberto confirmed on 2 December that generator v1.1 implements the agreed rules.

**Agreed rule:**
- Only orders with status `allocated` reserve physical stock.
- On `allocated → picked`, negative `stock_movement` pick rows are inserted atomically with the status transition.
- `picked`, `packed`, `shipped` and `cancelled` orders are not counted as active reservations.

**Implementation:** Generator v1.1 merged in PR #25; [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47) implements allocated-only reservations in the [query](../queries/first-query.sql) and [definitions](../queries/definitions.md). Smit reported seed-42 small shortages (7, 50), (2, 32), (8, 20); his [full baseline](benchmarks/Plan%26Report/first-query-baseline.md) records all 11 planted shortages matching and a 236.078 ms median. These are contributor-reported results, not a new independent run. Subsequently, T-10/T-11 merged in [PR #53](https://github.com/shelfwise-medical/shelfwise-db/pull/53) and [PR #54](https://github.com/shelfwise-medical/shelfwise-db/pull/54). The coordinator independently confirmed their targeted tests and all pre-quarantine planted shortages on `68c830e`. An allocated-to-picked status change created zero physical movements in the isolated test. Atomic picking, cancellation compensation and held-stock rejection still need integrated verification.

### Decision B — Expiry-date eligibility

**Status (7 December):** Agreed; strict expiry merged and independently verified with an exact-expiry-date fixture.

**Evidence:** Smit, 1 December at 14:52, confirmed agreement with Anshpreet. Roberto incorporated the rule in generator v1.1.

**Agreed rule:** A batch is eligible only when `expiry_date > :as_of_date`. A batch expiring on the reference date is excluded.

**Implementation:** Generator v1.1 and [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47) use the strict boundary in the query and definitions. The seed-42 dataset contains no batch expiring exactly on 16 March 2026. A separate 7 December fixture confirmed that a batch expiring on the reference date contributes zero eligible stock (100-unit demand, 100-unit shortage). Invalid date text was accepted on main; [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57) proposes a tested correction to nine date/time constraints (100/100 focused regression checks), awaiting review.

### Decision C — Room-level quarantine

**Status:** Agreed by Erick and Chengpu on 3 December 2026. The schema v2 implementation was merged in PR #39. Physical-stock query filtering merged in PR #52; normal trigger integration delivered in PR #86 and independently verified in PR #91. T-29 subsequently merged; see the 12 December integration update and its documented limitation.

**Evidence:** Erick proposed room-level quarantine at 09:05. Chengpu explicitly accepted at 09:20.

**Agreed rule:** Quarantine only stock belonging to the affected batch and location. Units of the same batch stored in an unaffected room remain eligible, subject to all other safety rules.

**Schema v2 implementation (merged in PR #39):**

`quarantine_hold(hold_id, batch_id, location_id, from_ts, to_ts, reason, opened_by, closed_by, outcome)`

The partial unique index `ux_hold_open` prevents more than one open hold for the same batch and location.

Schema v2 also restricts `batch.status` to `released` and `destroyed`. Room-level quarantine is represented by active records in `quarantine_hold`, rather than by changing the entire batch's status.

**Acceptance evidence:** The full dataset contains three batches split between cold room 2 and another room. Tests must verify that stock in an unaffected room remains eligible when another location holding the same batch is quarantined.

**Integration dependency (6–7 December):** The room-level filter reported on 6 December was absent from `063b2dd`; [PR #52](https://github.com/shelfwise-medical/shelfwise-db/pull/52) subsequently merged it. At `68c830e`, a manual hold on 70 of 100 split-room units left 30 eligible and a shortage of 70 against demand of 100. With a 50-unit allocation the query reported eligible 30, allocated 50, safe available -20 and shortage 120. Erick, Anshpreet and Smit must agree and test how invalidated reservations and location provenance are handled. Manual holds do not prove automatic excursion detection.

**Historical implementation candidate (7 December; superseded by 9 December update below):** [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56) adapts Chengpu’s PR #16 to SQLite schema v2. Local tests demonstrate continuous product-specific excursions, duplicate prevention, held-pick rejection, quality-role closure and attributed hold auditing; seeded replay produced 11/96 holds and a 40-unit insulin shortage in both datasets. It is not merged and does not yet activate automatically in normal ingestion. Review by Chengpu and Erick, authentication, atomic picking/allocation and broader audit requirements remain open.

### Decision D — Temperature excursion and release

**Status:** Agreed by Erick Liebisch and Chengpu Li on 10 December 2026 (T-04), on the rules as implemented in [`integrity/cold-chain.sql`](../integrity/cold-chain.sql) (merged through PR #56/#16, built by `--rebuild` since T-28).

**Agreed rules:**
1. **Open:** 7 consecutive out-of-range readings (30 continuous minutes on the 5-minute grid, against the product's own limits) open one `quarantine_hold` per batch with stock in that room, with `opened_by = 0` (system) (`trg_sensor_excursion`).
2. **Close:** only staff with role `quality` can close a hold, and only with a new, non-empty assessment reason (`trg_hold_authorized_close`).
3. **Destroy:** *business rule:* destroyed stock must first be recorded as destruction movements in `stock_movement`, so no stock that no longer exists becomes available again. *What the trigger enforces:* `trg_hold_authorized_close` accepts `outcome = 'destroyed'` only when the net stock (`SUM(qty)`) of that batch in that room is 0. It checks the balance, not the movement kind, so a zero balance reached by other movements (for example a transfer out) would also pass.
4. **Audit and picking:** `audit_log` gets one row when a hold opens and one when it closes (who, when, why) (`trg_hold_open_audit`, `trg_hold_close_audit`); a pick from stock under an open hold is refused (`trg_no_held_pick`).

**Limits (not claimed):** the role check uses `staff.role`, not an authenticated login; `audit_log` is insert-only by convention, not enforced by the schema.

**Earlier status (3–9 December):** The 30-minute threshold had team support; the complete release and audit contract was pending.

**Evidence:** Erick accepted Chengpu's proposed 30-minute sustained excursion threshold on 3 December. Chengpu accepted Erick's related proposal.

**Threshold:** A confirmed excursion requires an uninterrupted 30-minute out-of-range interval, evaluated against the relevant product temperature limits.

**Still to specify and verify (historical, 3 December; specified by the agreed rules above and implemented in `integrity/cold-chain.sql`):**
- Exact trigger logic for a sequence of sensor readings.
- Opening and closing room-level quarantine holds.
- Quality-manager release conditions and authorization.
- Audit fields and tests for hold creation, release and repeated readings.

**Implementation owners:** Chengpu and Erick, with Anshpreet and Smit consulted on downstream stock eligibility.

**Historical verification update (7 December; superseded by 9 December update below):** PR #56 provides a tested candidate for the four items above within the documented fixture and seeded-replay scope. The 30-minute threshold is unchanged; explicit activation, role-field checks (not authenticated identity), chronological feed, broader audit and release policy remain subject to owner review. No collective agreement or merge is claimed.

### Calculated versus stored stock - preliminary benchmark (6 December)

[PR #49](https://github.com/shelfwise-medical/shelfwise-db/pull/49) merged Chanbopha's [preliminary benchmark report](benchmarks/Plan%26Report/benchmark_report.md). Median of execution medians: calculated/stored read 186.164/4.499 ms, bulk write 70.445/83.303 ms, allocated storage 16.1523/16.2031 MiB. Both designs reportedly returned equivalent results before room-level quarantine integration. This is measured preliminary evidence, not final design acceptance; repeat the equivalence and timing tests after the agreed hold and reservation rules are integrated.

### Sprint 2 coordination follow-up

See the [7 December Sprint 2 evidence review](meetings/2026-12-07.md) for the independently observed checks, board snapshot and outstanding acceptance requirements. Decisions A–C are agreed; D was partially agreed at that time and was agreed on 10 December (T-04). Full integration and collective acceptance are not claimed.

## Integration update — 9 December 2026

- T-27: [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57) corrected nine date/time checks; [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83) retained the canonical schema trigger, removed the duplicate and added the composite batch/location index. [Evidence](../integrity/tests-t27.out): 94/94 focused and 27/27 integration checks; full baseline generation 38.268 s, rebuild 34.478 s, repeat 3.222 s, zero rejects. Owner/PO review remains open in [#60](https://github.com/shelfwise-medical/shelfwise-db/issues/60). This is not T-31's controlled five-run proof.
- Decisions C/D: [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56) merged into [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), then main at `f609f09`. The new SQL is [integrity/cold-chain.sql](../integrity/cold-chain.sql). The [compatibility receipt](../integrity/tests-cold-chain-integrated.out) records 31/31 regression and 32/32 CSV checks, 11/96 holds, one opening audit per hold, insulin shortage 40 on both datasets, exact replay stability, held-pick refusal and quality-role closure. T-04 formal agreement by Chengpu and Erick, broader T-13 audit scope, application authentication and chronological-feed assumptions remain open. No new agreement is asserted.
- T-28: install schema then cold-chain SQL before loading; generator remains pre-quarantine. Full explicit-activation ingestion 73.132 s, repeat 7.391 s; these separate single-run observations are not controlled comparisons. Default rebuild and fresh-clone verification remain Roberto's work. The canonical T-10/T-11 triggers stay in the schema pending clarification of the final placement convention. T-29/T-30, T-33 and T-34 decisions/evidence remain pending.

See the [dated handover](meetings/2026-12-09.md) for issue links and ownership.

## Engine decision: concurrency test (T-34, 10 December 2026)

Roberto ran [concurrency/test_concurrency.py](../concurrency/test_concurrency.py): a sensor writer, a receiving writer, a picker (read stock, then pick, in one transaction) and the planner's first query, as four separate processes at the same time, for 10 s in each of five configurations, on the small and the full dataset ([receipts](../concurrency/evidence/), [explanation](../concurrency/README.md)).

| Configuration (full dataset) | `database is locked` | Committed writes per second |
|---|---|---|
| Rollback journal, no `busy_timeout` (SQLite default) | 6,503 of 6,540 (99.4 %) | 2 |
| Rollback journal, `busy_timeout` 5000 ms | 0 of 134 | 12 |
| WAL, no `busy_timeout` | 11,285 of 15,980 (70.6 %) | 467 |
| **WAL, `busy_timeout` 5000 ms, picker uses `BEGIN IMMEDIATE`** | **0 of 3,906** | **388** |
| WAL, `busy_timeout` 5000 ms, picker uses plain `BEGIN` | 1,232 of 4,963 (24.8 %), all picker | 371 |

**Decision: keep SQLite** with WAL, `busy_timeout` = 5000 ms and `BEGIN IMMEDIATE` for read-then-write transactions. All five configurations kept the data consistent (every committed row present, no negative stock, holds unchanged, `integrity_check` ok); the problem without these settings is refused writes, not corruption. The test runs one laptop and four processes with seeded data; it does not test recovery after a disk failure. T-30 (Anshpreet's atomic picking) and the loader should open their connections with the same settings.

## T-44 — Decision and evidence reconciliation (10 December 2026)

Coordinator review against `main` at `5cfe3fd`. The earlier dated records remain historical. Agreement, merged implementation, independent execution and final acceptance are separate states.

| Decision | Current position | Evidence and remaining dependency |
|---|---|---|
| A — picking and reservation | Agreed: only allocated orders reserve stock; physical pick and status transition must be atomic. | [PR #53](https://github.com/shelfwise-medical/shelfwise-db/pull/53), [PR #54](https://github.com/shelfwise-medical/shelfwise-db/pull/54), [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83) establish trigger foundations. [#62](https://github.com/shelfwise-medical/shelfwise-db/issues/62) T-29 must cap reservations against eligible stock and expose the remainder as unmet demand; [#63](https://github.com/shelfwise-medical/shelfwise-db/issues/63) T-30 and [#69](https://github.com/shelfwise-medical/shelfwise-db/issues/69) T-36 must prove atomic picking and cancellation. |
| B — expiry | Agreed: eligible only when `expiry_date > :as_of_date`. | [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47) and [query definitions](../queries/definitions.md); exact-boundary fixture previously verified. Final FEFO query remains [#70](https://github.com/shelfwise-medical/shelfwise-db/issues/70). |
| C — quarantine granularity | Agreed: hold affected batch/location, not all stock of that batch. | [PR #39](https://github.com/shelfwise-medical/shelfwise-db/pull/39), [PR #52](https://github.com/shelfwise-medical/shelfwise-db/pull/52), [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16); [integrated receipt](../integrity/tests-cold-chain-integrated.out) and [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91). Batch-level reservations still require T-29 reconciliation. |
| D — excursion and disposition | Agreed 10 Dec by Erick and Chengpu; 30-minute sustained product-specific excursion, quality-role closure with reason, hold open/close audit. | [PR #93](https://github.com/shelfwise-medical/shelfwise-db/pull/93), [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86), [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91). Destruction closure checks zero room/batch balance, not the movement kind; role checks are not authenticated identity; audit is insert-only by convention. Final incident/recall evidence [#71](https://github.com/shelfwise-medical/shelfwise-db/issues/71). |
| Engine and concurrency (T-34) | Retain local SQLite; WAL, per-connection 5 s busy timeout and BEGIN IMMEDIATE for read-then-write. | [PR #95](https://github.com/shelfwise-medical/shelfwise-db/pull/95), [concurrency evidence](../concurrency/README.md): full configuration D 0 lock failures/3,906 attempts, 388 committed writes/s; plain BEGIN 1,232/4,963 (24.8% overall). Contributor measurements, not independently rerun. Application connection/transaction compliance still needs verification, particularly T-30. Not a recovery or multi-host test. |
| Stock architecture (T-33) | **Final decision pending.** Current schema calculates stock from the ledger. | [PR #49](https://github.com/shelfwise-medical/shelfwise-db/pull/49) preliminary calculated/stored read medians 186.164/4.499 ms; bulk-write medians 70.445/83.303 ms; storage 16.1523/16.2031 MiB. These predate final reservation/room eligibility. [#66](https://github.com/shelfwise-medical/shelfwise-db/issues/66) requires equivalent outputs under final T-29 rules and measured recommendation before adoption. |
| Allocation integrity (T-39) | Proposed composite batch/product FK; not on reviewed main. | Open [PR #96](https://github.com/shelfwise-medical/shelfwise-db/pull/96) at `5a35a30`; Leviscus independently ran 67/67 constraint checks, exit 0, clean worktree. Normalization wording must distinguish minimal candidate key from superkey and deliberate redundancy; Anshpreet compatibility and final review pending. |
| Presentation architecture | Datasette with parameterized canned queries and demo write forms; screenshots rather than video. | [PR #97](https://github.com/shelfwise-medical/shelfwise-db/pull/97), [playbook](playbook.md). Full story regression, final query integration and two timed rehearsals remain pending. The current pick form inserts a movement, not an atomic order transition; no authenticated identity. |

**Integrated evidence:** [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91) independently reproduced small/full T-28 checks (7/7 each, 11/96 holds, 40-unit insulin shortage, zero valid-load rejects, replay stability) and verified the small Datasette shortage view. T-35 reliability suite independently returned 53/53, exit 0, clean worktree on `b4aeb2d` ([PR #94](https://github.com/shelfwise-medical/shelfwise-db/pull/94)); post-change small/full regression and frozen-main acceptance remain pending. T-35 preflights files before writes; per-file transactions are not a guarantee of whole-load atomic recovery from every runtime failure.

**T-44 completion gate:** link all final owner receipts and record the T-33 decision after T-29 equivalence is established. Do not equate historical issue closure with full Sprint 3 or fresh-clone acceptance. See [evidence register](backlog.md#t-44-issue-to-evidence-register--10-december-2026) and [contributions](team.md#sprint-3-contribution-reconciliation--10-december-2026).

## Integration update — 12 December 2026 (T-30, T-36, T-37, T-29)

**Proposed by:** Anshpreet. **Agreed by:** Smit, Anshpreet (12 Dec 2026). **Status:** Agreed and merged.

- **Decision A, implemented (T-30):** `allocated → picked` writes the pick movements in the same statement as the status change and refuses expired, destroyed or held stock; one failing line leaves the order `allocated` with no movement ([PR #99](https://github.com/shelfwise-medical/shelfwise-db/pull/99), [receipt 23/23](../integrity/tests-t30.out)). This closes the "atomic picking still pending" note of 7 December.
- **Cancellation (T-36):** cancelling a picked or packed order writes one compensating `adjustment` per pick row; the ledger is never edited ([PR #100](https://github.com/shelfwise-medical/shelfwise-db/pull/100), [receipt 26/26](../integrity/tests-t36.out)).
- **FEFO pick list (T-37):** named query `fefo_pick_list` with bound parameters ([PR #101](https://github.com/shelfwise-medical/shelfwise-db/pull/101), [receipt 15/15](../queries/tests-fefo-pick-list.out)).
- **T-29, one reservation rule (agreed):** alternatives were (a) count every reservation in full, which gave safe available −20 in the 50 / 30 case of 7 December; (b) count a reservation only up to the eligible stock of its batch and report the rest as shortage. Proposed: (b), applied the same way in the first query, `fefo_pick_list` and the picking trigger.
  - First query: per batch, `allocated_qty` counts at most the batch's eligible stock; the rest is the new column `unsafe_reserved_qty` and is added to `shortage_qty`. The 50 / 30 case now reads eligible 30, counted 30, safe available 0, unsafe 20, shortage 120. The shortage number itself is unchanged by construction (demand + reserved − eligible), so the small and full answer keys are unchanged.
  - Fulfilment: the part of an order line without an allocation is outstanding demand, a `SHORT` row, and a reason to refuse `allocated → picked` ([PR #102](https://github.com/shelfwise-medical/shelfwise-db/pull/102), integration cases reported on 11 December).
  - Evidence: [integrity/test_t29.py](../integrity/test_t29.py) with the 50 / 30 fixture; the trigger and `fefo_pick_list` agree on every allocated order of the small and full datasets; the Datasette `shortage_list` returns the same rows as the first query.
  - **Accepted cost:** a reservation on a batch whose rooms are **all** held still drops out of the first query, as before (1 batch in the small dataset, 17 in the full one). Counting it as shortage would change both answer keys (small: product 4 short by 8). This stays **open** for Smit and the team.
- **T-35 test note:** the generator is pre-quarantine, so the full dataset contains picks from rooms that a hold covers from 14 March. Case F of `ingest/test_reliability.py` now cuts a row recovery can reload; small and full pass 53/53 (PR #102).

## Stock design decision: calculated versus stored (T-33, 14 December 2026)

Chanbopha's [final benchmark](benchmarks/Plan%26Report/benchmark_t33_report.md) compared calculated stock (Design A, `SUM(stock_movement.qty)` at query time) with stored stock (Design B, a trigger-maintained `stock_summary`) on the full dataset with room-level holds, T-29 and the T-31 index: 3 executions x 5 runs, identical answers in both designs (17 shortage rows, insulin short by 40). Pooled medians: shortage query 30.5 ms (A) versus 6.4 ms (B), 4.79x; bulk write of 10,000 receipts 6 to 14% slower in B; storage +0.26% in B.

**Decision: keep calculated stock (Design A).** Proposed by Roberto and adopted as the team's implementation decision on 14 December 2026. **Attribution clarification (31 December):** Chanbopha's individual recommendation favored stored stock (Design B); this is distinct from the collective choice to implement A. Neither the benchmark results nor the team decision has changed.

- **Why:** stock stays a single source of truth that cannot drift from the ledger; with the covering index the query already takes about 30 ms for a list the planner opens a few times a day; the speed-up came from an index, not from a second copy of the data; B stays reversible because it can be rebuilt from the ledger at any time.
- **Accepted cost:** reads about 5 times slower than B.
- **Revisit if:** the data volume or the query rate grows until the shortage query is noticeably slow; then add B from [benchmark_design_b.sql](benchmarks/Implementation/benchmark_design_b.sql) with a periodic ledger check.

## T-44 final reconciliation - 14 December 2026

The 10 December reconciliation above is a historical
snapshot. The following evidence supersedes its pending
implementation statements.

- Decision A: T-30 atomic picking, T-36 cancellation and
  T-37 FEFO merged in PRs #99, #100 and #101.
- Decisions A-C: T-29 merged in PRs #102 and #103.
  The reservation cap was verified by 29/29 checks on
  both dataset sizes. The all-held reservation case, documented as a
  limitation on 12 December, was fixed on 14 December (see the
  T-29 section below).
- Decision D: the integrated cold-chain implementation,
  quality-role restrictions and hold audit rules remain
  unchanged. Authentication is outside the current scope.
- T-34: retain SQLite, WAL, 5000 ms busy timeout and
  BEGIN IMMEDIATE for read-then-write transactions.
- T-33: PR #106 merged. Retain calculated stock (Design A).
  Both designs returned identical 17-row shortage results.
  Read medians: 30.5 ms calculated and 6.4 ms stored.
  Stored stock costs 6-14% more per bulk write and
  0.26% more storage.
  See [final benchmark](benchmarks/Plan%26Report/benchmark_t33_report.md).
- T-39: PR #96 merged with the composite allocation
  product/batch foreign key and documented normalization
  exception. Independent verification returned 67/67.
- T-27: PR #112 merged with integrated regression
  evidence of 94/94 focused and 27/27 overall checks.

T-44 documentation reconciliation does not constitute
final product acceptance. Frozen-main verification,
rehearsal acceptance and outstanding owner reviews
remain separate work packages.

## T-29: reservations on batches whose rooms are all held (14 December 2026)

Supersedes the accepted cost in the 12 December update. A reservation on a batch whose rooms are **all** under an open hold dropped out of the first query, so the shortage list reported less than the real shortage: the customer cannot receive that stock.

**Decision: count it as shortage.** Proposed by Roberto, approved by the team on 14 December 2026, before the freeze. The alternative was to keep it as a documented limit, because the fix changes the answer keys.

- **Change:** `reserved_by_batch` no longer requires an eligible room on the batch. Such a batch has 0 eligible stock, so its whole reservation becomes `unsafe_reserved_qty` and is added to `shortage_qty`. Same change in `queries/first-query.sql`, `queries/queries.sql` (UC1), the Datasette `shortage_list` and the T-33 Design B query.
- **New answer keys:** small adds product 4 short by 8 (8 rows, 378 units). Full keeps 17 rows, 9 cold-chain products and insulin short by 40; products 12, 15, 45 and 49 rise (9 to 34, 8 to 41, 3 to 22, 19 to 31), so the total deficit goes from 738 to 827 units. The demo story does not change: after the delivery the list has 16 rows without insulin.
- **Evidence:** [integrity/test_t29.py](../integrity/test_t29.py) adds the all-held fixture case and the new keys: 30/30 on small and on full ([receipt](../integrity/tests-t29.out)). T-30, T-36, T-27, cold-chain, FEFO, T-40 queries and the 67 constraint tests still pass. The T-33 correctness fixture now expects the shortage and A/B equivalence still holds (17 rows, 827 units); the timings were not re-measured.
- **Accepted cost:** the published answer keys of 10 December change; the dated receipts of that day keep the earlier key.
