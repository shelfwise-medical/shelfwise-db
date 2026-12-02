# Cold-chain integrity rules (Sprint 1)

Owner: Chengpu Li
Status: **Proposed. Not yet team-agreed.** The quarantine decision below is recorded here for confirmation at the Sprint 1 review.
Scope: rules on paper only. Triggers and constraints are Sprint 2 work.
Baseline: `schema/schema.sql` (schema v1). Table and column names used below are exactly those of v1; this document asks for no change to v1.

## 1. Objects this document uses (all v1, unchanged)

| Concept | v1 object | Note |
|---|---|---|
| Cold room | `location.location_id`, `location.is_cold_room` | Only `is_cold_room = 1` is temperature controlled |
| Temperature band | `product.min_temp_c`, `product.max_temp_c`, `product.cold_chain` | Band is per product |
| Batch state | `batch.status` | v1 domain: `released`, `quarantined`, `destroyed` |
| Stock position | `stock_movement(batch_id, location_id, qty, kind, ts)` | Signed `qty`; position is derived, never stored on `batch` |
| Temperature log | `sensor_reading(location_id, ts, temp_c)` | Primary key `(location_id, ts)` |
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

## 4. Decision record: quarantine granularity (Sprint 1)

**Decision:** for Sprint 1, quarantine is applied at **batch level**. If any positive quantity of a batch is present in an affected cold room at the end of a confirmed excursion, the whole batch is set to `batch.status = 'quarantined'`.

**Status of this decision:** proposed by the integrity workstream, recorded here for confirmation at the Sprint 1 review. It is not a team agreement until confirmed there.

**Why batch level for Sprint 1:**
- `batch.status` is one value per batch; v1 has nothing that can block part of a batch while leaving the rest usable.
- It is the conservative choice: when in doubt, block the stock.
- It keeps Sprint 1 free of schema changes.

**Accepted consequence:** a batch split across two rooms is fully quarantined even when only one room faulted, so good stock in the healthy room is blocked until a quality manager releases it. This is a deliberate safety-over-availability trade-off, not an oversight.

**Status transitions involved:** `released → quarantined` (automatic on confirmed excursion), `quarantined → released` (quality manager release), `quarantined → destroyed` (write-off).

## 5. Sprint 2 extension (proposed, not Sprint 1): location-level quarantine

5.1 Alternative: quarantine only the stock physically in the affected room, leaving the rest of the batch usable.
5.2 Not expressible in v1 — `batch.status` is per batch, and v1 has no per-location stock balance to attach a location-level block to.
5.3 Would need one of:
- `stock_balance(batch_id, location_id, qty)` — materialised on-hand per location, which also makes the position query in section 6 trivial;
- `quarantine_scope(quarantine_id, batch_id, location_id, from_ts, to_ts)` — explicit blocked batch/location pairs.
5.4 Would also change downstream logic: available stock could no longer be filtered on `batch.status` alone but must exclude blocked (batch, location) pairs — affects both allocation rules and the available-stock query.
5.5 Scheduling: evaluate in Sprint 2 alongside the schema v2 discussion. Not required for Sprint 1 sign-off.

## 6. Identify batches present in the affected cold room
To find which batches were inside the cold room at the end of the temperature excursion (time `T`):

For every combination of `batch_id` and `location_id`, sum all signed quantity values from `stock_movement` with timestamp less than or equal to `T` for that location.
If the resulting total quantity is greater than zero, that batch was physically present in the affected location at time `T`.

> Note: `stock_movement.qty` is signed: positive for stock entering the location, negative for stock leaving.

## 7. Keeping quarantined stock out of orders

7.1 Allocation must reject any `batch_id` with `batch.status <> 'released'`.
7.2 The same guard is re-checked at pick time, because a batch can be quarantined after it was allocated; a pick against a no-longer-`released` batch is refused and its allocation released.
7.3 Available stock = on-hand from `stock_movement` for `batch.status = 'released'`, minus quantities already held in `allocation`.
7.4 Expiry is separate: it is judged on `batch.expiry_date` and belongs to the order rules. This document only requires that quarantine never re-enables an expired batch.

## 8. Release from quarantine

8.1 Only a quality manager may set `quarantined → released`. Warehouse and sales roles must not have that path.
8.2 Release requires the excursion event that caused it, a recorded justification, and confirmation that the affected stock was assessed.
8.3 v1 has no user or role table, so this is a business rule, not an enforceable constraint. It stays a rule on paper for Sprint 2 to enforce.

## 9. Audit trail (gap in v1, deferred)

9.1 Required: `batch.status` changes with their causing excursion, release decisions, and movements of quarantined stock.
9.2 v1 has no audit table and no actor identity. Columns a future audit table would need: `table_name`, `record_id`, `old_value`, `new_value`, `actor_id`, `change_ts`, `reason`, `excursion_id`.
9.3 Therefore the audit trail is a **Sprint 2 schema addition**, not a Sprint 1 implementation. Until then, `stock_movement` remains the movement history.

## 10. What this asks of Erick

10.1 Sprint 1: no change to schema v1. All rules above run on existing tables.
10.2 Please confirm, rather than add:
- `batch.status` accepts `quarantined` and is not restricted to `released`/`destroyed`;
- `sensor_reading` primary key is exactly `(location_id, ts)`;
- `stock_movement.qty` is signed for both receipt and issue.
10.3 Proposed v2 items (later, not now): audit table per 9.2; `stock_balance` or `quarantine_scope` per 5.3.

## 11. Open points

11.1 Erick: is the 30-minute sustained threshold acceptable, and is the aggregate query in 6.3 acceptable for Sprint 1?
11.2 Anshpreet: does the pick-time re-check in 7.2 fit the order rules without deadlocking the allocation flow?

## 12. Basis

1. Sprint 1 issue requirements: sensor key and sampling, excursion threshold with justification, quarantine scope decision, allocation guard, audit fields.
2. Schema v1 / ER diagram: object and column names, `batch.status` domain, `sensor_reading` key, signed `stock_movement.qty`.
3. Pharmaceutical cold-chain practice: per-product bands, sustained-excursion assessment, traceability for safety-critical status changes.
4. Team scope: Sprint 1 documentation only; behaviour in Sprint 2.