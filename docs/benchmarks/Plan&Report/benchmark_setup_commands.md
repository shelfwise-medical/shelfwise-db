# T-17: Benchmark Setup Commands

**Project:** ShelfWise Medical  
**Scope:** Preliminary benchmark before location-level quarantine.

This document records the setup and inspection commands for which no separate evidence text file was saved. Commands are reconstructed from the terminal screenshots and adjusted to the current folder structure. They are not an exact shell history. Run from the repository root in PowerShell.

## 1. Create Design A

**Purpose:** Copy the generated full dataset without modifying the original database. Design A uses the existing movement ledger and calculates stock at query time.

```powershell
uv run python -c "import sqlite3; src=sqlite3.connect('file:shelfwise.db?mode=ro', uri=True); dst=sqlite3.connect('benchmark_a.db'); src.backup(dst); dst.close(); src.close(); print('Design A created')"
```

**Output:** `benchmark_a.db` (repository root).

## 2. Verify Design A

```powershell
uv run python -c "import sqlite3; con=sqlite3.connect('file:benchmark_a.db?mode=ro', uri=True); print('Stock movements:', con.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]); print('Order lines:', con.execute('SELECT COUNT(*) FROM order_line').fetchone()[0]); print('Integrity:', con.execute('PRAGMA integrity_check').fetchone()[0]); con.close()"
```

Recorded terminal output:

```text
Stock movements: 117993
Order lines: 14755
Integrity: ok
```

## 3. Create Design B

**Purpose:** Create a second copy from the same source dataset before adding the summary table and trigger.

```powershell
uv run python -c "import sqlite3; src=sqlite3.connect('file:shelfwise.db?mode=ro', uri=True); dst=sqlite3.connect('benchmark_b.db'); src.backup(dst); dst.close(); src.close(); print('Design B created')"
```

**Output:** `benchmark_b.db` (repository root).

## 4. Verify Design B before implementation

```powershell
uv run python -c "import sqlite3; con=sqlite3.connect('file:benchmark_b.db?mode=ro', uri=True); print('Stock movements:', con.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]); print('Order lines:', con.execute('SELECT COUNT(*) FROM order_line').fetchone()[0]); print('Integrity:', con.execute('PRAGMA integrity_check').fetchone()[0]); con.close()"
```

Recorded terminal output:

```text
Stock movements: 117993
Order lines: 14755
Integrity: ok
```

Matching counts and integrity checks are preliminary checks, not proof of complete data equivalence.

## 5. Implement Design B

**Purpose:** Create `stock_summary`, initialize it from existing movements grouped by batch and location, and install the insert trigger.

```powershell
uv run python -c "import sqlite3; from pathlib import Path; con=sqlite3.connect('file:benchmark_b.db?mode=rw', uri=True); con.executescript(Path('docs/benchmarks/Implementation/benchmark_design_b.sql').read_text(encoding='utf-8')); con.close(); print('Design B implemented successfully')"
```

Recorded terminal output:

```text
Design B implemented successfully
```

Implementation: [benchmark_design_b.sql](../Implementation/benchmark_design_b.sql).

## 6. Verify Design B after implementation

```powershell
uv run python -c "import sqlite3; con=sqlite3.connect('file:benchmark_b.db?mode=ro', uri=True); print('Movement rows:', con.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]); print('Summary rows:', con.execute('SELECT COUNT(*) FROM stock_summary').fetchone()[0]); print('Integrity:', con.execute('PRAGMA integrity_check').fetchone()[0]); con.close()"
```

Recorded terminal output:

```text
Movement rows: 117993
Summary rows: 1547
Integrity: ok
```

## 7. Inspect the movement schema

**Purpose:** Identify required columns and constraints before preparing the trigger test and write benchmark. The following read-only command reconstructs the schema inspection shown in the terminal.

```powershell
uv run python -c "import sqlite3; con=sqlite3.connect('file:benchmark_b.db?mode=ro', uri=True); print(con.execute('SELECT sql FROM sqlite_schema WHERE name = ?', ('stock_movement',)).fetchone()[0]); con.close()"
```

The inspected schema includes `movement_id`, `batch_id`, `location_id`, `qty`, `kind`, `ts`, `source_ref` and `created_by`. The unique `source_ref` supports duplicate detection; `qty` must be nonzero and the table is STRICT.

## 8. Related saved evidence

The remaining commands and their evidence are already documented in [benchmark_report.md](benchmark_report.md), Section 8. See also:

- [Dataset evidence](../Evidence/dataset_evidence.txt)
- [Stock equivalence](../Evidence/benchmark_verification.txt)
- [Trigger tests](../Evidence/benchmark_trigger_evidence.txt)
- [Query equivalence](../Evidence/benchmark_query_evidence.txt)

## Reproduction precautions

- Use the original full dataset revision and seed for comparable results.
- Back up existing benchmark databases before recreating them; the backup commands overwrite their contents.
- Apply the Design B SQL only to a fresh Design B copy, not Design A or the original database. The setup SQL is not idempotent.
- These commands document completed work; there is no need to rerun them just to create this document.
- The outputs above are transcribed from screenshots, not newly executed or independently verified measurements.
