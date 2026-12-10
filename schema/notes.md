# Schema v2: design notes

Back to the [README](../README.md) · [`schema.sql`](schema.sql) · [ER diagram](er-diagram.md) (still v1; the new tables are added in Sprint 3)

Owner: Erick Liebisch (data model) · Backlog: T-03, T-05

## Changes from v1 to v2

| # | Table | Change | Why / source |
|---|---|---|---|
| 1 | `staff` | **New.** `staff_id`, `name` (UNIQUE), `role` (`planner`, `quality`, `receiving`, `picker`, `system`). Row `0 = 'Sensor system'` is created by the schema. | Every "who" column points here, so a name is written once (3NF). Roles = actors in [`docs/charter.md`](../docs/charter.md). Automatic actions (excursion trigger, imports) are authored by `0`. Closes v1 open point 3. |
| 2 | `batch` | `status` allows only `released`, `destroyed` (**`quarantined` removed**). | Decision C (T-03): a lot can be split between rooms, so quarantine is not a property of the whole lot. See change 3. |
| 3 | `quarantine_hold` | **New.** `batch_id`, `location_id`, `from_ts`, `to_ts` (NULL = still open), `reason`, `opened_by` (default `0`), `closed_by`, `outcome` (`released` / `destroyed`). Partial unique index: at most one **open** hold per batch and location. | Decision C (T-03). Blocks only the stock of one batch in one room. Full dataset: batches 511, 216 and 1470 moved part of their stock to cold room 1 on 4-8 March, before the cold room 2 excursion (14 March 03:05-06:55); that stock stays available. `closed_by` + `outcome` instead of `released_by`, because the quality manager (Roberto) can also decide to destroy. |
| 4 | `audit_log` | **New.** `table_name` (`batch`, `quarantine_hold`, `customer_order`), `record_id`, `old_value`, `new_value`, `actor_id` → `staff`, `change_ts`, `reason`. Insert-only. | Columns from Chengpu's PR #16, section 9.2 (T-13). `excursion_id` is not a column: the excursion is the `quarantine_hold` row it opened. Closes v1 open point 1. |
| 5 | `order_status_transition` | **New.** `(from_status, to_status)` with the 8 allowed steps (4 forward, 4 to `cancelled`). | [`integrity/order-rules.md`](../integrity/order-rules.md) sections 1 and 5. Anshpreet's trigger (T-11) checks a status change against this table. Closes v1 open point 2. |
| 6 | `customer_order` | New columns `status_changed_at`, `cancelled_at`, `cancelled_by` → `staff`, `cancel_reason`. CHECKs: only a `cancelled` order can have `cancelled_at`; who/why only together with `cancelled_at`. | order-rules.md section 5. |
| 7 | `stock_movement` | New column `created_by` → `staff`, default `0`. | order-rules.md section 5 ("who did it"). Default `0` keeps the generator and `ingest.py` loading unchanged. |
| 8 | `product` | CHECK: a cold-chain product has both limits; `min_temp_c < max_temp_c`. | Backlog T-05. |
| 9 | all date/time columns | Format CHECKs: dates `YYYY-MM-DD` (`date(x) IS x`), times `YYYY-MM-DDTHH:MM:SS` (`strftime(...) IS x`). | Backlog T-05. Uses `IS`, not `=`: for text that is not a date, `date()` returns NULL, and a CHECK that evaluates to NULL lets the row through. With `=`, `'hola'` and `'05/03/2026'` were accepted (found while testing; see `docs/ai-log.md`). |
| 10 | indexes | `ix_hold_location`, `ix_audit_record`, `ux_hold_open`. | Foreign key / lookup indexes for the new tables. |

## Tested (3 December 2026)

- `schema.sql` builds on a fresh database without errors.
- Generator v1.1, small and full: internal checks pass and the planted shortages match (`(2, 32), (7, 50), (8, 20)` small). Only change needed in the generator: `INSERT INTO customer_order` must name its 4 columns (T-09, Roberto).
- `ingest/ingest.py --rebuild` + second run + `check.py`: same row counts and the same 2 planted rejections as `ingest/evidence/seed42-small-2026-12-03.txt`.
- The constraint tests with exact errors follow in `schema/tests.sql` (T-06).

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

## Why this is in 3NF

- **1NF:** every column holds one value.
- **2NF:** in tables with a composite key (`order_line`, `allocation`, `sensor_reading`, `order_status_transition`) every non-key column depends on the whole key.
- **3NF:** no non-key column depends on another non-key column. New in v2: a person's name and role are stored only in `staff`; the quarantine fact is stored only in `quarantine_hold` (not also in `batch.status`).

## Still open

1. **Cancelled order without `cancelled_at`** is still accepted, because the generator creates one. Tighten to "cancelled ⇔ `cancelled_at` set" once the generator writes the date (after T-09).
2. **Requested delivery date** for outstanding orders (v1 open point 4): not needed by any Sprint 2 query.
3. **Role checks** (only `quality` closes a hold, only the transition table's steps) are enforced by triggers (T-11, T-12, T-13), not by this schema.
4. **ER diagram** with the new tables: Sprint 3.
