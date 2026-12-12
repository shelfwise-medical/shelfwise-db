# T-17: ShelfWise Medical Benchmark Report

**Status:** Preliminary (before location-level quarantine.)

## 1. Measurement environment

| Parameter | Value |
|---|---|
| Operating system | Windows-11-10.0.26300-SP0 |
| Python | 3.14.10, MSC v.1944, 64-bit AMD64 |
| SQLite | 3.53.1 |
| Processor | Intel 64-bit  |
| Runs per design per execution | 5 |
| Write rows per run | 10,000 |
| Reference date | 2026-03-16 |
| Query fingerprints | `SHA256` |


Design A calculates stock from the movement ledger. Design B uses a trigger-maintained stock summary.

## 2. Methodology and correctness

The benchmark compares the same starting data using ledger aggregation (A) and a trigger-maintained summary (B). Each of the five executions includes five measured reads and five measured bulk writes per design, with alternating A/B order. The script excludes warm-up reads and writes, uses disposable database copies for writes, and includes transaction commit in write timing. Each write inserts 10,000 movements; foreign keys are enabled, journal mode is DELETE and synchronous is FULL for write tests. Storage is allocated database pages, with dbstat breakdown.

| Verification | Result |
|---|---|
| Stock groups (batch/location) | 1,547 in each design |
| Missing or unexpected stock records | 0 |
| Shortage query equivalence | PASS in all five executions; 11 rows each |
| Trigger tests | Initial stock, receipt, outgoing stock, duplicate replay and rollback: PASS |
| Movement count before/after trigger test | 117,993 / 117,993 |

## 3. Performance results

Each cell below is the median of five measured runs within one execution (ms). The first execution is not a warm-up: warm-ups are already excluded by the script.

| Execution | Read A | Read B | Write A | Write B |
|---|---:|---:|---:|---:|
| 1 | 198.699 | 4.620 | 70.445 | 87.661 |
| 2 | 185.204 | 4.358 | 67.458 | 83.303 |
| 3 | 186.164 | 4.499 | 71.087 | 82.511 |
| 4 | 200.469 | 5.140 | 70.895 | 86.626 |
| 5 | 175.715 | 4.417 | 62.652 | 80.724 |
| Median of execution medians | 186.164 | 4.499 | 70.445 | 83.303 |

### Minimum and maximum per execution (ms)

| Execution | Read A | Read B | Write A | Write B |
|---|---|---|---|---|
| 1 | 185.733–212.998 | 4.576–5.839 | 68.302–91.049 | 85.283–104.598 |
| 2 | 175.542–192.680 | 4.316–4.376 | 66.633–80.043 | 78.462–157.701 |
| 3 | 180.004–191.314 | 4.391–4.556 | 64.081–98.873 | 78.235–122.666 |
| 4 | 191.610–206.895 | 4.384–5.660 | 62.186–83.545 | 76.783–88.937 |
| 5 | 173.191–181.980 | 4.227–4.569 | 61.147–66.042 | 73.978–83.549 |

## 4. Prediction versus actual (T-16)

Design A is the 100% baseline. Overall timing ratios below use the median of the five execution medians, not a pooled median of all individual timings.

| Metric | Predicted B | Measured B | Change versus A |
|---|---:|---:|---:|
| Read time | 50% | 2.42% | -97.58% |
| Write time | 120% | 118.25% | +18.25% |
| Storage | 105% | 100.31% | +0.31% |

## 5. Storage

| Metric | Design A | Design B |
|---|---:|---:|
| Allocated bytes | 16,936,960 | 16,990,208 |
| Allocated MiB | 16.1523 | 16.2031 |

All five executions reported identical storage. Design B adds 52 KiB: 24 KiB for the summary, 24 KiB for its index and 4 KiB for schema storage.

## 6. Interpretation and recommendation

- Read performance: Design B is approximately 41.4 times as fast for the shortage query because stock is precomputed instead of aggregating the movement ledger on every read.
- Write performance: the additional median bulk-write time is 12.858 ms per 10,000 movements. The trigger introduces additional work, broadly consistent with the prediction. The 157.701 ms write in execution 2 is retained; its cause is unknown.
- Storage: overhead is much smaller than predicted because only one summary record per batch/location is maintained.
- Operational impact: bulk-write measurements do not establish single-sale latency or concurrent writer waiting time.

**Preliminary recommendation:** choose Design B for frequent inventory shortage queries, subject to final correctness and performance verification. Retain the movement ledger as the source of truth. Ensure movements are append-only or maintain the summary for any permitted updates/deletes.

## 7. Limitations and next steps

The benchmark predates location-level quarantine. Query equivalence does not prove that the final quarantine rules are correct. Update both queries to the agreed rules, test expired and quarantined stock explicitly, and rerun the benchmark on equivalent datasets. The first execution was transcribed from screenshots and lacks three individual read timings; its reported summary statistics are retained without inventing missing values. The other four executions contain complete individual timings. The folder reorganisation changes paths, not the measurement methodology.

## 8. Evidence and reproducibility

Run the following PowerShell commands from the repository root. These commands reproduce the preliminary benchmark using the reorganised folders. Use the same source revision and seed as the original experiment. The commands are reconstructed from the recorded workflow; they are not an exact terminal transcript.

**Warning:** Generation rebuilds `shelfwise.db`; database backups overwrite the benchmark copies, and `Tee-Object` overwrites existing evidence files. Preserve the original evidence before rerunning. The first execution was originally captured from screenshots.

### 8.1 Generate the full dataset

```powershell
uv run python generator/generate.py --full 2>&1 | Tee-Object -FilePath docs/benchmarks/Evidence/dataset_evidence.txt
```

### 8.2 Create Design A and Design B database copies

```powershell
uv run python -c "import sqlite3; src=sqlite3.connect('file:shelfwise.db?mode=ro', uri=True); a=sqlite3.connect('benchmark_a.db'); b=sqlite3.connect('benchmark_b.db'); src.backup(a); src.backup(b); a.close(); b.close(); src.close()"
```

### 8.3 Implement Design B

```powershell
uv run python -c "import sqlite3; from pathlib import Path; con=sqlite3.connect('file:benchmark_b.db?mode=rw', uri=True); con.executescript(Path('docs/benchmarks/Implementation/benchmark_design_b.sql').read_text(encoding='utf-8')); con.close()"
```

### 8.4 Verify stock equivalence

The Python command below reproduces the successful terminal comparison; the equivalent SQL is linked below.

```powershell
uv run python -c "import sqlite3; con=sqlite3.connect('file:benchmark_b.db?mode=ro', uri=True); con.execute('ATTACH DATABASE ? AS design_a', ('file:benchmark_a.db?mode=ro',)); a=con.execute('SELECT batch_id, location_id, SUM(qty) FROM design_a.stock_movement GROUP BY batch_id, location_id').fetchall(); b=con.execute('SELECT batch_id, location_id, on_hand_qty FROM stock_summary').fetchall(); print('Design A stock groups:',len(a)); print('Design B stock groups:',len(b)); print('Missing or incorrect:',len(set(a)-set(b))); print('Unexpected records:',len(set(b)-set(a))); print('Stock equivalence:',set(a)==set(b)); con.close()" | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_verification.txt
```

### 8.5 Test trigger behaviour

```powershell
uv run python docs/benchmarks/Implementation/benchmark_trigger_test.py 2>&1 | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_trigger_evidence.txt
```

### 8.6 Verify shortage query equivalence

```powershell
uv run python -c "import sqlite3; from pathlib import Path; a=sqlite3.connect('file:benchmark_a.db?mode=ro', uri=True); b=sqlite3.connect('file:benchmark_b.db?mode=ro', uri=True); p={'as_of_date':'2026-03-16'}; ra=a.execute(Path('queries/first-query.sql').read_text(encoding='utf-8'),p).fetchall(); rb=b.execute(Path('docs/benchmarks/Implementation/benchmark_query_b.sql').read_text(encoding='utf-8'),p).fetchall(); print('Design A shortage rows:',len(ra)); print('Design B shortage rows:',len(rb)); print('Missing or incorrect:',len(set(ra)-set(rb))); print('Unexpected records:',len(set(rb)-set(ra))); print('Query equivalence:',ra==rb); a.close(); b.close()" | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_query_evidence.txt
```

### 8.7 Run the five benchmark executions

Each execution includes five measured reads and five measured writes per design, excluding internal warm-ups.

```powershell
uv run python docs/benchmarks/Implementation/benchmark.py 2>&1 | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_1st_Run_results.txt
uv run python docs/benchmarks/Implementation/benchmark.py 2>&1 | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_2nd_Run_results.txt
uv run python docs/benchmarks/Implementation/benchmark.py 2>&1 | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_3rd_Run_results.txt
uv run python docs/benchmarks/Implementation/benchmark.py 2>&1 | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_4th_Run_results.txt
uv run python docs/benchmarks/Implementation/benchmark.py 2>&1 | Tee-Object -FilePath docs/benchmarks/Evidence/benchmark_5th_Run_results.txt
```

### 8.8 Evidence and implementation links

- [Benchmark plan](benchmark_plan.md)
- [T-16 numerical prediction](benchmark_baseline.md)
- [Benchmark script](../Implementation/benchmark.py)
- [Design B setup](../Implementation/benchmark_design_b.sql)
- [Design B query](../Implementation/benchmark_query_b.sql)
- [Stock verification SQL](../Implementation/benchmark_verify.sql)
- [Trigger test](../Implementation/benchmark_trigger_test.py)
- [benchmark_1st_Run_results.txt](../Evidence/benchmark_1st_Run_results.txt)
- [benchmark_2nd_Run_results.txt](../Evidence/benchmark_2nd_Run_results.txt)
- [benchmark_3rd_Run_results.txt](../Evidence/benchmark_3rd_Run_results.txt)
- [benchmark_4th_Run_results.txt](../Evidence/benchmark_4th_Run_results.txt)
- [benchmark_5th_Run_results.txt](../Evidence/benchmark_5th_Run_results.txt)
- [benchmark_query_evidence.txt](../Evidence/benchmark_query_evidence.txt)
- [benchmark_trigger_evidence.txt](../Evidence/benchmark_trigger_evidence.txt)
- [benchmark_verification.txt](../Evidence/benchmark_verification.txt)
- [dataset_evidence.txt](../Evidence/dataset_evidence.txt)
