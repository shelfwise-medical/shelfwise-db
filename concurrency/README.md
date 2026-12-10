# Concurrency (T-34)

**Owner:** Roberto Navia Guillen. **Issue:** [T-34 #67](https://github.com/shelfwise-medical/shelfwise-db/issues/67).

**Question:** the warehouse has several programs writing to one SQLite file at the same time: the cold-room sensors, receiving, and picking, while the planner reads the shortage list. How often do they get `database is locked`, does WAL or `busy_timeout` fix it, and is SQLite still the right engine or do we need PostgreSQL?

## Run it

```powershell
uv run python generator/generate.py
uv run python concurrency/test_concurrency.py
```

`--seconds N` sets the time per configuration (default 5; the evidence below uses 10), `--raw <folder>` points at another set of raw files (for example the full dataset). The test builds its own database in a temporary folder with `ingest/ingest.py --rebuild`; the repository's `shelfwise.db` is never touched, so Datasette can stay open.

## How the test works

Four separate operating-system processes start at the same moment and work as fast as they can (1 ms pause between operations) on one database file:

| Process | Does, again and again | Transaction |
|---|---|---|
| `sensor` | inserts a temperature reading for cold room 2 | one statement |
| `receiving` | inserts a `receipt` movement | one statement |
| `picker` | reads the stock of a batch in a room, and if there is stock inserts a `pick` of 1 | one transaction: read, then write (`BEGIN IMMEDIATE`) |
| `planner` | runs the first query ([queries/first-query.sql](../queries/first-query.sql)) | read only |

All triggers are installed, so every movement also runs the negative-stock and held-pick checks. Picks use batches in the normal zones only, so no quarantine hold is involved. Afterwards the test checks that every write reported as committed is really in the database (no write lost), that no stock is negative, that the quarantine holds are unchanged and that `PRAGMA integrity_check` is ok.

| Configuration | Journal | `busy_timeout` | Picker starts with |
|---|---|---|---|
| A | rollback (SQLite default) | 0 | `BEGIN IMMEDIATE` |
| B | rollback | 5000 ms | `BEGIN IMMEDIATE` |
| C | WAL | 0 | `BEGIN IMMEDIATE` |
| **D** | **WAL** | **5000 ms** | **`BEGIN IMMEDIATE`** (proposed) |
| E | WAL | 5000 ms | plain `BEGIN` (deferred) |

**This load is far above the real one** (numbers below): the test writes hundreds of rows per second, to find where locking starts.

## Evidence

Receipts: [small](evidence/concurrency-small-2026-12-10.txt) and [full](evidence/concurrency-full-2026-12-10.txt) (10 December 2026, SQLite 3.50.4, Python 3.14, Windows 11 laptop, 12 CPU threads, 10 s per configuration). Every number below is from those files.

**`database is locked` errors, all four processes together:**

| Configuration | Small: locked | Small: committed writes/s | Full: locked | Full: committed writes/s |
|---|---|---|---|---|
| A rollback, timeout 0 | 2,384 of 4,397 (54.2 %) | 126 | 6,503 of 6,540 (99.4 %) | 2 |
| B rollback, timeout 5000 ms | 0 of 1,017 | 86 | 0 of 134 | 12 |
| C WAL, timeout 0 | 7,626 of 14,546 (52.4 %) | 395 | 11,285 of 15,980 (70.6 %) | 467 |
| **D WAL, timeout 5000 ms** | **0 of 7,004** | **324** | **0 of 3,906** | **388** |
| E WAL, timeout 5000 ms, plain `BEGIN` | 729 of 6,237 (11.7 %), all in the picker | 289 | 1,232 of 4,963 (24.8 %), all in the picker | 371 |

**Full dataset, configuration D (proposed), per process:**

| Process | Attempts | Locked | Median ms | 95th percentile ms | Max ms |
|---|---|---|---|---|---|
| sensor | 1,313 | 0 | 1.1 | 32.1 | 544.0 |
| receiving | 953 | 0 | 1.2 | 32.6 | 1,731.3 |
| picker | 1,617 | 0 | 1.7 | 32.1 | 267.3 |
| planner (first query) | 23 | 0 | 438.4 | 468.8 | 469.7 |

In every configuration on both datasets, every committed row was found in the database, no stock was negative, the quarantine holds were unchanged (11 small, 96 full) and `integrity_check` was ok.

**Real demand for comparison:** the full dataset writes on average 1,588 movements per day; its busiest minute has 233 movements (about 4 per second); sensors add 1 reading per cold room every 5 minutes. Configuration D committed 388 writes per second, about 100 times the busiest minute.

## What the numbers say

1. **Without `busy_timeout`, between half and almost all writes fail** (A and C: 52 % to 99 %): SQLite allows one writer at a time, and a writer that finds the file busy gives up at once. Every application would need its own retry code, and a sensor reading that is not retried is lost.
2. **`busy_timeout` = 5000 ms removes every `database is locked`** (B and D): a writer that finds the file busy waits for its turn instead of failing. The cost is waiting time: in the worst case some writes wait more than one second under this extreme load.
3. **WAL lets readers and writers work at the same time, and this matters most on the full dataset.** With the rollback journal a reader blocks every writer: the planner's query takes about half a second on the full dataset, and during that time nobody can write. Result: 99.4 % of writes refused in A, and only 12 writes per second in B, with single writes waiting up to 7 s. With WAL the writers do not wait for the reader: 388 writes per second and 0 errors in D, and the planner never fails.
4. **A transaction that reads and then writes must start with `BEGIN IMMEDIATE`** (D compared with E). With plain `BEGIN` the picker starts as a reader, and when another process has written in the meantime SQLite cannot let it upgrade to a writer: it fails with `database is locked` at once, **even with `busy_timeout`**, because waiting would not help (its read is out of date). `BEGIN IMMEDIATE` takes the write lock before reading, so the stock it reads cannot change before it writes.
5. **No configuration lost or corrupted data.** In all five, every committed row was found, no stock went negative and `integrity_check` was ok: a `database is locked` is a refused write, not a damaged database. The danger is the refused write itself (a lost sensor reading or delivery), which D removes.

## Decision

**Keep SQLite** for the warehouse database, with `PRAGMA journal_mode = WAL`, `busy_timeout` = 5000 ms on every connection, and `BEGIN IMMEDIATE` for every transaction that reads and then writes (picking, allocation). PostgreSQL is not needed: under a write load about 100 times the busiest minute of the full dataset, configuration D had zero `database is locked` errors and kept the data consistent. PostgreSQL would become necessary for many warehouses writing to one central database, or for writers on several machines over a network, which the charter excludes (one warehouse, one machine). Recorded in the [decision record](../docs/decision-record.md).

**Limits of this test:** one Windows laptop with an SSD; four processes, not tens; seeded data; 10 s per configuration; timings vary between runs (a trial run with 3 s per configuration gave the same pattern: errors only in A, C and E, none in B and D, all data consistent). WAL needs the database on a local disk, not on a network share. Datasette only reads, so it does not compete for the write lock (on Windows its open file still stops `ingest.py --rebuild` from deleting the database; see the ingest README).
