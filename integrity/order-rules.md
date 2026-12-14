# Order rules (Sprint 1 draft)

Author: Anshpreet Singh · Status: **proposal, updated after review of PR #21, to be agreed at the Monday meeting**

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md) · [Schema v1](../schema/schema.sql)

## 0. Table names

Existing tables in schema v1, used as they are: `customer_order`, `order_line`, `allocation`, `stock_movement`, `batch`, `location`, `product`.

Relevant existing columns:

- `customer_order.status`: `created`, `allocated`, `picked`, `packed`, `shipped`, `cancelled`
- `batch.status`: `released`, `quarantined`, `destroyed`; `batch.expiry_date`
- `stock_movement`: signed `qty`, `kind` (`receipt`, `pick`, `transfer`, `adjustment`, `destruction`), `ts`, `batch_id`, `location_id`, unique `source_ref`
- `allocation`: `(order_id, product_id, batch_id)` primary key and `qty`

Proposed new table (**new**): `order_status_transition`. Proposed new columns are marked **(proposed addition)** in section 5.

## 1. Order status transitions

**Allowed (one step forward only):**

| From | To |
|---|---|
| `created` | `allocated` |
| `allocated` | `picked` |
| `picked` | `packed` |
| `packed` | `shipped` |

**Forbidden:** skipping a state (`created → shipped`, `allocated → packed`, ...), going backwards (`packed → picked`), and any change out of `shipped` or `cancelled` (both are final).

**Cancellation:** allowed from `created`, `allocated`, `picked` and `packed`; not from `shipped` (goods have left, so that would be a return, which is a separate process).

| Cancelled from | What must happen |
|---|---|
| `created` | nothing to undo |
| `allocated` | allocations are released (they stop counting, see section 7) |
| `picked` / `packed` | a compensating movement puts the picked goods back into stock (`kind = 'adjustment'`, `source_ref` starting with `cancel:`) |

**How we enforce it:** a lookup table `order_status_transition(from_status, to_status)` (**new**) holds the pairs above (including the cancel pairs). A `BEFORE UPDATE OF status` trigger on `customer_order` rejects any change whose pair is not in the table. The rule lives in data, so adding a state later is an `INSERT`, not a new trigger. (The `CHECK` on `status` in v1 only restricts the list of values, not the transitions.)

## 2. What "allocated" means

An order line is *allocated* when specific batches are reserved for it. Each reservation is one row in `allocation` (order, product, batch, `qty`). The composite foreign key `(order_id, product_id)` links it to its `order_line`.

**A batch may be allocated only if** `batch.status = 'released'` (not `quarantined` or `destroyed`) and its `expiry_date` is later than the reference date (section 6). A stricter variant (minimum remaining shelf life) is an open question for Monday.

**Order of allocation (FEFO):** among eligible batches, take the one with the earliest `expiry_date` first; if a batch cannot cover the whole line, take what it has and continue with the next one. Ties are broken by lowest `batch_id` so the result is deterministic.

**Rules:**

- The sum of `allocation.qty` over an order line must equal `order_line.qty` before the order may move `created → allocated`. If stock is insufficient the order stays `created`.
- The order moves `allocated → picked` in the same transaction that inserts the pick movements for all its allocations (section 7).

## 3. Stopping negative stock

In schema v1 stock is not stored; it is `SUM(qty)` of `stock_movement` per batch and location. That decides the options.

**Option A: stored balance with a `CHECK`.** A table `stock_balance(batch_id, location_id, qty_on_hand)` (**new**) with `CHECK (qty_on_hand >= 0)`, updated by a trigger on each movement.

- Pros: declarative, and the database refuses the bad row no matter which code writes it; fast reads.
- Cons: a second copy of what the movements say, so it can drift; one more table and trigger; every write costs more.

**Option B: `BEFORE INSERT` trigger on `stock_movement`.** For a movement with `qty < 0`, the trigger sums the existing movements of that batch and location and raises an error if the result would be below zero.

- Pros: single source of truth (the movement ledger); no new table; matches schema decision 4.
- Cons: recomputes a sum on every outgoing movement (an index on `batch_id` and `location_id` helps); with concurrent writers two picks could both pass the check. SQLite serializes writers, so this is not a problem in our local-first setup; it would be after a move to PostgreSQL.

**Proposal:** Option B for Sprint 2, because it fits schema v1. Option A is adopted only if Chanbopha's benchmark (calculated vs. stored stock) shows that stored stock is worth its write cost.

## 4. Duplicated movements

**Natural key: the existing unique `source_ref`** (schema decision 5). No schema change. Its format carries the source of the movement: `<kind>:<document>:<line>`.

- `receipt:DN-2026-0412:3` (delivery note 0412, line 3)
- `pick:1001:7:42` (order 1001, product 7, batch 42, which is one allocation row)
- `cancel:1001:7:42` (compensating movement for that pick)

A re-sent delivery produces the same `source_ref`, so `INSERT ... ON CONFLICT (source_ref) DO NOTHING` absorbs it instead of counting it twice (as in Module 4). Corrections are never edits: they are new movements with their own `source_ref` (`adjustment`). The ledger is append-only: no `UPDATE` or `DELETE` on `stock_movement`.

## 5. Columns needed from Erick

Everything not listed here already exists in v1.

| Table | Column | Why |
|---|---|---|
| `order_status_transition` (**new**) | `from_status`, `to_status` (PK on both) | transition lookup |
| `customer_order` | `status_changed_at` **(proposed addition)** | audit |
| `customer_order` | `cancelled_at`, `cancelled_by`, `cancel_reason` **(proposed addition)** | cancellation handling (Erick's open item 2) |
| `stock_movement` | `created_by` **(proposed addition)** | who did it (Erick's open item 3) |

`allocation` needs no new column: it is reserved while its order has status `allocated` (section 7).

## 6. Reference date

Rules that depend on "today" (expiry check for allocation, FEFO) take the date as a parameter, not the current date. For the seeded demo data, the reference date is 16 March 2026, 08:00 (same as the generator).

## 7. Picking and reservations (no double deduction)

- A physical pick movement (`kind = 'pick'`, negative `qty`) is inserted for every allocation row when the order moves `allocated → picked`, in the same transaction as the status change.
- An allocation counts as reserved **only while its order has status `allocated`**. Once the pick movements exist, the stock is already deducted, so the allocation must not be subtracted again. Allocations of `picked`, `packed`, `shipped` and `cancelled` orders never count.
- Available = on hand (`SUM(qty)` of movements) − reserved (`allocation.qty` of orders with status `allocated`), counting only batches with `status = 'released'` and a later `expiry_date` than the reference date.
- Sprint 1 picks all allocations of an order together (no partial picks).
- **T-29, one rule for the shortage query, `fefo_pick_list` and the picking trigger:**
  - *Free stock of a batch for an order* = eligible stock (released, not expired, rooms without an open hold, rooms with more than zero) − what **other** allocated orders reserve on that batch, never below zero. The other orders' reservation is taken from the batch's rooms in room order first. `allocated → picked` is refused ("other allocated orders reserve part of it") when an allocation is larger than its free stock, and the pick movements go to exactly the rooms `fefo_pick_list` shows. Example: 30 eligible, 25 reserved by another order, this order allocated 10 → `fefo_pick_list` PICK 5 / SHORT 5, the trigger refuses, the first query reports the product short by 5.
  - *Fulfilment:* a line is covered only by its allocations. The part of a line of an allocated order without an allocation is outstanding demand in the first query, a SHORT row in `fefo_pick_list`, and `allocated → picked` is refused ("not fully allocated"). Example: 100 ordered, 60 allocated → PICK 60, SHORT 40, refused.
  - Evidence: `integrity/test_t29.py` (fixture cases, answer keys, trigger and `fefo_pick_list` agree on every allocated order).
  - *Reservations above eligible stock (proposal, Smit to confirm):* the first query counts a reservation only up to the eligible stock of its batch; the rest is `unsafe_reserved_qty` and is part of the shortage (50 reserved, 30 eligible → safe available 0, unsafe 20). Same as `fefo_pick_list`, which never offers more than the free stock.
  - *Batch with all rooms held (fixed 14 Dec 2026):* its eligible stock is 0, so its whole reservation is `unsafe_reserved_qty` and counts as shortage. Before, the reservation dropped out of the first query. New answer keys: small adds product 4 short by 8; full changes products 12, 15, 45 and 49 (17 rows, insulin still short by 40).
- To be confirmed with Smit: his first query uses the same rule.

## Open questions for Monday

1. Cancel from `packed`: allowed (as above) or only up to `picked`?
2. Minimum remaining shelf life when allocating?
3. Option A or B for negative stock? (My proposal: B, unless the benchmark says otherwise.)
4. `allocation` has no location, but a pick movement needs `location_id`. Who chooses the location when picking: the pick step (any location with stock), or a `location_id` on `allocation`?
5. Compensating movement after cancel: `kind = 'adjustment'` (no schema change) or a new kind `return`?