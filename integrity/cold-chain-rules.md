# Cold-chain integrity rules (Sprint 1)

Owner: Chengpu Li
Status: **Room-level quarantine adopted** (agreed with Erick Liebisch, 2026-12-07). It supersedes the batch-level approach recorded in earlier revisions of this document.
Scope: cold-chain rules and a proposed SQLite integration increment; see [integration candidate and test instructions](cold-chain-integration.md).
Baseline: current SQLite schema v2, including Erick's `quarantine_hold`, `staff` and `audit_log` tables.

## 1. Objects this document uses

| Concept | Object | Note |
|---|---|---|
| Cold room | `location.location_id`, `location.is_cold_room` | Only `is_cold_room = 1` is temperature controlled |
| Temperature band | `product.min_temp_c`, `product.max_temp_c`, `product.cold_chain` | Band is per product |
| Batch state | `batch.status` | v1 domain is `released`, `quarantined`, `destroyed`; under the adopted design quarantine is **not** written to `batch.status`, and v2 reduces the domain to `released`, `destroyed` |
| Stock position | `stock_movement(batch_id, location_id, qty, kind, ts)` | Signed `qty`; position is derived, never stored on `batch` |
| Temperature log | `sensor_reading(location_id, ts, temp_c)` | Primary key `(location_id, ts)` |
| Quarantine record | `quarantine_hold(hold_id, batch_id, location_id, from_ts, to_ts, reason, opened_by, closed_by, outcome)` | New v2 table; granularity is (batch, location) |
| Reservation | `allocation(order_id, product_id, batch_id, qty)` | What a pick consumes |

No location column is proposed on `batch`. Where stock sits is read from `stock_movement`, consistent with the existing design.

## 2. Sensor readings

2.1 One reading = one location at one instant: `location_id`, `ts` (UTC), `temp_c`.
2.2 Natural key `(location_id, ts)` as in v1. Retransmitted or replayed samples for the same location and timestamp are absorbed by this key rather than creating duplicate rows.
2.3 Sampling interval: 5 minutes per cold room.
2.4 A gap longer than 30 minutes is reported as a monitoring gap, not treated as a pass.

## 3. Excursion definition

3.1 A reading is out of band when `temp_c < product.min_temp_c` or `temp_c > product.max_temp_c` for the product in that room's stock. Typical chilled band is 2–8 °C; frozen products are judged against their own limits.
3.2 A single out-of-band reading is logged only.
3.3 An **excursion event** is confirmed when readings stay out of band for **30 continuous minutes** — an unbroken run whose first and last timestamps are ≥ 30 minutes apart (≥ 7 consecutive 5-minute samples). One in-band reading ends the run.
3.4 Justification: door openings, defrost cycles and sensor spikes produce isolated outliers. A duration threshold keeps those out of the quarantine workflow, keeps quarantine events few enough for a human to review, and still catches real failures.
3.5 The threshold was reviewed by Erick and accepted.

## 4. Decision record: quarantine granularity

### 4.1 Superseded decision (do not implement)

Recorded for traceability only. Earlier revisions of this document proposed **batch-level** quarantine: set `batch.status = 'quarantined'` for the whole batch whenever any quantity of it sat in an affected cold room. **This is superseded as of 2026-12-07 and must not be implemented.** Section 4.2 replaces it.

Reason for superseding: batch-level blocking is too coarse for the actual data. In the seeded history, cold room 2 is out of band on 14 March 03:05–06:55, but batches 511, 216 and 1470 had already moved part of their stock into cold room 1 during 4–8 March. That stock never experienced the excursion, yet batch-level blocking would have frozen it as well.

### 4.2 Adopted decision: room-level quarantine

Quarantine is applied per **(batch, location)** pair, not per batch.

4.2.1 On a confirmed excursion, one `quarantine_hold` row is inserted for each batch that has positive on-hand quantity in the affected cold room at the end of the excursion window. `from_ts` is the start of the confirmed excursion; `to_ts` is null while the hold is active.

4.2.2 Only the stock in the affected room is blocked. The same batch's stock in other, unaffected rooms stays usable and allocatable.

4.2.3 `quarantine_hold` fields: `hold_id`, `batch_id`, `location_id`, `from_ts`, `to_ts`, `reason`, `opened_by`, `closed_by`, `outcome`.

4.2.4 `batch.status` is not used to express quarantine. Under v2 its domain is only `released`, `destroyed`.

4.2.5 Accepted consequence: the same batch can be simultaneously blocked in one room and sellable from another. Any query or report that summarises stock per batch must therefore resolve holds per location, not per batch. This is the cost of the finer granularity and is accepted.

## 5. Identify batches present in the affected cold room

To find which batches were inside the cold room at the end of the excursion (time `T`):

For every combination of `batch_id` and `location_id`, sum all signed quantity values from `stock_movement` with timestamp less than or equal to `T` for that location.
If the resulting total quantity is greater than zero, that batch was physically present in the affected location at time `T`, and gets one `quarantine_hold` row.

> Note: `stock_movement.qty` is signed: positive for stock entering the location, negative for stock leaving.

Expected scale of the result, per Erick: 11 holds on the small fixture, 96 holds on the full dataset, and the insulin order remains short by 40.

## 6. Keeping quarantined stock out of orders

6.1 Allocation must exclude any `(batch_id, location_id)` pair with an active hold (`to_ts IS NULL`).
6.2 The guard is re-checked at pick time: a batch-location can be held after allocation, so a new pick against a held pair is refused. Releasing or reallocating its reservation is a separate T-29/T-30 decision and implementation; a rejected INSERT does not itself release the allocation.
6.3 Available stock = on-hand from `stock_movement`, excluding quantities under an active hold and quantities already held in `allocation`.
6.4 Expiry is separate: it is judged on `batch.expiry_date` and belongs to the order rules. This document only requires that a hold never re-enables an expired batch.

## 7. Release from quarantine

7.1 Only a quality manager may close a hold, by setting `to_ts` and recording the assessment outcome, reason and `closed_by`. Warehouse and sales roles must not have that path.
7.2 Closing a hold requires the assessment outcome to be linked to the excursion that opened it.
7.3 Schema v2 has a `staff` table; the proposed trigger checks the quality role. Application-level authentication and the release contract still need review.

## 8. Audit trail

8.1 Audited events: a hold being opened, and a hold being closed. Both are written by the audit trigger, not by application code.
8.2 Audit row fields: `table_name`, `record_id`, `old_value`, `new_value`, `actor_id`, `change_ts`, `reason`, with `record_id` referencing the hold (the excursion record).
8.3 Schema v2 already has `audit_log`; the proposed hold-open/close triggers write to it. Broader batch-status and cancellation auditing is not implemented by these triggers; confirm the final audit contract under T-04/T-13.

## 9. Next increments, in priority order

9.1 **First: excursion trigger (T-12).** Detects a confirmed excursion from `sensor_reading` and inserts the corresponding `quarantine_hold` rows per section 5. Verification: 11 holds on the small fixture, 96 on the full dataset.
9.2 **Second: audit trigger (T-13).** Captures hold open and hold close events per section 8, with tests.
9.3 After that: allocation and pick guards from section 6, then release path from section 7.
9.4 Rationale for this order: the excursion trigger produces the holds that everything else consumes, so it unblocks Smit's available-stock query and Anshpreet's allocation guard. The audit trigger follows immediately because hold lifecycle changes are safety-critical and must not exist unlogged.

## 10. What this asks of Erick

10.1 Confirm `quarantine_hold` as specified in 4.2.3, including `to_ts` nullable while active.
10.2 Confirm `batch.status` is reduced to `released`, `destroyed`, and that no constraint expects `quarantined`.
10.3 Confirm `sensor_reading` primary key is exactly `(location_id, ts)` and `stock_movement.qty` is signed.
10.4 Review integration with current schema v2, without introducing a second audit table.

## 11. Basis

1. Sprint 1 issue requirements: sensor key and sampling, excursion threshold with justification, quarantine scope, allocation guard, audit fields.
2. Schema v1 / ER diagram: object and column names, `sensor_reading` key, signed `stock_movement.qty`.
3. Erick's design note on the seeded data (cold room 2, 14 March 03:05–06:55; batches 511, 216, 1470 moved stock to cold room 1 on 4–8 March) and the resulting `quarantine_hold` table.
4. Pharmaceutical cold-chain practice: per-product bands, sustained-excursion assessment, traceability for safety-critical status changes.

## AI Assistance Log
AI assistance was used to draft the cold-chain rule documentation, write the PL/pgSQL trigger functions for T‑12 (temperature excursion detection) and T‑13 (quarantine audit logging), and prepare Git commit guidance. All logic was reviewed and adjusted to match the agreed room-level quarantine design and schema v1.
