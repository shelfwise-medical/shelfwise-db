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
uv run datasette shelfwise.db --host 127.0.0.1 --port 8001
```

Open:

- `http://127.0.0.1:8001/` - Datasette database index
- `http://127.0.0.1:8001/shelfwise` - ShelfWise database
- `http://127.0.0.1:8001/shelfwise/product` - example table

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

No interface views are implemented at this stage. Sprint 2 will replace the
generic table pages with the agreed canned queries in `views.md`.
