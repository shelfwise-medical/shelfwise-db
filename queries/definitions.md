# Query Definitions & Safe-Stock Contract (Issue #12)

Back to the [README](../README.md) · [Schema v1](../schema/schema.sql) · [First Query Draft](first-query.sql)

## 1. Core Definitions & Table Mapping

To answer the Inventory Planner's primary question (*"Which products have insufficient safe available stock to fulfil outstanding customer orders, and how much more is needed?"*), every quantity is derived directly from `schema/schema.sql` without double-counting overlapping exclusions.

| Term | Exact Definition | Source Table(s) & Condition |
| :--- | :--- | :--- |
| **Physical Stock on Hand** (`on_hand_qty`) | Net physical units physically present in the warehouse for a batch. | `stock_movement`: `SUM(qty)` grouped by `batch_id`. (`receipt` and `+transfer` are positive; `pick`, `-transfer`, `adjustment`, and `destruction` are signed). |
| **Eligible / Safe-to-Ship Batch** | A batch that has not expired and has not been quarantined or destroyed. | `batch`: `status = 'released'` **AND** `expiry_date >= :as_of_date` (where `:as_of_date` is ISO-8601 `YYYY-MM-DD`, e.g. `date('now')`). |
| **Ineligible Batch (Quarantined / Expired / Destroyed)** | Any batch excluded from shipping. Evaluated as a **single boolean filter** (`status <> 'released' OR expiry_date < :as_of_date`) so a batch that is *both* expired and quarantined is excluded once, never subtracted twice. | `batch`: `status IN ('quarantined', 'destroyed')` **OR** `expiry_date < :as_of_date`. |
| **Eligible Physical Stock** (`eligible_stock_qty`) | Total physical stock belonging strictly to **eligible** (`released` and unexpired) batches of a product. | `stock_movement` joined to `batch` where `batch.status = 'released'` and `batch.expiry_date >= :as_of_date`. |
| **Active Reservations / Allocated Stock** (`allocated_qty`) | Units already reserved on **eligible batches** for open customer orders that have not yet been physically picked/deducted from `stock_movement`. | `allocation` joined to `customer_order` (`status IN ('allocated', 'picked', 'packed')`) and joined to `batch` (`status = 'released'` AND `expiry_date >= :as_of_date`). |
| **Safe Available Stock** (`safe_available_qty`) | Net sellable, unexpired, unquarantined units remaining for new/unallocated demand. | $$\text{safe\_available\_qty} = \text{eligible\_stock\_qty} - \text{allocated\_qty}$$ |
| **Outstanding Order Demand** (`outstanding_demand_qty`) | Total units requested on customer orders that have **not yet been allocated** (or fulfilled/cancelled). | `order_line` joined to `customer_order` where `customer_order.status = 'created'`. |
| **Shortage / Additional Stock Needed** (`shortage_qty`) | Additional safe units required to cover all unallocated (`created`) customer orders. | $$\text{shortage\_qty} = \max(0,\; \text{outstanding\_demand\_qty} - \text{safe\_available\_qty})$$ |

---

## 2. Why Overlapping Exclusions Are Never Double-Counted

A naive subtraction formula (`on_hand - expired - quarantined - allocated`) fails whenever two exclusions overlap:
1. **Expired + Quarantined overlap:** If Batch B1 (50 units) was quarantined after a cold-room excursion *and* later passes its `expiry_date`, subtracting `expired` (50) and `quarantined` (50) separately would deduct **100 units** for a 50-unit batch.
2. **Quarantined + Allocated overlap:** If Batch B1 had 20 units reserved in `allocation` before a temperature excursion put B1 into `'quarantined'`, subtracting both `quarantined` (50) and all `allocation` rows (20) would deduct **70 units** for a 50-unit batch (and misreport those 20 units as safely covered).

**Our Rule (Filter First, Then Subtract Active Eligible Allocations):**
- **Step 1:** Include physical `stock_movement.qty` **only** for batches passing `batch.status = 'released' AND batch.expiry_date >= :as_of_date`. Every ineligible batch contributes `0`—regardless of whether it failed one rule or all three.
- **Step 2:** Subtract `allocation.qty` **only** where `customer_order.status IN ('allocated', 'picked', 'packed')` **AND** the allocated batch is still `'released'` and unexpired.
  - Once an order transitions to `'shipped'`, its physical deduction (`kind = 'pick'`, `-qty`) is recorded in `stock_movement` and its status leaves `('allocated', 'picked', 'packed')`, preventing double-subtraction.
  - If an allocated batch becomes `'quarantined'` or expired, its allocation no longer counts as valid coverage; those units must be re-allocated from a healthy batch.

---

## 3. Worked Example by Hand

Assume reference date `:as_of_date = '2026-11-30'` for **Product #1: Insulin Glargine 100 U/ml (`cold_chain = 1`)**.

### Inventory & Batches
| Batch | `lot_no` | `expiry_date` | `batch.status` | Physical `SUM(stock_movement.qty)` | Eligibility Check (`2026-11-30`) | Counts Toward `eligible_stock_qty`? |
| :--- | :--- | :--- | :--- | ---: | :--- | ---: |
| **Batch 1** | `LOT-A01` | `2026-11-15` | `released` | 40 packs | **Expired** (`2026-11-15 < 2026-11-30`) | **0** (excluded) |
| **Batch 2** | `LOT-B02` | `2027-02-10` | `quarantined` | 70 packs | **Quarantined** (`status = 'quarantined'`) | **0** (excluded) |
| **Batch 3** | `LOT-C03` | `2027-04-01` | `released` | 100 packs | **Eligible** (`released` & unexpired) | **100 packs** |
| **Total** | | | | **210 packs** | | **100 packs** |

### Customer Orders
| Order | `customer_order.status` | `order_line.qty` | `allocation` Record | How It Counts |
| :--- | :--- | ---: | :--- | :--- |
| **Order #101** | `allocated` | 60 packs | 60 packs from **Batch 3** (`LOT-C03`) | Subtracts **60 packs** from `eligible_stock_qty` (`allocated_qty = 60`). |
| **Order #102** | `created` | 65 packs | *(None yet)* | Counts as **65 packs** of `outstanding_demand_qty`. |

### Step-by-Step Shortage Calculation
1. **Total Physical On-Hand (`on_hand_qty`):** $40 + 70 + 100 = 210\text{ packs}$
2. **Eligible Physical Stock (`eligible_stock_qty`):** $0 + 0 + 100 = 100\text{ packs}$ *(Batch 1 expired; Batch 2 quarantined)*
3. **Allocated to Other Open Orders (`allocated_qty`):** $60\text{ packs}$ *(Order #101 on Batch 3)*
4. **Safe Available Stock (`safe_available_qty`):**
   $$100 - 60 = 40\text{ packs}$$
5. **Outstanding Unallocated Demand (`outstanding_demand_qty`):**
   $$65\text{ packs}\quad (\text{Order \#102 in status } \texttt{'created'})$$
6. **Shortage / Additional Stock Needed (`shortage_qty`):**
   $$\max(0,\; 65 - 40) = \mathbf{25\text{ packs}}$$

**Result:** Product #1 appears in the headline shortage report with `safe_available_qty = 40`, `outstanding_demand_qty = 65`, and `shortage_qty = 25` packs needed.

---

## 4. Schema v1 Alignment Check (For Erick / Integrity Owners)

- **Confirmed sufficient for v1:** `product`, `batch` (`status`, `expiry_date`), `stock_movement` (`qty`), `customer_order` (`status`, `created_at`), `order_line` (`qty`), and `allocation` (`qty`) contain every column needed to compute `safe_available_qty` and `shortage_qty`.
- **Order lifecycle handoff (Anshpreet):** A `pick` movement (`-qty`) in `stock_movement` must be written at the exact transition out of `('allocated', 'picked', 'packed')` into `'shipped'` so units are never counted in both `allocated_qty` and deducted `on_hand_qty`.
- **Quarantine granularity handoff (Erick & Chengpu):** Currently `batch.status` quarantines an entire batch. If Sprint 2 moves quarantine to `(batch_id, location_id)` so a transfer out of an affected cold room remains shippable, `allocation` will also need `location_id` (or a room-level quarantine table) so `queries/first-query.sql` can join eligibility at the `(batch_id, location_id)` grain.