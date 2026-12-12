# T-33  Final Benchmark Setup Commands

**Project:** ShelfWise Medical  
**Date:** 12 December 2026  
**Branch:** `chanbopha/benchmark-plan`    
**Environment:** Windows PowerShell, Python 3.14.10, SQLite 3.53.1

Run all commands from the `shelfwise-db` repository root. This document records the T-33 workflow; the preliminary T-17 files remain unchanged.


## 1. Check the existing full dataset

```powershell
Get-ChildItem data/raw
(Import-Csv data/raw/stock_movement.csv).Count
(Import-Csv data/raw/order_line.csv).Count
```

**Result:** 10 raw CSV files, 118,008 raw stock movements and 14,755 order lines. The existing full dataset was reused; the generator was not rerun.

## 2. Build the integrated source database

```powershell
uv run python ingest/ingest.py --rebuild --db benchmark_t33_source.db --rejects benchmark_t33_rejects.csv 2>&1 | Tee-Object -FilePath benchmark_t33_ingest.txt
```

**Purpose:** Build a separate database using `schema/schema.sql` and `integrity/cold-chain.sql`, including the final indexes, triggers and room-level quarantine rules. This does not rebuild `shelfwise.db` or the T-17 databases. It replaces the specified T-33 source database if it already exists.

The ingestion receipt and rejection CSV were then moved manually into `docs/benchmarks/Evidence/`. The source database stayed in the repository root.

```powershell
Get-Content "docs/benchmarks/Evidence/benchmark_t33_ingest.txt"
```

| Verification | Result |
|---|---:|
| Stock movements | 117,993 |
| Order lines | 14,755 |
| Sensor readings | 64,227 |
| Allocations | 865 |
| Open quarantine holds | 96 |
| Hold audit rows | 96 |
| Duplicate stock movements absorbed | 15 |
| Duplicate sensor readings absorbed | 321 |
| Rejected rows | 0 |
| Foreign key problems | 0 |

## 3. Initial benchmark attempt and correction

```powershell
uv run python -u docs/benchmarks/Implementation/benchmark_t33.py 2>&1 | Tee-Object -FilePath "docs/benchmarks/Evidence/benchmark_t33_receipt.txt"
```

**Result:** `FileNotFoundError`. The script expected the rejection CSV in the repository root, but it had been moved to `Evidence/`. The benchmark stopped during source validation; no measurement was completed by this attempt.

**Correction:** Pass the actual CSV location with `--rejects`. No Python code change or database rebuild was needed. For reproduction, skip the failed command above and use the corrected commands below.

## 4. Final benchmark: three successful executions

### Execution 1

```powershell
uv run python -u docs/benchmarks/Implementation/benchmark_t33.py --rejects "docs/benchmarks/Evidence/benchmark_t33_rejects.csv" 2>&1 | Tee-Object -FilePath "docs/benchmarks/Evidence/benchmark_t33_receipt.txt"
```

### Execution 2

```powershell
uv run python -u docs/benchmarks/Implementation/benchmark_t33.py --rejects "docs/benchmarks/Evidence/benchmark_t33_rejects.csv" 2>&1 | Tee-Object -FilePath "docs/benchmarks/Evidence/benchmark_t33_receipt_run2.txt"
```

### Execution 3

```powershell
uv run python -u docs/benchmarks/Implementation/benchmark_t33.py --rejects "docs/benchmarks/Evidence/benchmark_t33_rejects.csv" 2>&1 | Tee-Object -FilePath "docs/benchmarks/Evidence/benchmark_t33_receipt_run3.txt"
```

**Purpose:** Prepare Design A and B from the same source, verify correctness, measure reads and bulk writes, and compare storage. Each execution contains five interleaved measured runs per design, giving 15 read and 15 write measurements per design in total.

Both designs use WAL, `busy_timeout=5000`, `synchronous=FULL` and `BEGIN IMMEDIATE` for the write workload. Each measured bulk write inserts 10,000 receipts. All three executions reported `T-33 BENCHMARK COMPLETED`, identical 17 shortage rows and passing recorded correctness tests. The known T-29 limitation for fully held batches remains.

The additional executions investigate timing variability. All measurements were retained. Rerunning these commands with the same receipt filenames overwrites those receipts; use new filenames to preserve historical evidence.

## 5. Inspect generated files

```powershell
Get-ChildItem benchmark_t33_runs -Recurse | Select-Object FullName
Get-ChildItem benchmark_t33_runs -Recurse -File | Select-Object Name, Length
```

The second command avoids truncated long paths. Each successful execution creates its own timestamped output folder.

| Execution | Folder under `benchmark_t33_runs/` |
|---|---|
| 1 | `20261212_205833_083773` |
| 2 | `20261212_210719_063283` |
| 3 | `20261212_210824_858130` |

Each folder contains the experimental A/B databases, SQLite WAL/SHM sidecars where present, `benchmark_t33_results.json`, `query_plans.txt` and `shortages.csv`.

## 8. Copy evidence into the repository documentation

### Execution 1

```powershell
$run = "benchmark_t33_runs/20261212_205833_083773"
$evidence = "docs/benchmarks/Evidence"

Copy-Item "$run/benchmark_t33_results.json" "$evidence/benchmark_t33_results.json"
Copy-Item "$run/query_plans.txt" "$evidence/benchmark_t33_query_plans.txt"
Copy-Item "$run/shortages.csv" "$evidence/benchmark_t33_shortages.csv"
```

### Executions 2 and 3

```powershell
$evidence = "docs/benchmarks/Evidence"

Copy-Item "benchmark_t33_runs/20261212_210719_063283/benchmark_t33_results.json" "$evidence/benchmark_t33_results_run2.json"
Copy-Item "benchmark_t33_runs/20261212_210824_858130/benchmark_t33_results.json" "$evidence/benchmark_t33_results_run3.json"
```

**Purpose:** Preserve structured results for all three executions and the first execution's query plans and shortage output. Copying leaves the originals intact. For a future reproduction, use the new timestamped output folders and new evidence filenames rather than the historical ones above.

## 9. Final evidence and report

Evidence in `docs/benchmarks/Evidence/`:

- [Ingestion receipt](../Evidence/benchmark_t33_ingest.txt)
- [Rejected rows](../Evidence/benchmark_t33_rejects.csv)
- [Execution 1 receipt](../Evidence/benchmark_t33_receipt.txt)
- [Execution 2 receipt](../Evidence/benchmark_t33_receipt_run2.txt)
- [Execution 3 receipt](../Evidence/benchmark_t33_receipt_run3.txt)
- [Execution 1 JSON](../Evidence/benchmark_t33_results.json)
- [Execution 2 JSON](../Evidence/benchmark_t33_results_run2.json)
- [Execution 3 JSON](../Evidence/benchmark_t33_results_run3.json)
- [Query plans](../Evidence/benchmark_t33_query_plans.txt)
- [Shortage results](../Evidence/benchmark_t33_shortages.csv)

Final analysis: [benchmark_t33_report.md](benchmark_t33_report.md).

Generated `.db`, `.db-wal`, `.db-shm` files and the original `benchmark_t33_runs/` folder are local experimental artifacts, not submission evidence to commit. Do not manually remove WAL/SHM files while connections are active.

