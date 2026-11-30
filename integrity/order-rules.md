# Order rules (Sprint 1 draft)

Author: Anshpreet Singh · Status: **proposal, to be agreed at the Monday meeting**

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

## 1. Order status transitions

Statuses: `created`, `allocated`, `picked`, `packed`, `shipped`, plus `cancelled`.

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
| `allocated` | allocations are released |
| `picked` / `packed` | allocations are released and a compensating movement puts the goods back into stock |

**How we enforce it:** a small lookup table `order_status_transition(from_status, to_status)` holds the pairs above (including the cancel pairs). A `BEFORE UPDATE OF status` trigger on `order` rejects any change whose pair is not in the table. The rule lives in data, so adding a state later is an `INSERT`, not a new trigger.

## 2. What "allocated" means

An order line is *allocated* when specific batches are reserved for it. One line can be covered by several batches, so allocations live in their own table: `order_line_allocation(order_line_id, batch_id, qty)`.

**A batch may be allocated only if** it is `released` (not quarantined or blocked) and its `expiry_date` is later than the reference date. A stricter variant (minimum remaining shelf life) is an open question for Monday.

**Order of allocation (FEFO):** among eligible batches, take the one with the earliest `expiry_date` first; if a batch cannot cover the whole line, take what it has and continue with the next one. Ties are broken by lowest `batch_id` so the result is deterministic.

**Rules:**

- The sum of `qty` over a line's allocations must equal the line's ordered quantity before the order may move `created → allocated`. If stock is insufficient the order stays `created`.
- Allocated stock counts as *reserved*: available = on hand − reserved.
- An order may move `allocated → picked` only if every allocation has a matching pick movement.

## 3. Stopping negative stock

**Option A: `CHECK` on a stock table.** Keep `stock_balance(batch_id, location_id, qty_on_hand)` with `CHECK (qty_on_hand >= 0)`, updated in the same transaction as each movement.

- Pros: declarative, one line, and the database refuses the bad row no matter which code writes it.
- Cons: the balance is a second copy of what the movements say, so the two can drift if something updates one without the other.

**Option B: `BEFORE INSERT` trigger on `stock_movement`.** The trigger sums the existing movements for that batch and location and raises an error if the new pick would push the total below zero.

- Pros: single source of truth (the movement ledger); no balance table to keep in sync.
- Cons: more code; it recomputes a sum on every insert; and with concurrent writers, two picks can each see enough stock and both succeed unless writes are serialized or rows are locked.

**Proposal:** Option A, with the balance updated by an `AFTER INSERT` trigger on `stock_movement`, so a movement that would break the `CHECK` makes the whole insert fail. We get the simplicity of the `CHECK` and the audit trail of the ledger. If the team prefers fewer tables, Option B is the fallback.

## 4. Duplicated movements

A movement is identified by where it came from, not by its own id. **Natural key: `(source_type, source_ref, source_line_no)`**, e.g. `('delivery', 'DN-2026-0412', 3)` or `('pick', 'ORD-1001', 2)`.

- `UNIQUE (source_type, source_ref, source_line_no)` on `stock_movement`.
- Loading uses an UPSERT (as in Module 4): `INSERT ... ON CONFLICT (source_type, source_ref, source_line_no) DO NOTHING`, so a re-sent delivery is absorbed instead of counted twice.
- Corrections are never edits: they are new movements with their own `source_ref` (e.g. `ADJ-...`) and a reason.
- The ledger is append-only: no `UPDATE` or `DELETE` on `stock_movement`.

## 5. Columns needed from Erick

| Table | Column | Why |
|---|---|---|
| `order` | `status` (FK to the allowed statuses), `status_changed_at`, `status_changed_by` | transition rule, audit |
| `order` | `cancelled_at`, `cancelled_by`, `cancel_reason` | cancellation handling |
| `order_status_transition` | `from_status`, `to_status` (PK on both) | transition lookup |
| `order_line_allocation` | `order_line_id`, `batch_id`, `qty` (`qty > 0`) | reservations |
| `batch` | `expiry_date`, `release_status` (to align with the cold-chain rules, PR #16) | allocation eligibility, FEFO |
| `stock_movement` | `movement_type`, signed `qty`, `batch_id`, `location_id`, `source_type`, `source_ref`, `source_line_no`, `created_at`, `created_by` | ledger, duplicate protection |
| `stock_balance` | `batch_id`, `location_id`, `qty_on_hand` (`CHECK >= 0`) | negative-stock rule |

## 6. Reference date

Rules that depend on "today" (expiry check for allocation, FEFO) must take the date as a parameter, not use the current date. For the seeded demo data, the reference date is 16 March 2026, 08:00 (same as the generator).

## 7. Active allocations and picking

- An allocation is *active* while its order is `allocated`, `picked` or `packed`.
- Active allocations count as reserved stock (available = on hand − reserved).
- Picking turns the reservation into a pick movement; after the pick, the units must not be counted twice (once as reserved and once as removed).
- Cancelling releases the allocation (and returns picked goods via a compensating movement, see section 1).

## Open questions for Monday

1. Cancel from `packed`: allowed (as above) or only up to `picked`?
2. Minimum remaining shelf life when allocating?
3. Option A or B for negative stock?
4. Who decides when a batch becomes `released` (cold-chain rules)?