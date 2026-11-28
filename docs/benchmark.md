# ShelfWise Medical: Benchmark Plan (Sprint 1)

## 1. Decision to investigate

**Question:** Should ShelfWise Medical calculate stock from its movement history whenever the planner runs the shortage query, or maintain a stock summary updated by a database trigger?

- **Design A: Calculate (ledger-derived):** Store stock movements and calculate the stock total by aggregation when the query runs.
- **Design B: Maintain (trigger-maintained):** Store the same movements and maintain a `stock_summary` table through a trigger; the query reads the pre-calculated total.

The experiment investigates the read/write/storage trade-off of these two approaches. Final table names and query details must follow the shared schema and query implementation.

## 2. Dependencies on team implementation

The benchmark depends on the following Sprint 1 work:

| Team work | Dependency for this benchmark |
|---|---|
| Schema / ERD | Use the agreed movement, allocation, batch and related table definitions; do not invent alternate table names or relationships. |
| Seeded generator | Reproducible test data and a way to reset equivalent database states. |
| Integrity / lifecycle | Understand which constraints and triggers are common to both variants and which trigger is specifically responsible for stock-summary maintenance. |
| Cold chain / quarantine | Use the agreed safe-stock semantics; ensure stock cannot be counted as available if quarantined or otherwise blocked. |
| First query | Time the agreed first query, with equivalent results in both designs. |

The full-scale dataset and execution are planned for a later sprint. This plan and prediction are to be agreed before running measurements.

## 3. Hypothesis and prediction (before measurement)

**Qualitative prediction:**
- **Read:** Design B will be faster for queries requiring stock totals because it reads pre-calculated stock rather than aggregating movement history.
- **Write:** Design A will be faster for inserting movements because it does not maintain the stock-summary table. Design B will incur extra trigger work.
- **Storage:** Design B will use more storage because it stores the stock summary in addition to the movement ledger and its indexes.

**Numeric prediction:** Do not fabricate one. Before execution, record a numerical estimate (e.g., expected percentage or multiplicative difference) in this section, agreed by the team, and preserve it unchanged until results are collected. If there is insufficient basis for a numeric estimate, explain the assumption used to make the estimate.

## 4. Metrics

### 4.1 Read performance

Measure elapsed time for the team's agreed first query that reports insufficient safe stock and required additional stock.

- **A:** derive stock totals from movement history within the query.
- **B:** read the stock total from the trigger-maintained summary, while retaining equivalent allocation, expiry, quarantine and other availability logic.

Compare only equivalent query outputs. Record elapsed time in milliseconds.

### 4.2 Write cost

Measure the time to insert a batch of **10,000 inventory movements**.

- **A:** insert the movements with the stock-summary maintenance trigger disabled/absent.
- **B:** insert the same movements with the stock-summary maintenance trigger active.

Keep other integrity rules as equivalent as the implementation permits. Document which triggers and constraints are included. Use equivalent transaction boundaries and commit conditions. Exclude data generation and unrelated setup from timed intervals.

### 4.3 Storage

Measure the database storage footprint using SQLite `dbstat` if available.

Record:
- Overall table and index storage, as practical.
- Movement-ledger table and index storage.
- Stock-summary table and index storage for Design B.
- Relevant SQLite settings and whether WAL or other files are included.

If `dbstat` is unavailable, document that and agree on a fallback before measuring; do not silently substitute a method.

## 5. Data and setup

- Use identical, reproducible seeded data for both variants.
- Planned full-scale project dataset: approximately **120,000 inventory movements** and **15,000 order lines**, when the generator and implementation are ready.
- Do not make full-scale measurements during Sprint 1 if the team plan places them in a later sprint.
- Build or reset A and B from equivalent data.
- Initialize and verify Design B's stock summary against ledger-derived stock before the read benchmark.
- Verify both designs produce equivalent first-query results.
- Exclude data generation, database setup and result printing from timed intervals.

## 6. Measurement methodology

1. Record environment: hardware, operating system, Python and SQLite versions, database settings, benchmark commit and dataset seed.
2. Prepare equivalent database variants for A and B.
3. Run correctness checks before timing.
4. Perform one warm-up run per case; exclude it from measured results.
5. Perform **at least five measured runs for each case**.
6. Interleave A and B runs to reduce systematic timing bias.
7. Record all raw results.
8. Report **median, minimum and maximum**; include the min–max spread.
9. Reset the write-test database to the same starting state before each run so test rows do not accumulate.
10. Use equivalent commit/transaction conditions for write tests.
11. Compare equivalent database states for storage and explain whether indexes, WAL and other files are included.

## 7. Results recording template

### Read query (milliseconds)

| Run | Design A | Design B | Run order / notes |
|---:|---:|---:|---|
| Warm-up | | | Excluded |
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |
| Median | | | |
| Min | | | |
| Max | | | |

### Insert 10,000 movements (milliseconds)

| Run | Design A | Design B | Run order / notes |
|---:|---:|---:|---|
| Warm-up | | | Excluded |
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |
| Median | | | |
| Min | | | |
| Max | | | |

### Storage

| Design | Table / index | Size (bytes/pages) | Notes |
|---|---|---:|---|
| A | Movement history | | |
| A | Indexes | | |
| B | Movement history | | |
| B | Indexes | | |
| B | Stock summary | | |
| B | Stock-summary indexes | | |
| A | Total measured footprint | | |
| B | Total measured footprint | | |

## 8. Correctness checks

Before accepting benchmark results:

- Compare stock totals by product in Design A and Design B.
- Confirm the stock-summary trigger updates the correct product.
- Confirm both first-query versions return equivalent rows and quantities.
- Confirm blocked/quarantined/expired stock is handled according to the agreed query semantics and is not double-counted.
- Confirm exactly 10,000 test movements are inserted in each write run.
- Confirm each run starts from the intended reset state.
- Check for duplicate test data and failed transactions.
- Do not report results from invalid runs; record why they were invalid.

## 9. Fairness and scope controls

- Use the same dataset and business rules.
- Use equivalent SQL workload and output.
- Use the same transaction and commit strategy for writes.
- Keep the stock-maintenance trigger as the key difference between A and B, while documenting unavoidable implementation differences.
- Keep other triggers/constraints consistent where possible.
- Avoid measuring setup, generation, validation or output formatting.
- Preserve raw data and scripts for reproducibility.

## 10. Limitations

- Results apply to this dataset, workload, machine, SQLite version and configuration.
- Synthetic data may not represent real warehouse workloads.
- Maintaining a stock summary adds complexity and creates a risk of inconsistency if triggers or other data changes are incorrect.
- This experiment compares two implementations; it does not prove one design is universally superior.

## 11. Definition of done

- [ ] Plan reviewed and aligned with the team's schema, generator, integrity rules and first query.
- [ ] Prediction recorded before measurement.
- [ ] Both designs are reproducible and use equivalent data.
- [ ] Read query results are verified as equivalent.
- [ ] Write workload and reset procedure are reproducible.
- [ ] Storage measurement method is documented.
- [ ] Warm-up and at least five interleaved runs completed for each case.
- [ ] Raw results, median, minimum and maximum saved.
- [ ] Correctness checks passed.
- [ ] Results, trade-offs and limitations documented.
- [ ] Benchmark evidence linked in the repository.
