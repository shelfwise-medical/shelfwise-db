# ShelfWise Datasette Interface

Back to the [README](../README.md) · Interface owner: Ian Okach

## Prerequisites

Run all commands from the repository root.

```powershell
uv sync
uv run python generator/generate.py
```

This rebuilds `shelfwise.db` from `schema/schema.sql` using the seeded small
dataset. The database file is generated locally and is not committed.

For a larger demo database, use:

```powershell
uv run python generator/generate.py --full
```

## Start Datasette

```powershell
uv run datasette shelfwise.db -m interface/metadata.yml --host 127.0.0.1 --port 8001
```

Open:

- `http://127.0.0.1:8001/` - Datasette database index
- `http://127.0.0.1:8001/shelfwise` - ShelfWise database
- `http://127.0.0.1:8001/shelfwise/product` - example table
- `http://127.0.0.1:8001/shelfwise/shortage_list?as_of_date=2026-03-16` - canned shortage query

The screenshot for the verified small-dataset result is at
[`evidence/T-18-shortage-list.png`](evidence/T-18-shortage-list.png).

Stop the server with `Ctrl+C`.

## Datasette startup test

Tested on 29 November 2026 with Python 3.14.8 and Datasette from the project
dependencies.

The generator completed successfully with the small dataset. Datasette returned
HTTP 200 for the root page, and JSON API requests successfully opened every table:

| Table | Access result |
|---|---|
| `product` | accessible |
| `supplier` | accessible |
| `location` | accessible |
| `batch` | accessible |
| `stock_movement` | accessible |
| `sensor_reading` | accessible |
| `customer` | accessible |
| `customer_order` | accessible |
| `order_line` | accessible |
| `allocation` | accessible |

The first Sprint 2 canned view is implemented in `metadata.yml` as
`shortage_list`. `views.md` remains the proposal and presentation index for
additional demo views.
