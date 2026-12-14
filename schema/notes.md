# Schema v2: design notes

Back to the [README](../README.md) · [`schema.sql`](schema.sql) · [ER diagram](er-diagram.md) (final, 14 tables, T-39)

Owner: Erick Liebisch (data model) · Backlog: T-03, T-05

## Changes from v1 to v2

| # | Table | Change | Why / source |
|---|---|---|---|
| 1 | `staff` | **New.** `staff_id`, `name` (UNIQUE), `role` (`planner`, `quality`, `receiving`, `picker`, `system`). Row `0 = 'Sensor system'` is created by the schema. | Every "who" column points here, so a name is written once (3NF). Roles = actors in [`docs/charter.md`](../docs/charter.md). Automatic actions (excursion trigger, imports) are authored by `0`. Closes v1 open point 3. |
| 2 | `batch` | `status` allows only `released`, `destroyed` (**`quarantined` removed**). | Decision C (T-03): a lot can be split between rooms, so quarantine is not a property of the whole lot. See change 3. |
| 3 | `quarantine_hold` | **New.** `batch_id`, `location_id`, `from_ts`, `to_ts` (NULL = still open), `reason`, `opened_by` (default `0`), `closed_by`, `outcome` (`released` / `destroyed`). Partial unique index: at most one **open** hold per batch and location. | Decision C (T-03). Blocks only the stock of one batch in one room. Full dataset: batches 511, 216 and 1470 moved part of their stock to cold room 1 on 4-8 March, before the cold room 2 excursion (14 March 03:05-06:55); that stock stays available. `closed_by` + `outcome` instead of `released_by`, because the quality manager (Roberto) can also decide to destroy. |
| 4 | `audit_log` | **New.** `table_name` (`batch`, `quarantine_hold`, `customer_order`), `record_id`, `old_value`, `new_value`, `actor_id` → `staff`, `change_ts`, `reason`. Meant to be insert-only and written by triggers; this is **not enforced** by the schema (a manual `UPDATE` or `DELETE` would be accepted). | Columns from Chengpu's PR #16, section 9.2 (T-13). `excursion_id` is not a column: the excursion is the `quarantine_hold` row it opened. Closes v1 open point 1. |
| 5 | `order_status_transition` | **New.** `(from_status, to_status)` with the 8 allowed steps (4 forward, 4 to `cancelled`). | [`integrity/order-rules.md`](../integrity/order-rules.md) sections 1 and 5. Anshpreet's trigger (T-11) checks a status change against this table. Closes v1 open point 2. |
| 6 | `customer_order` | New columns `status_changed_at`, `cancelled_at`, `cancelled_by` → `staff`, `cancel_reason`. CHECKs: only a `cancelled` order can have `cancelled_at`; who/why only together with `cancelled_at`. | order-rules.md section 5. |
| 7 | `stock_movement` | New column `created_by` → `staff`, default `0`. | order-rules.md section 5 ("who did it"). Default `0` keeps the generator and `ingest.py` loading unchanged. |
| 8 | `product` | CHECK: a cold-chain product has both limits; `min_temp_c < max_temp_c`. | Backlog T-05. |
| 9 | all date/time columns | Format CHECKs: dates `YYYY-MM-DD` (`date(x) IS x`), times `YYYY-MM-DDTHH:MM:SS` (`strftime(...) IS x`). | Backlog T-05. Uses `IS`, not `=`: for text that is not a date, `date()` returns NULL, and a CHECK that evaluates to NULL lets the row through. **Correction:** PR #39 was merged with `=` by mistake, so `'hola'` and `'05/03/2026'` were accepted. Leviscus spotted it and fixed it on 7 Dec (`2358cf8`, with a `'+0 days'` / `'+0 seconds'` modifier and `IS NULL OR` on optional columns); T-06 below tests it. |
| 10 | indexes | `ix_hold_location`, `ix_audit_record`, `ux_hold_open`. | Foreign key / lookup indexes for the new tables. |

## Tested (3 December 2026)

- `schema.sql` builds on a fresh database without errors.
- Generator v1.1, small and full: internal checks pass and the planted shortages match (`(2, 32), (7, 50), (8, 20)` small). Only change needed in the generator: `INSERT INTO customer_order` must name its 4 columns (T-09, Roberto).
- `ingest/ingest.py --rebuild` + second run + `check.py`: same row counts and the same 2 planted rejections as `ingest/evidence/seed42-small-2026-12-03.txt`.
- The constraint tests with exact errors follow in `schema/tests.sql` (T-06).

## T-06: constraint tests (10 December 2026, Issue #28)

**Schema change:** `customer_order` gets `CHECK (status <> 'cancelled' OR cancelled_at IS NOT NULL)`. Together with the existing check, a cancellation date exists **exactly** when the order is cancelled. Possible since T-09: the generator writes the cancellation fields.

**Tests:** [`tests.sql`](tests.sql) has **67 tests** on the table constraints, each against a valid fixture so that only one constraint can fail: **61 rejections** with the exact SQLite error and **6 valid rows** that must be accepted (a valid person, a valid ISO date, a fully closed hold, a properly cancelled order, NULL in optional dates, a system audit row). Every `UNIQUE`, `CHECK` and `FOREIGN KEY` in `schema.sql` has at least one test (all 18 foreign keys, plus the composite primary key of `allocation`; every test isolates one foreign key except `allocation.batch_id must exist`: a batch that does not exist also breaks the `(batch_id, product_id)` key to `batch`, which has its own isolated test); `NOT NULL` and `STRICT` are shown once each. Run `uv run python schema/run_tests.py`; the result is in [`tests-output.txt`](tests-output.txt): **67 of 67 as expected**. Triggers (T-10 to T-13, T-27) are tested in `integrity/`.

*Correction (10 Dec, follow-up to PR #87, spotted by Leviscus):* the first version had 49 tests, of which 43 rejections and 6 acceptances (it said 42/7 by mistake), and it missed 16 constraints: `location.name` and `customer.name` UNIQUE, the `status_changed_at` format, and 13 foreign keys, plus a test for the composite primary key of `allocation`. They were added in the follow-up PR #92 (in two rounds of Leviscus's review: 13 tests, then 4 more; this notes update was left out of #92 by mistake and is added with the T-39 review). The T-39 review added one more test: the allocated batch must be of the ordered product.

**Evidence that the tests catch real defects:**
- Against the schema merged in PR #39 (with `=`), with the first 49 tests: 38 of 49. Accepted by mistake: `'hola'` in 6 date/time columns, `'30.09.2026'` in `batch.expiry_date`, `'zzz'` in `quarantine_hold.to_ts` (it also passes `to_ts > from_ts`, because `'z'` sorts after digits) and a cancelled order without a date.
- Against `main` before PR #87 (Leviscus's fix), with the first 49 tests: 48 of 49. Only the cancelled order without a date is still accepted.

**Regression (seed 42, 10 Dec):** generator small and full, `ingest.py --rebuild` and `check.py` small and full: every check PASS, identical to Roberto's `ingest/evidence/seed42-*-2026-12-10-t28.txt` (11 / 96 holds, insulin short by 40). `integrity/test_integrity_corrections.py`: 94/94 after one change: its "cancelled_at NULL" case now uses a `created` order, because a cancelled order without a date is rejected on purpose.

## Effect on teammates

| Who | What changes |
|---|---|
| Roberto (T-09) | Generator: name the columns in `INSERT INTO customer_order`. |
| Chengpu (T-12, T-13) | The excursion trigger inserts into `quarantine_hold` (one row per batch with stock in the room at the reading time) instead of updating `batch.status`; the audit trigger writes `audit_log`. Acceptance unchanged: 11 holds small, 96 full, insulin order short by 40 (its only batch is in cold room 2). |
| Smit (T-14), Chanbopha | Available stock must also exclude stock with an open hold in that location (`quarantine_hold.to_ts IS NULL`). `b.status = 'released'` still works for destroyed lots. |
| Ian | `interface/views.md`: the quarantine view filters `quarantine_hold WHERE to_ts IS NULL`, not `batch.status = 'quarantined'`. |
| Roberto (charter) | `docs/charter.md` W2 state diagram: quarantine is a hold, not a batch status. |

## Decisions from v1 (still valid)

1. Expiry date and supplier live on `batch`; the location lives on `stock_movement` (a lot can be split between rooms).
2. Stock is calculated from `stock_movement` (`SUM(qty)`), never edited.
3. Natural keys against duplicates: `stock_movement.source_ref`, `sensor_reading (location_id, ts)`.
4. `order_line` and `allocation` are the bridge tables for the two m:n relationships.
5. Temperature limits live on `product`; readings live on `sensor_reading` per room.

## Why this is in 3NF, with one documented exception (final, T-39)

The rule behind all three forms: **every fact is written in one place**, and every other column of a row depends on **the key, the whole key, and nothing but the key**. Diagram: [`er-diagram.md`](er-diagram.md).

- **1NF:** every column holds one value (no lists such as "box 1, box 2", no repeated column groups).
- **2NF:** in the tables with a composite key every non-key column needs the **whole** key: `sensor_reading.temp_c` needs the room **and** the time; `order_line.qty` needs the order **and** the product; `allocation.qty` needs the order **and** the batch (`allocation` is the documented exception, see below). `order_status_transition` has no non-key column.
- **3NF:** no non-key column depends on another non-key column. Checked table by table:

| Table | Key | Depends only on the key | What is deliberately **not** stored here, and where it lives |
|---|---|---|---|
| `staff` | `staff_id` | name, role | – |
| `product` | `product_id` | name, cold chain, temperature limits | expiry date (→ `batch`, every lot expires on its own day) |
| `supplier`, `customer`, `location` | their `_id` | name (and `is_cold_room`) | – |
| `batch` | `batch_id` | product, supplier, lot number, expiry date, whole-lot status | location (→ `stock_movement`, a lot can be split between rooms); quarantine (→ `quarantine_hold`, decision C) |
| `stock_movement` | `movement_id` | batch, location, signed qty, kind, time, who | stock on hand (calculated as `SUM(qty)`, never stored, so it cannot disagree with the movements) |
| `sensor_reading` | `(location_id, ts)` | temperature | the limits (→ `product`, the rule belongs to the product, the measurement to the room) |
| `quarantine_hold` | `hold_id` | batch, room, from/to, reason, who opened/closed, outcome | product (→ via `batch_id`); person's name (→ `staff`) |
| `customer_order` | `order_id` | customer, status, dates, who cancelled, why | customer name (→ `customer`); person's name (→ `staff`) |
| `order_line` | `(order_id, product_id)` | qty | product name (→ `product`) |
| `allocation` | PK `(order_id, product_id, batch_id)`; candidate key `(order_id, batch_id)` | qty | expiry date (→ via `batch_id`). **Exception:** `product_id` is a deliberate copy of `batch.product_id`, enforced by a foreign key (see below) |
| `order_status_transition` | `(from_status, to_status)` | – (all-key rule table) | – |
| `audit_log` | `audit_id` | table, record, old/new value, actor, time, reason | actor name and role (→ `staff`) |

**Example of the anomaly 3NF prevents:** if `quarantine_hold` also stored `product_id`, the hold of batch 511 could say product 2 while `batch` 511 says product 1. Nobody could tell which is true. Without the copy, the product is reached with one JOIN and cannot disagree.

**One deliberate exception: `allocation` (denormalized on purpose, enforced by a constraint; T-39 review with Leviscus):** in `allocation`, `batch_id` already determines `product_id` (through `batch.product_id`). So `(order_id, batch_id)` is already enough to identify a row: it is the **candidate key**. The primary key `(order_id, product_id, batch_id)` is a **superkey** (it identifies the row, but it is not minimal). That makes `product_id` a **non-prime** column, and `batch_id → product_id` is a **partial dependency** on part of the candidate key. So `allocation` is **not** in 2NF/3NF, and we do not claim it is. We keep `product_id` on purpose: it is needed for the composite foreign key to `order_line(order_id, product_id)` (an allocation must belong to an existing order line). The risk of the copy is the usual one: a row whose `product_id` differs from its batch's product (the picker would take paracetamol for an insulin line). The database prevents it: `allocation (batch_id, product_id)` references `batch (batch_id, product_id)` (with `UNIQUE (batch_id, product_id)` on `batch` as the target), tested in `tests.sql`. Checked on 13 Dec, merged with main (T-29, T-30, T-36): small and full datasets load with 0 rejected rows (11 and 96 holds); the T-29, T-30, T-36, FEFO, cold-chain, reliability and correction tests give the same results as on main. *Correction:* the first version of this paragraph (PR #96, first commit) called `(order_id, product_id, batch_id)` a candidate key and said 3NF holds; Leviscus pointed out that it is only a superkey.

**Stored vs. calculated stock:** the schema stores no stock total. Whether a trigger-maintained stock table is worth its extra writes is measured in Chanbopha's benchmark (T-33); if it is adopted, it is a deliberate, documented copy of `SUM(stock_movement.qty)`, kept in step by a trigger. **Decided (14 December 2026): calculated.** The stored design reads 4.8x faster (30 ms to 6 ms) but adds a second copy that can drift from the ledger; with the covering index the calculated query is fast enough ([T-33 report](../docs/benchmarks/Plan%26Report/benchmark_t33_report.md), [decision record](../docs/decision-record.md#stock-design-decision-calculated-versus-stored-t-33-14-december-2026)).

## Still open

1. ~~Cancelled order without `cancelled_at`~~: closed in T-06 (the generator writes the date since T-09).
2. **Requested delivery date** for outstanding orders (v1 open point 4): not needed by any Sprint 2 query.
3. **Role checks** (only `quality` closes a hold, only the transition table's steps) are enforced by triggers (T-11, T-12, T-13), not by this schema.
4. ~~ER diagram with the new tables~~: done in T-39.
