# ER diagram: schema v2 (final)

Back to the [README](../README.md) · Source of truth: [`schema.sql`](schema.sql) · Design notes and 3NF: [`notes.md`](notes.md) · Cold-chain triggers: [`integrity/cold-chain.sql`](../integrity/cold-chain.sql)

Owner: Erick Liebisch · Backlog: T-39

GitHub draws this diagram automatically. Notation: `||--o{` = one to many (exactly one on the left, zero or more on the right); `|o--o{` = the left side is optional (the FK column may be NULL). **A line is a foreign key.** Tables without lines are looked up by a trigger, not referenced by a column (see below).

```mermaid
erDiagram
    product        ||--o{ batch           : "is delivered as"
    supplier       ||--o{ batch           : "delivers"
    batch          ||--o{ stock_movement  : "moves as"
    location       ||--o{ stock_movement  : "is where"
    staff          ||--o{ stock_movement  : "books"
    location       ||--o{ sensor_reading  : "is measured by"
    batch          ||--o{ quarantine_hold : "is held as"
    location       ||--o{ quarantine_hold : "is where held"
    staff          ||--o{ quarantine_hold : "opens"
    staff          |o--o{ quarantine_hold : "closes"
    customer       ||--o{ customer_order  : "places"
    staff          |o--o{ customer_order  : "cancels"
    customer_order ||--o{ order_line      : "contains"
    product        ||--o{ order_line      : "is ordered in"
    order_line     ||--o{ allocation      : "is served by"
    batch          ||--o{ allocation      : "is reserved in"
    staff          ||--o{ audit_log       : "acts in"

    staff {
        INTEGER staff_id PK "0 = Sensor system"
        TEXT    name UK
        TEXT    role "planner, quality, receiving, picker, system"
    }
    product {
        INTEGER product_id PK
        TEXT    name UK
        INTEGER cold_chain "0 or 1"
        REAL    min_temp_c "below max_temp_c"
        REAL    max_temp_c
    }
    supplier {
        INTEGER supplier_id PK
        TEXT    name UK
    }
    location {
        INTEGER location_id PK
        TEXT    name UK
        INTEGER is_cold_room "0 or 1"
    }
    batch {
        INTEGER batch_id PK
        INTEGER product_id FK
        INTEGER supplier_id FK
        TEXT    lot_no "unique per product"
        TEXT    expiry_date "YYYY-MM-DD"
        TEXT    status "released, destroyed"
    }
    stock_movement {
        INTEGER movement_id PK
        INTEGER batch_id FK
        INTEGER location_id FK
        INTEGER qty "+ in, - out, never 0"
        TEXT    kind "receipt, pick, transfer, adjustment, destruction"
        TEXT    ts "YYYY-MM-DDTHH:MM:SS"
        TEXT    source_ref UK "natural key"
        INTEGER created_by FK "default 0"
    }
    sensor_reading {
        INTEGER location_id PK, FK
        TEXT    ts PK
        REAL    temp_c
    }
    quarantine_hold {
        INTEGER hold_id PK
        INTEGER batch_id FK
        INTEGER location_id FK
        TEXT    from_ts
        TEXT    to_ts "NULL = still open"
        TEXT    reason
        INTEGER opened_by FK "default 0"
        INTEGER closed_by FK "quality only"
        TEXT    outcome "released, destroyed"
    }
    customer {
        INTEGER customer_id PK
        TEXT    name UK
    }
    customer_order {
        INTEGER order_id PK
        INTEGER customer_id FK
        TEXT    status "created to shipped, or cancelled"
        TEXT    created_at
        TEXT    status_changed_at
        TEXT    cancelled_at "set exactly when cancelled"
        INTEGER cancelled_by FK
        TEXT    cancel_reason
    }
    order_line {
        INTEGER order_id PK, FK
        INTEGER product_id PK, FK
        INTEGER qty "> 0"
    }
    allocation {
        INTEGER order_id PK, FK
        INTEGER product_id PK, FK
        INTEGER batch_id PK, FK
        INTEGER qty "> 0"
    }
    order_status_transition {
        TEXT from_status PK
        TEXT to_status PK
    }
    audit_log {
        INTEGER audit_id PK
        TEXT    table_name "batch, quarantine_hold, customer_order"
        INTEGER record_id "row in table_name"
        TEXT    old_value
        TEXT    new_value
        INTEGER actor_id FK
        TEXT    change_ts
        TEXT    reason
    }
```

## The two m:n relationships

| Between | Bridge table | Why |
|---|---|---|
| `customer_order` and `product` | `order_line` | An order contains many products, and a product appears in many orders |
| `order_line` and `batch` | `allocation` | One order line can be served from several batches (FEFO), and one batch serves many order lines. The batch must be of the line's product: `(batch_id, product_id)` is a second composite foreign key, to `batch` (T-39 review). |

## Tables that are linked by triggers, not by foreign keys

| Table | Why no line | Who uses it |
|---|---|---|
| `order_status_transition` | No column anywhere stores a reference to it. It is a rule sheet: the 8 allowed `(from_status, to_status)` steps. | `trg_order_status_transition` (in `schema.sql`) looks up `(OLD.status, NEW.status)` on every status change of `customer_order` and rejects pairs that are not listed. |
| `audit_log.record_id` | It points to a row in one of three tables, chosen by `table_name`. A foreign key can only point to one table, so this is a documented reference, not a constraint. | Written by triggers: `trg_hold_open_audit` and `trg_hold_close_audit` (in `integrity/cold-chain.sql`). This is the intended use, **not enforced**: the schema does not stop a manual `INSERT`, `UPDATE` or `DELETE` on `audit_log`. |

## Triggers on the model

| Trigger | Table | Rule | File |
|---|---|---|---|
| `trg_no_negative_stock` | `stock_movement` | A movement may not make the stock of a batch in a location negative (re-sent `source_ref` is skipped) | `schema.sql` (T-10, T-27) |
| `trg_order_status_transition` | `customer_order` | Only the steps in `order_status_transition` | `schema.sql` (T-11) |
| `trg_sensor_excursion` | `sensor_reading` → `quarantine_hold` | 7 readings out of range in 30 minutes open one hold per batch with stock in that room, `opened_by = 0` | `integrity/cold-chain.sql` (T-12, decision D) |
| `trg_hold_authorized_close` | `quarantine_hold` | Only `quality` staff close a hold, with a new reason; `destroyed` only after the destruction movements | `integrity/cold-chain.sql` (decision D) |
| `trg_hold_open_audit`, `trg_hold_close_audit` | `quarantine_hold` → `audit_log` | One audit row when a hold opens and one when it closes | `integrity/cold-chain.sql` (T-13) |
| `trg_no_held_pick` | `stock_movement` | No pick from stock under an open hold | `integrity/cold-chain.sql` (decision C) |

## Stored or calculated stock

Stock is **calculated** (`SUM(stock_movement.qty)` per batch and location); there is no stored stock table in the schema. Chanbopha's benchmark (T-33) measures both designs. **The final decision waits for her final T-33 results** in [`docs/benchmarks/`](../docs/benchmarks/); this section will be updated then.
