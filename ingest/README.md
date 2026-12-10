# Ingestion: raw files into the database

Back to the [README](../README.md) Â· Owner: Roberto Navia Guillen Â· Backlog: T-07, T-08

The generator plays the role of the outside world: it writes what the warehouse receives as **raw CSV files** in `data/raw/` (one file per table, deliveries and sensor readings included, re-sent rows included). `ingest/ingest.py` loads those files into `shelfwise.db`. This is the "real-world data ingestion" must-have: reproducible, with bound parameters, and safe to run twice.

## Run it

From the repo root:

```bash
uv run python generator/generate.py          # writes data/raw/*.csv (and its own shelfwise.db)
uv run python ingest/ingest.py --rebuild     # fresh shelfwise.db from schema/schema.sql + integrity/cold-chain.sql, then load data/raw/
uv run python ingest/ingest.py               # load again: every row is absorbed, nothing changes
uv run python ingest/check.py                # the evidence below (add --full for the full dataset)
```

**Build order (T-28).** `--rebuild` runs the files in `BUILD_FILES` before loading any row: `schema/schema.sql` (tables, indexes, the T-10 negative-stock and T-11 order-status triggers), then `integrity/cold-chain.sql` (excursion, hold audit, authorised close and held-pick triggers). Each trigger is defined in exactly one of these files. Because the triggers exist before the load, the sensor file opens the quarantine holds while it loads; the stock file loads first, so every hold sees its stock. At the end the script prints a `Cold chain:` line with the number of holds and hold audit rows.

Options: `--raw <folder>` reads another folder, `--db <file>` writes another database file.

## How it works

| Rule | Why |
|---|---|
| Every value is a **bound parameter** (`:name` placeholders, values in a dict) | A value from a file is never pasted into SQL text, so it cannot change the statement (SQL injection) |
| Every `INSERT` is an **`UPSERT` on the natural key** | Loading the same file twice, or a file with re-sent rows, never stores a row twice |
| Stock movements and sensor readings: **`ON CONFLICT DO NOTHING`** (keys `source_ref` and `(location_id, ts)`) | They are facts and the audit trail is append-only: a re-sent delivery is absorbed, never overwritten |
| Master data (names, expiry dates, order quantities): **`DO UPDATE ... WHERE` a value changed** | A corrected file updates the row; an unchanged file reports 0 updates |
| `batch.status` and the order status columns are **set only on the first insert**, never overwritten by a re-load | They belong to the warehouse workflow and its triggers: a re-load must not undo a destruction or move an order back to `created`. Quarantine is a `quarantine_hold` row written by the excursion trigger (schema v2), not a raw file |
| Parents before children, `PRAGMA foreign_keys = ON` | A movement for a batch that does not exist is refused |
| **One transaction per file**; a bad row is **skipped and reported** with its file and line | One broken line does not stop the whole load (start of must-have 7, reliability) |
| The CSV header must match the expected columns | A file in the wrong format stops the load with a clear message instead of loading wrong columns |

The output table per run: rows **read** from the file, **inserted**, **updated**, **absorbed** (already there, unchanged) and **rejected**, plus the row count of the table afterwards.

## Evidence (3 December 2026, seed 42)

| Check | Small | Full |
|---|---|---|
| Generator run twice: raw files byte-identical (SHA-256 of every file) | identical | identical |
| First load: rows stored | 1,002 movements, 288 readings (1 + 1 re-sent rows absorbed) | 117,993 movements, 64,227 readings (15 + 321 absorbed) |
| **Second load: inserted / updated / rejected** | **0 / 0 / 0**, same row counts | **0 / 0 / 0**, same row counts |
| Ingested database = generator's database, every table (`EXCEPT` both ways) | equal | equal |
| Damaged copy: 1 changed quantity, 1 non-number, 1 unknown batch, 1 re-sent movement | 1 updated, 2 rejected with line numbers, 1 absorbed | same |

Receipts: [seed42-small-2026-12-03.txt](evidence/seed42-small-2026-12-03.txt) Â· [seed42-full-2026-12-03.txt](evidence/seed42-full-2026-12-03.txt). The full check (two generator runs, two loads, comparison) takes about 20 seconds.

## Evidence (10 December 2026, T-28: integrated build, seed 42)

`ingest/check.py` now also checks the cold chain on the normal `--rebuild` path (section 3b of the receipt).

| Check | Small | Full |
|---|---|---|
| Triggers installed by `--rebuild` | schema (2) + cold chain (5) | same |
| Rejected rows, first / second load | 0 / 0 | 0 / 0 |
| Open quarantine holds, each with exactly one opening audit row | 11 | 96 |
| Second load leaves the holds unchanged | yes | yes |
| Source tables equal to the generator's database (`EXCEPT` both ways) | equal | equal |
| First query, insulin (product 1) | short by 40 | short by 40 |
| `PRAGMA integrity_check` | ok | ok |

First query with the holds in place (`as_of_date` 2026-03-16), as `(product_id, shortage_qty)`:

- Small: without holds `(2, 32), (7, 50), (8, 20)`; with holds `(1, 40), (2, 207), (3, 12), (5, 20), (6, 21), (7, 50), (8, 20)`.
- Full: the 11 planted shortages stay; with holds products 1, 12, 15, 30, 45 and 49 become short and 16 and 37 get larger.

These are the answer keys of the integrated build. Measurements taken before 10 December (benchmark, index timings) used the build without holds.

Receipts: [seed42-small-2026-12-10-t28.txt](evidence/seed42-small-2026-12-10-t28.txt) and [seed42-full-2026-12-10-t28.txt](evidence/seed42-full-2026-12-10-t28.txt). The full check takes about 90 seconds.

## Next (T-09 and Sprint 3)

- **Schema v2 (Erick, T-05): done in T-09.** The cancellation columns of `customer_order` are in the raw file and in `TABLES`; `staff` row 0 comes from the schema, and `stock_movement.created_by` takes its default 0 (system/import). Evidence: [seed42-small-2026-12-03-v2.txt](evidence/seed42-small-2026-12-03-v2.txt) Â· [seed42-full-2026-12-03-v2.txt](evidence/seed42-full-2026-12-03-v2.txt).
- **Triggers (T-10 to T-13): done in T-28.** All triggers are installed by `--rebuild` (see build order above). The movements file is in time order, so the negative-stock trigger sees every receipt before the picks of that batch.
- **Sprint 3, reliability:** write the rejected rows to a file, and test a missing file and a cut-off last line.

## Independent verification (10 December 2026)

Leviscus independently reproduced the small and full integrated builds on a separate workstation. All seven cold-chain checks passed on each dataset, and the Datasette shortage list matched the seven expected small-dataset results.

- [Independent T-28 verification record](evidence/T-28-independent-review-2026-12-10.md)
- [Integrated Datasette screenshot](../interface/evidence/T-28-integrated-shortage-list-2026-12-10.png)

The review records the remaining verification limitations and T-29 dependency.
