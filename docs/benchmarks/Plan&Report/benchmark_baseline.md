# T-16 Numerical Prediction: Design A vs Design B

**Project:** ShelfWise Medical  
**Issue:** #33 Chanbopha   
**Dataset:** Full dataset (~120,000 stock movements and ~15,000 order lines)  
**Status:** Prediction before measurement — estimates only, not measured results.

## Hypothesis

The **Design B will perform better for read queries** because stock values are already calculated and stored in `stock_summary`. Design A must aggregate records from `stock_movement` whenever the query runs.

However **Design B** will have a write-time and storage disadvantage because its summary table must be maintained when stock movements are inserted.

## Numerical Estimates (before measurement)

Design A is the baseline and is set to **100%**. Design B is expressed relative to that baseline.

| Metric | Design A | Design B |
|---|---:|---:|
| Read query time (relative) | 100% | 50% |
| Read performance | 1× | 2× faster (predicted) |
| Insert 10,000 movements (relative time) | 100% | 120% |
| Storage (relative) | 100% | 105% |



These are relative estimates, not fixed times or file sizes. If the Design A result changes, the corresponding Design B estimate changes proportionally.

## Reasons for Each Prediction

### 1. Read query time (Design B: 50%)

- **Design A:** The query calculates stock by reading and aggregating relevant `stock_movement` records at query time.
- **Design B:** The trigger-maintained `stock_summary` table contains precomputed stock totals, so the read query can retrieve those totals instead of calculating them from the movement ledger each time.
- **Reason for 50%:** Avoiding much of the repeated aggregation could reduce the read-query time by approximately half. This is a provisional estimate, not a result derived from an existing benchmark.

### 2. Write time (Design B: 120%)

- **Design A:** Each new movement is inserted into `stock_movement`.
- **Design B:** Each new movement is inserted into `stock_movement`, and a trigger also updates the corresponding `stock_summary` record.
- **Reason for 120%:** The trigger adds work to each write. I estimate that maintaining the summary could add approximately 20% to the time needed to insert 10,000 movements.

    **Note:** The 20% write-time overhead does not mean that every sale must wait for a stock recalculation. The summary is updated incrementally by the trigger, and when sufficient stock is available, the sale can proceed normally. Any waiting would only occur if another database write transaction temporarily holds SQLite's write lock.

### 3. Storage (Design B: 105%)

- **Design A:** Stores the movement ledger.
- **Design B:** Stores the same movement ledger plus the additional `stock_summary` table and any indexes it needs.
- **Reason for 105%:** I assume that the summary table and its indexes will be relatively small compared with the movement ledger, adding approximately 5% to total storage.

## Assumptions and Uncertainty

- Design B is expected to reduce read-query work because stock totals are precomputed.
- The stock-summary trigger is expected to add write overhead because it performs an additional update.
- The summary table and its indexes are expected to require additional storage.
- The exact estimates — 50%, 120%, and 105% — are **initial assumptions chosen to make the predictions measurable**. They are not calculated from the schema, a known formula, or measured results.
- Actual results may differ depending on indexes, query plans, trigger implementation, number of summary rows, transaction size, SQLite behaviour, and database storage allocation.

## Benchmark method

1. Build Design A and Design B from equivalent copies of the same seeded full dataset.
2. Verify that both designs return equivalent results for the first query.
3. Run one warm-up, excluded from the measured results.
4. Perform five interleaved measured runs for each design.
5. For the write test, insert 10,000 movements under equivalent transaction and commit conditions. Reset each test database to the same starting state before each run.
6. Measure storage consistently for both designs and record what is included.
7. Keep the raw results and report median, minimum, and maximum values.
8. Compare the actual results with these predictions and explain any differences.

## Prediction versus Actual Results

| Metric | Design A prediction | Design B prediction | Actual results |
|---|---:|---:|---|
| Read query time | 100% | 50% | To be measured |
| Insert 10,000 movements | 100% | 120% | To be measured |
| Storage | 100% | 105% | To be measured |


