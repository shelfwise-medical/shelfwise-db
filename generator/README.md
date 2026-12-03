# Data generator: design

Back to the [README](../README.md) · Owner: Roberto Navia Guillen · [My instructions](../team/roberto.md)

The generator builds `shelfwise.db` from `schema/schema.sql` and fills it with a **reproducible** dataset (`random.seed(42)`: the same data on every machine).

## Run it

From the repo root:

```bash
uv run python generator/generate.py          # small test dataset (about 1 second)
uv run python generator/generate.py --full   # full dataset (about 3 seconds, ~14 MB)
```

It also writes the same dataset as **raw CSV files** in `data/raw/` (one per table, git-ignored), which [`ingest/ingest.py`](../ingest/README.md) loads; the same seed gives byte-identical files (T-07). It prints the rows per table, the expected result of every planted case, and three checks: no batch has negative stock, inserting the movements in time order never goes below zero, and the products that are short in an independent SQL query are exactly the planted ones. Sample output of the small dataset: [sample-output-small.txt](sample-output-small.txt). (On Windows, add `PYTHONIOENCODING=utf-8` in front if the `°C` in the output gives an encoding error.)

The data has to be **interesting**: if every product had enough stock, nothing expired and no fridge ever failed, the first query would return nothing and the triggers would never fire. So the shortages, expiring batches and the excursion below are planted on purpose, and each one is something a teammate's work must find.

## Time window

One quarter: **1 January to 31 March 2026**. "Today" for queries about expiry and outstanding orders is **Monday 16 March 2026, 08:00**, the morning after the story's incident.

### Verification history

| Date | Version | Who | Evidence |
|---|---|---|---|
| 30 Nov 2026 | v1 | Leviscus (independent rerun) | [seed42-small-2026-11-30.txt](evidence/seed42-small-2026-11-30.txt): 174 order lines, 6 allocations, shortages 58 / 50 / 34, check PASS |
| 2 Dec 2026 | **v1.1** | Roberto (fresh clone, small run twice with identical output, full run) | [seed42-small-2026-12-02.txt](evidence/seed42-small-2026-12-02.txt), [seed42-full-2026-12-02.txt](evidence/seed42-full-2026-12-02.txt) |
| 3 Dec 2026 | **v1.2** | Roberto: same data as v1.1, plus the raw CSV files; two runs give byte-identical files (small and full) | [ingest/evidence/](../ingest/evidence/) |
| 3 Dec 2026 | **v1.3** | Roberto: runs on **schema v2** (Erick, PR #39). Every INSERT names its columns; cancelled orders get `cancelled_at` (one day after `created_at`), `cancelled_by = 0` and a reason. Only `customer_order.csv` changes, every other raw file is byte-identical to v1.2; all checks PASS, same answer keys | [seed42-small-2026-12-03-v2.txt](evidence/seed42-small-2026-12-03-v2.txt), [seed42-full-2026-12-03-v2.txt](evidence/seed42-full-2026-12-03-v2.txt) |

**v1.1 changes the numbers on purpose.** It follows the rules agreed after the Sprint 1 review (Smit and Anshpreet, decisions A and B in [docs/meetings/2026-11-30.md](../docs/meetings/2026-11-30.md)):

- **Picking (decision A):** only `allocated` orders reserve stock. For `picked` and `packed` orders the generator now writes the pick movements (`kind = 'pick'`, `source_ref = OPK-<order>-<batch>-<location>`), so their stock is already deducted and must not be subtracted again.
- **Expiry (decision B):** a batch is eligible only if `expiry_date > '2026-03-16'` (expiring on the reference date counts as expired). No batch expires exactly on 16 March, so this changes no planted result.
- **New check:** inserting the movements in time order never pushes a batch/location below zero, so a negative-stock trigger (Anshpreet) will not reject the generated data.

## Volumes

Measured with seed 42, v1.1 (2 December 2026):

| Table | Small (default) | Full (`--full`) |
|---|---|---|
| `product` | 20 | 200 (one third cold chain) |
| `supplier` | 3 | 15 |
| `location` | 4 (zones A to C + cold room 2) | 8 (zones A to E, cold rooms 1 to 3) |
| `batch` | 50 | 1,500 |
| `stock_movement` | 1,002 (incl. 2 order picks) | **117,993** (incl. 593 order picks) |
| `customer` | 10 | 120 (pharmacies, clinics, practices, hospitals) |
| `customer_order` | 50 | 3,000 |
| `order_line` | 170 | **14,755** |
| `allocation` | 4 | 865 |
| `sensor_reading` | 288 (cold room 2, 14 March only) | 64,227 (every 5 minutes, 3 cold rooms, 1 January to 16 March) |

## The planted cases

Each case has an owner who must be able to find it with their work.

| # | Case | How it is generated | Who must find it |
|---|---|---|---|
| 1 | **Shortages** | About 5% of products get less stock than their outstanding orders need (2 small, 10 full; 1 and 3 of them cold chain). v1.1 small: product 2 short by 32, product 8 short by 20 | Smit: the first query lists exactly these products and the missing quantity |
| 2 | **Hidden shortage** | A product with enough stock **on the shelf** (280 units) that is still short by **50** once the expired batch and an allocation are subtracted | Smit: proves the query uses *safe available stock*, not shelf stock |
| 3 | **Expired with stock left** | Batches that expired before 16 March but still have stock: **4** small, **21** full | Smit (excluded from available stock), Anshpreet (never allocated) |
| 4 | **Expiring soon** | Batches that expire within 30 days after 16 March: **4** small, **30** full | Anshpreet: FEFO (first expiring, first out) allocates these first |
| 5 | **The cold-room excursion** | Cold room 2, **Saturday 14 March 2026, 02:00 to 08:00**: readings rise from 5 °C to a peak of **14 °C**, then return to normal. All other readings stay between 3 and 7 °C | Chengpu: the trigger quarantines every batch in cold room 2 |
| 6 | **The Monday insulin order** | Monday 16 March: a clinic orders 40 packs of insulin, and the only insulin batch is in cold room 2 | Chengpu and Anshpreet: the database must refuse to allocate or pick it |
| 7 | **Replayed movements** | ~1% of deliveries are sent twice with the same `source_ref` (as after a network retry) | Anshpreet: `UPSERT` absorbs them, so stock is not counted twice |
| 8 | **Replayed sensor readings** | Some readings re-sent with the same `(location_id, ts)` | Chengpu: no duplicate readings |

## Rules the generator follows

- Only the seed decides the data: no `datetime.now()`, no unseeded randomness.
- `executemany` with `?` parameters (never string formatting), one transaction per table.
- The script prints the row count of every table and the number of rows per planted case, so anyone can check the data in one look.
- The output database is never committed (`*.db` is in `.gitignore`); only the script is.

## Assumptions (v1.1)

- **The generator does not apply the quarantine.** All batches are `released` and there are no `quarantine_hold` rows; opening a hold for each cold room 2 batch is the job of Chengpu's excursion trigger (schema v2: a hold per batch and room, not a batch status). The script prints how many batches must be quarantined (11 small, 96 full) and that the insulin becomes short only after the quarantine.
- **Quarantine granularity example (for Erick and Chengpu):** in the full dataset, **3** cold room 2 batches also have stock in another cold room after a transfer. Batch-wide quarantine would block those units too; location-level quarantine would not. The small dataset has only one cold room, so it has no such case.
- **Picks of picked/packed orders are linked to their order** through `source_ref` (`OPK-...`). The other picks (`PCK-...`) stand for shipped orders and are not linked yet.
- **Replays stay in the raw files** (`stock_movement.csv`, `sensor_reading.csv`); `ingest/ingest.py` absorbs them with `ON CONFLICT ... DO NOTHING`. The generator's own database loads them the same way, so both databases are equal (checked in `ingest/check.py`).
- Random open orders never ask for more than the free stock, so **only the planted products are short**. The script checks this in SQL.

## Answered by schema v1

1. Erick: `stock_movement.source_ref` is `UNIQUE`, and the location is on the movement, so the batches in cold room 2 are found from their movements. A transfer between rooms is two rows.
2. `sensor_reading` has the primary key `(location_id, ts)`, so replayed readings are absorbed.

## Still open

1. Chengpu: is one reading above 8 °C already an excursion, or only after a minimum duration? The planted excursion lasts 6 hours (47 readings above 8 °C), so both definitions catch it.
2. ~~Smit: is "today" fixed?~~ Answered: `:as_of_date` parameter with `2026-03-16` as the default (PR #22).
