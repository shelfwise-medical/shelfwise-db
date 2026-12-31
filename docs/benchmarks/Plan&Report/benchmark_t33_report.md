# T-33  Final benchmark: calculated vs. stored stock

**Project:** ShelfWise Medical · **Date:** 12 December 2026  
**Task:** T-33 ·  
**Status:** Measurements complete. **Team decision (14 December 2026): keep Design A (calculated stock)**; Design B is the measured, documented alternative (section 6).

## 1. Purpose and designs

Compare two stock designs under the integrated warehouse rules, including room-level quarantine (T-03/T-04), the reservation cap (T-29), and the covering index (T-31).

- **Design A : calculated stock:** aggregate the append-only `stock_movement` ledger at query time.
- **Design B : stored stock:** retain the same ledger and maintain `stock_summary` per `(batch_id, location_id)` with an INSERT trigger. Apply expiry, quarantine and reservation rules at query time; the summary stores physical stock, not safe available stock.

Both designs use the same source data, shared schema, indexes and business rules. Design B adds a derived table, its primary-key index and a maintenance trigger.

## 2. Dataset and method

| Item | Value |
|---|---|
| Dataset | Full, seed 42; integrated ingestion |
| Stock movements / order lines | 117,993 / 14,755 |
| Sensor readings / allocations | 64,227 / 865 |
| Open quarantine holds | 96 |
| Ingestion rejects / FK problems | 0 / 0 |
| Reference date | 2026-03-16 |
| Environment | Windows 11 (10.0.26300), Python 3.14.10, SQLite 3.53.1 |
| CPU | Intel64 Family 6 Model 183 Stepping 1 |
| SQLite settings | WAL, busy timeout 5,000 ms, synchronous FULL, BEGIN IMMEDIATE |
| Repetitions | 3 executions × 5 interleaved measurements per design, after warm-up |
| Read workload | Execute and fetch the final shortage query |
| Write workload | Insert and commit 10,000 positive receipt movements on fresh disposable copies |
| Storage | Initial checkpointed database sizes and dbstat allocations |

Copying, validation and checkpointing are excluded from timed writes. All three receipts report identical source database, query and build-file hashes. The Git HEAD identifies the shared base; the T-33 implementation is a separate contribution.


## 3. Correctness before performance

All three executions passed:

- Initial stored stock equals ledger stock (0 missing/incorrect and 0 unexpected records).
- Exact A/B shortage query equivalence: 17 shortage rows; insulin (product 1) short by 40 units.
- Room-level holds, reservation cap (30 eligible / 50 reserved / 20 unsafe), partial allocation and rejected partial pick.
- Strict expiry boundary, held-pick refusal, receipt replay, negative stock rejection, atomic picking, cancellation and rollback.
- Exact A/B shortage equivalence after every measured receipt workload.

**Known scope at the time of measurement:** both designs preserved the T-29 behavior that omitted reservations on batches whose rooms are all held. **Fixed on 14 December 2026** in both queries (see the [decision record](../../decision-record.md#t-29-reservations-on-batches-whose-rooms-are-all-held-14-december-2026)); the correctness fixture now expects that reservation as shortage, and A/B equivalence was rechecked on the full dataset (17 rows, 827 deficit units). The timings above were measured before the fix and were not repeated.

## 4. Measured results

All times are in milliseconds. Each execution contains five measured runs per design.

| Execution | Read A median | Read B median | Read speedup | Write A median | Write B median | Write overhead |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 30.234 | 6.379 | 4.74× | 831.171 | 926.642 | +11.49% |
| 2 | 29.581 | 6.015 | 4.92× | 322.250 | 360.435 | +11.85% |
| 3 | 58.980 | 19.294 | 3.06× | 766.627 | 1029.527 | +34.29% |

### Pooled statistics (all 15 measurements per design)

| Metric | Design A | Design B |
|---|---:|---:|
| Read median (ms) | 30.536 | 6.379 |
| Read minimum (ms) | 28.738 | 5.728 |
| Read maximum (ms) | 96.155 | 24.432 |
| Read range (ms) | 67.417 | 18.704 |
| Write median (ms) | 720.783 | 764.073 |
| Write minimum (ms) | 311.329 | 339.140 |
| Write maximum (ms) | 906.271 | 1157.325 |
| Write range (ms) | 594.942 | 818.185 |
| Storage (bytes) | 20,512,768 | 20,566,016 |
| Storage (MiB) | 19.5625 | 19.6133 |

- Read: 4.79× speedup; 79.11% lower pooled median time. B wins all 15 paired reads.
- Write: 6.01% higher pooled median time (+43.290 ms per 10,000 receipts). B is slower in 14 of 15 paired writes. The median of paired B/A write ratios is 113.96% (+13.96% overhead); individual execution median ratios show +11.49% to +34.29%.
- Storage: +0.26% (53,248 bytes / 52 KiB), consistent in all executions.

The pooled write ratio is not a stable estimate of every transaction's cost because absolute timings vary considerably between executions. No measurements were discarded.

## 5. Prediction and preliminary comparison

For comparison with the T-17 decision record, use the same aggregation method: **median of execution medians**. Pooled results above are an additional summary, not a replacement for this method.

| Metric (B relative to A = 100%) | T-16 prediction | T-17 preliminary | T-33 final |
|---|---:|---:|---:|
| Read time | 50% | 2.42% | 21.10% |
| Bulk write time | 120% | 118.25% | 120.87% |
| Storage | 105% | 100.31% | 100.26% |

T-33 execution-median medians: read A/B = 30.234/6.379 ms (4.74×); write A/B = 766.627/926.642 ms (+20.87%). T-17 corresponding medians: read 186.164/4.499 ms; write 70.445/83.303 ms; storage 16.1523/16.2031 MiB (see decision record).

The final read and storage results exceed the original prediction; the comparable write overhead is slightly above the predicted 20%. The covering index likely contributes to the improvement in Design A, but the schema, business rules and journal configuration also changed. The experiments do not isolate the effect of any single change.

## 6. Recommendation

**Benchmark result:** Design B reads faster in every paired run (4.79x pooled median: 30.5 ms to 6.4 ms), costs 6 to 14% more per bulk write and 0.26% more storage. On read speed alone, B wins.

**Individual recommendation (attribution clarified 31 December 2026):** Chanbopha favored Design B (stored stock). This is separate from the team's implementation decision.

**Team decision (14 December 2026): keep Design A, calculated stock.** Proposed by Roberto and adopted by the team. Reasons:

1. **One source of truth.** In A, stock is the sum of the ledger, so it cannot disagree with its history. In B, `stock_summary` is a second copy: any write that bypasses the trigger (a manual `UPDATE` or `DELETE`, a bulk load, a bug) leaves it wrong without an error (see the append-only limitation in section 7). For medicines, a wrong stock figure means shipping stock that does not exist or missing units in a recall.
2. **A is already fast enough.** With the T-31 covering index the shortage query takes about 30 ms (256 ms before the index), well below what a user notices, and the planner opens the list a few times a day. Saving 24 ms does not change any user's work.
3. **We optimised without duplicating data.** An index first, and denormalise only if that is not enough. B would be a second documented exception to 3NF next to `allocation`, with no real performance problem behind it.
4. **Reversible.** `stock_summary` is derived from the ledger, so B can be added later (setup in [benchmark_design_b.sql](../Implementation/benchmark_design_b.sql)) without losing data, for example if the volume grows or the list is queried far more often.

**Accepted cost:** reads stay about 5 times slower than B (still about 30 ms on the full dataset).

## 7. Limitations

- Execution 3 was slower for both designs; the cause was not measured. Bulk-write variability remains substantial.
- The write test covers receipts, not individual order latency, concurrent writers, sensor-trigger workloads or crash recovery.
- The all-held reservation case was fixed after these measurements (14 December); timings were not repeated. Query equivalence is not a proof of complete business correctness.
- The summary depends on the append-only movement convention; direct edits/deletes would require additional maintenance or prevention.
- One machine and one seeded full dataset were tested. T-34 concurrency results are separate evidence and do not compare A with B.
- T-33 is a benchmark, not a production schema migration. The team decision is recorded in the [decision record](../../decision-record.md).

## 8. Reproduction and evidence

From the repository root, using the existing full seed-42 raw CSV dataset (regenerate only if needed):

```powershell
uv run python ingest/ingest.py --rebuild --db benchmark_t33_source.db --rejects "docs/benchmarks/Evidence/benchmark_t33_rejects.csv" 2>&1 | Tee-Object -FilePath "docs/benchmarks/Evidence/benchmark_t33_ingest.txt"
uv run python -u docs/benchmarks/Implementation/benchmark_t33.py --rejects "docs/benchmarks/Evidence/benchmark_t33_rejects.csv" 2>&1 | Tee-Object -FilePath "docs/benchmarks/Evidence/benchmark_t33_receipt.txt"
```

These commands rebuild the named T-33 source database and overwrite the named evidence outputs. Use new receipt filenames for repeat executions to preserve existing evidence. Generated databases and WAL/SHM files remain local.

- Implementation: [runner](../Implementation/benchmark_t33.py), [Design B query](../Implementation/benchmark_t33_query_b.sql), [stock summary setup](../Implementation/benchmark_design_b.sql).
- Receipts: [execution 1](../Evidence/benchmark_t33_receipt.txt), [execution 2](../Evidence/benchmark_t33_receipt_run2.txt), [execution 3](../Evidence/benchmark_t33_receipt_run3.txt).
- Structured results: [execution 1](../Evidence/benchmark_t33_results.json), [execution 2](../Evidence/benchmark_t33_results_run2.json), [execution 3](../Evidence/benchmark_t33_results_run3.json).
- Other evidence: [ingestion](../Evidence/benchmark_t33_ingest.txt), [rejects](../Evidence/benchmark_t33_rejects.csv), [query plans](../Evidence/benchmark_t33_query_plans.txt), [shortages](../Evidence/benchmark_t33_shortages.csv).
- Previous work: [T-17 report](benchmark_report.md), [T-16 prediction](benchmark_baseline.md), [decision record](../../decision-record.md).
