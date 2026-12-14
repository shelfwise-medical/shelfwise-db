# Query Definitions & Safe-Stock Contract (T-02 / T-14 / Issue #12)

Back to the [README](../README.md) · [Schema v2](../schema/schema.sql) · [First Query](first-query.sql) · [Generator Design](../generator/README.md) · [Order Rules](../rules/order-rules.md)

## 1. Core Definitions & Table Mapping

To answer the Inventory Planner's primary question (*"Which products have insufficient safe available stock to fulfil outstanding customer orders, and how much more is needed?"*), every quantity is derived directly from `schema/schema.sql` (v2) without double-counting overlapping exclusions.

- **Reproducible Reference Date (`:as_of_date`):** All expiry and open-order checks evaluate against `:as_of_date` (ISO-8601 `YYYY-MM-DD`). When `:as_of_date` is omitted or `NULL`, queries default to **`'2026-03-16'`** (Monday 16 March 2026, 08:00 — the seeded operational snapshot date in `generator/README.md`) so results remain deterministic across machines while still accepting an explicit date parameter in production.

| Term | Exact Definition | Source Table(s) & Condition |
| :--- | :--- | :--- |
| **Physical Stock on Hand** (`on_hand_qty`) | Net physical units physically present in each room for a batch. | `stock_movement`: `SUM(qty)` grouped by `(batch_id, location_id)`. (`receipt` and `+transfer` are positive; `pick`, `-transfer`, `adjustment`, and `destruction` are signed). |
| **Eligible / Safe-to-Ship Batch-Location** | A batch-room slice that has not expired (strictly later than `:as_of_date`, Decision B / T-02), has not been destroyed (`batch.status = 'released'`), and has no open room-level quarantine hold (`Decision C / T-03`). | `batch`: `status = 'released'` **AND** `expiry_date > :as_of_date` (default `'2026-03-16'`) **AND** `NOT EXISTS` open row in `quarantine_hold` (`batch_id`, `location_id`, `to_ts IS NULL`). |
| **Ineligible Stock (Quarantined / Expired / Destroyed)** | Any batch-location slice excluded from shipping. Evaluated as a **single boolean filter** so stock that is *both* expired and under an open `quarantine_hold` is excluded once, never subtracted twice. | `batch.status = 'destroyed'` **OR** `batch.expiry_date <= :as_of_date` **OR** `EXISTS (quarantine_hold WHERE batch_id = b.batch_id AND location_id = sm.location_id AND to_ts IS NULL)`. |
| **Eligible Physical Stock** (`eligible_stock_qty`) | Total physical stock belonging strictly to **eligible** (`released`, strictly unexpired, and unquarantined in its current room) batch-location slices of a product. | `stock_movement` joined to `batch` where `batch.status = 'released'`, `batch.expiry_date > :as_of_date`, and no open `quarantine_hold` (`to_ts IS NULL`) exists for `(batch_id, location_id)`. |
| **Active Reservations / Allocated Stock** (`allocated_qty`) | Units already reserved on **eligible batches** for open customer orders in `allocated` status (Decision A / T-14). Once an order moves to `picked` or `packed`, physical `pick` (`-qty`) movements are already deducted from `stock_movement`. | `allocation` joined to `customer_order` (`status = 'allocated'`) and `batch` (`status = 'released'` AND `expiry_date > :as_of_date` with at least one unquarantined location). **T-29:** per batch, at most that batch's eligible stock counts; the rest is `unsafe_reserved_qty`. |
| **Unsafe Reservation** (`unsafe_reserved_qty`) | T-29: the part of a reservation above the eligible stock of its batch (for example 50 reserved, 30 eligible after a hold → 20; a batch whose rooms are all held has 0 eligible, so all of its reservation is unsafe, since 14 Dec). That stock cannot be picked, so it is reported as shortage instead of making safe available stock negative. | $$\text{unsafe\_reserved\_qty} = \sum_{\text{batch}} \max(0,\; \text{reserved} - \text{eligible})$$ |
| **Safe Available Stock** (`safe_available_qty`) | Net sellable, unexpired, unquarantined units remaining for new/unallocated demand. | $$\text{safe\_available\_qty} = \text{eligible\_stock\_qty} - \text{allocated\_qty}$$ |
| **Outstanding Order Demand** (`outstanding_demand_qty`) | Total units requested on customer orders that have **not yet been allocated** (or fulfilled/cancelled), plus (T-29) the part of a line of an `allocated` order that has no allocation. | `order_line` joined to `customer_order` where `status = 'created'`, plus `order_line.qty − SUM(allocation.qty)` for `status = 'allocated'`. |
| **Shortage / Additional Stock Needed** (`shortage_qty`) | Additional safe units required to cover all unallocated (`created`) customer orders. | $$\text{shortage\_qty} = \max(0,\; \text{outstanding\_demand\_qty} + \text{unsafe\_reserved\_qty} - \text{safe\_available\_qty})$$ |

---

## 2. Why Overlapping Exclusions Are Never Double-Counted

A naive subtraction formula (`on_hand - expired - quarantined - allocated`) fails whenever two exclusions overlap:
1. **Expired + Quarantined overlap:** If Batch B1 in Cold Room 2 (50 units) has an open `quarantine_hold` after a cold-room excursion *and* later reaches or passes its `expiry_date`, subtracting `expired` (50) and `quarantined` (50) separately would deduct **100 units** for a 50-unit slice.
2. **Quarantined + Allocated overlap:** If Batch B1 had 20 units reserved in `allocation` before a temperature excursion opened a `quarantine_hold` on `(B1, Cold Room 2)`, subtracting both `quarantined` (50) and all `allocation` rows (20) would deduct **70 units** for a 50-unit slice (and misreport those 20 units as safely covered).

**Our Rule (Filter First at `(batch_id, location_id)`, Then Subtract Active Eligible Allocations):**
- **Step 1:** Include physical `stock_movement.qty` **only** for `(batch_id, location_id)` slices passing `batch.status = 'released'`, `batch.expiry_date > :as_of_date`, and `NOT EXISTS (... quarantine_hold ... to_ts IS NULL)`. Every ineligible slice contributes `0`—regardless of whether it failed one rule or all three.
- **Step 2:** Subtract `allocation.qty` **only** where `customer_order.status = 'allocated'` **AND** the allocated batch is still `'released'`, strictly unexpired (`expiry_date > :as_of_date`), and not blocked by an open `quarantine_hold`.
  - Per `rules/order-rules.md` (Section 7) and `generator/README.md` (v1.1), a physical `pick` (`-qty`) movement is inserted into `stock_movement` atomically when an order transitions `allocated → picked`. Counting only `status = 'allocated'` in `active_allocations` ensures `picked`, `packed`, and `shipped` orders are never subtracted twice.
  - If an allocated batch becomes blocked by an open `quarantine_hold` or expires, its allocation no longer counts as valid coverage; those units must be re-allocated from a healthy batch/room.

---

## 3. Worked Example by Hand

Aligned with the seeded generator reference date **`:as_of_date = '2026-03-16'`** (Monday 16 March 2026, 08:00) for **Product #1: Insulin Glargine 100 U/ml (`cold_chain = 1`)**.

### Inventory & Batch-Location Slices
| Batch | `lot_no` | Room (`location_id`) | `expiry_date` | `batch.status` | Open `quarantine_hold` (`to_ts IS NULL`)? | Physical `SUM(stock_movement.qty)` | Eligibility Check (`2026-03-16`) | Counts Toward `eligible_stock_qty`? |
| :--- | :--- | :--- | :--- | :--- | :--- | ---: | :--- | ---: |
| **Batch 1** | `LOT-A01` | Cold Room 1 | `2026-03-01` | `released` | No | 40 packs | **Expired** (`2026-03-01 <= 2026-03-16`) | **0** (excluded) |
| **Batch 2** | `LOT-B02` | Cold Room 2 | `2026-06-15` | `released` | **Yes** (`hold_id = 1`) | 70 packs | **Quarantined in Room** (`to_ts IS NULL`) | **0** (excluded) |
| **Batch 2** | `LOT-B02` | Cold Room 1 | `2026-06-15` | `released` | No | 30 packs | **Eligible** (healthy room, Decision C) | **30 packs** |
| **Batch 3** | `LOT-C03` | Cold Room 1 | `2026-08-01` | `released` | No | 70 packs | **Eligible** (`released` & `expiry_date > 2026-03-16`) | **70 packs** |
| **Total** | | | | | | **210 packs** | | **100 packs** |

### Customer Orders
| Order | `customer_order.status` | `order_line.qty` | `allocation` Record | How It Counts |
| :--- | :--- | ---: | :--- | :--- |
| **Order #101** | `allocated` | 60 packs | 60 packs from **Batch 3** (`LOT-C03`) | Subtracts **60 packs** from `eligible_stock_qty` (`allocated_qty = 60`). |
| **Order #102** | `created` | 65 packs | *(None yet)* | Counts as **65 packs** of `outstanding_demand_qty`. |

### Step-by-Step Shortage Calculation
1. **Total Physical On-Hand (`on_hand_qty`):** $40 + 70 + 30 + 70 = 210\text{ packs}$
2. **Eligible Physical Stock (`eligible_stock_qty`):** $0 + 0 + 30 + 70 = 100\text{ packs}$ *(Batch 1 expired on/before 2026-03-16; Batch 2 in Cold Room 2 blocked by open `quarantine_hold`, while Batch 2's 30 packs in Cold Room 1 remain eligible)*
3. **Allocated to Other Open Orders (`allocated_qty`):** $60\text{ packs}$ *(Order #101 on Batch 3)*
4. **Safe Available Stock (`safe_available_qty`):**
   $$100 - 60 = 40\text{ packs}$$
5. **Outstanding Unallocated Demand (`outstanding_demand_qty`):**
   $$65\text{ packs}\quad (\text{Order \#102 in status } \texttt{'created'})$$
6. **Shortage / Additional Stock Needed (`shortage_qty`):**
   $$\max(0,\; 65 - 40) = \mathbf{25\text{ packs}}$$

**Result:** Product #1 appears in the headline shortage report on `2026-03-16` with `safe_available_qty = 40`, `outstanding_demand_qty = 65`, and `shortage_qty = 25` packs needed.

---

## 4. Schema & Integration Alignment Check

- **Generator alignment (Roberto, Issue #9 / v2):** Reference date defaults to `'2026-03-16'` (matching `generator/README.md`), `expiry_date > :as_of_date` excludes batches expiring on or before the reference date, and only `customer_order.status = 'allocated'` counts as reserved stock (since generator v2 emits `pick` movements for `picked`/`packed` orders). Verified on seed 42 small dataset (`[(7, 50), (2, 32), (8, 20)]`) and full dataset (all 11 planted shortages).
- **Order lifecycle handoff (Anshpreet, Issue #10 / T-01 / T-02):** Matches `rules/order-rules.md` Sections 2, 6, and 7 (`expiry_date > :as_of_date` and atomic `pick` deduction at `allocated → picked`).
- **Room-level quarantine integration (Erick & Chengpu, Decision C / T-03 / T-12):** Implemented in `queries/first-query.sql` against schema v2's `quarantine_hold` table (`WHERE qh.batch_id = b.batch_id AND qh.location_id = sm.location_id AND qh.to_ts IS NULL`), blocking only stock in the quarantined room while preserving stock of the same batch in healthy rooms.