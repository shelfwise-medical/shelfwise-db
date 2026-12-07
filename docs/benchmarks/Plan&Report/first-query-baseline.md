# T-15: First Query Baseline Plan and Timing (Full Dataset)

**Project:** ShelfWise Medical  
**Task:** T-15 (Sprint 2 — Queries & indexes)  
**Owner:** Smit Vekariya  
**Query:** [`queries/first-query.sql`](../../queries/first-query.sql) (`:as_of_date = NULL` $\rightarrow$ defaults to `'2026-03-16'`)  
**Dataset:** Full dataset (`py generator/generate.py --full`, seed 42; fingerprint `920f534c4a1f8393c3f3590893f96166f61cc18b7bc3fcce6f965bf2c0424464`)

---

## 1. Environment & Dataset Scale

- **Database engine:** Local SQLite (`shelfwise.db` built via `generator/generate.py --full`)
- **Table row counts:**
  - `product`: 200
  - `supplier`: 15
  - `location`: 8
  - `batch`: 1,500
  - `stock_movement`: 117,993
  - `sensor_reading`: 64,227
  - `customer`: 120
  - `customer_order`: 3,000
  - `order_line`: 14,755
  - `allocation`: 865
- **Measurement protocol:** 1 warm-up execution (excluded) followed by 5 consecutive measured executions via Python `sqlite3` using `time.perf_counter()`.

---

## 2. Baseline Execution Timings (5 Runs, Full Dataset)

| Run | Execution Time (ms) | Rows Returned |
| --- | ---: | ---: |
| Warm-up *(excluded)* | — | 11 |
| Run 1 | 222.845 | 11 |
| Run 2 | 215.512 | 11 |
| Run 3 | 236.078 | 11 |
| Run 4 | 293.873 | 11 |
| Run 5 | 307.855 | 11 |
| **Median** | **236.078** | **11** |
| **Min / Max** | **215.512 / 307.855** | **11** |

All 11 shortage rows returned match the generator's planted answer key `[(5, 60), (16, 14), (37, 42), (67, 50), (76, 40), (90, 51), (94, 22), (103, 27), (125, 43), (130, 59), (176, 56)]`.

---

## 3. Baseline `EXPLAIN QUERY PLAN` Output

```text
(3, 0, 0, 'MATERIALIZE eligible_product_stock')
(5, 3, 0, 'CO-ROUTINE eligible_batch_stock')
(8, 5, 0, 'MATERIALIZE params')
(10, 8, 0, 'SCAN CONSTANT ROW')
(27, 5, 0, 'SCAN b')
(33, 5, 0, 'SCAN p')
(38, 5, 0, 'SEARCH sm USING INDEX ix_movement_batch (batch_id=?) LEFT-JOIN')
(88, 3, 0, 'SCAN eligible_batch_stock')
(91, 3, 0, 'USE TEMP B-TREE FOR GROUP BY')
(134, 0, 0, 'MATERIALIZE active_allocations')
(146, 134, 0, 'SCAN a USING INDEX sqlite_autoindex_allocation_1')
(149, 134, 0, 'SEARCH co USING INTEGER PRIMARY KEY (rowid=?)')
(154, 134, 0, 'SEARCH b USING INTEGER PRIMARY KEY (rowid=?)')
(159, 134, 0, 'SCAN p')
(164, 134, 0, 'USE TEMP B-TREE FOR GROUP BY')
(208, 0, 0, 'MATERIALIZE outstanding_demand')
(217, 208, 0, 'SCAN ol USING INDEX ix_order_line_product')
(220, 208, 0, 'SEARCH co USING INTEGER PRIMARY KEY (rowid=?)')
(260, 0, 0, 'SCAN pr USING INDEX sqlite_autoindex_product_1')
(267, 0, 0, 'BLOOM FILTER ON eps (product_id=?)')
(277, 0, 0, 'SEARCH eps USING AUTOMATIC COVERING INDEX (product_id=?) LEFT-JOIN')
(288, 0, 0, 'BLOOM FILTER ON aa (product_id=?)')
(298, 0, 0, 'SEARCH aa USING AUTOMATIC COVERING INDEX (product_id=?) LEFT-JOIN')
(309, 0, 0, 'BLOOM FILTER ON od (product_id=?)')
(319, 0, 0, 'SEARCH od USING AUTOMATIC COVERING INDEX (product_id=?) LEFT-JOIN')
(386, 0, 0, 'USE TEMP B-TREE FOR ORDER BY')
```

## **4. Bottleneck Analysis & Candidate Indexes for T-17**

1. **Full `batch` table scan + temp B-tree sort (`SCAN b` + `USE TEMP B-TREE FOR GROUP BY`):**
   - `eligible_batch_stock` scans all 1,500 rows of `batch` to filter `status = 'released' AND expiry_date > :as_of_date`, and then `eligible_product_stock` builds a temporary B-tree to group by `product_id`.
   - **Candidate indexes:**
     ```sql
     CREATE INDEX ix_batch_status_expiry_product
     ON batch(status, expiry_date, product_id);

     CREATE INDEX ix_movement_batch_qty
     ON stock_movement(batch_id, qty);
     ```
     The second is a covering index so SQLite can sum `qty` without reading table heap rows across 117,993 movements.

2. **Full `order_line` scan across closed orders (`SCAN ol USING INDEX ix_order_line_product`):**
   - `outstanding_demand` scans all 14,755 `order_line` rows and looks up `customer_order` by `rowid` just to keep rows where `customer_order.status = 'created'`.
   - **Candidate indexes:**
     ```sql
     CREATE INDEX ix_order_status
     ON customer_order(status);

     CREATE INDEX ix_order_line_order_product_qty
     ON order_line(order_id, product_id, qty);
     ```
     These allow SQLite to drive `outstanding_demand` from `customer_order.status = 'created'` first and cover `(product_id, qty)`.

3. **Temp B-tree in `active_allocations`:**
   - **Candidate index:**
     ```sql
     CREATE INDEX ix_allocation_product_order_batch_qty
     ON allocation(product_id, order_id, batch_id, qty);
     ```
     This eliminates the temp B-tree `GROUP BY` in `active_allocations`.