# Demonstration Views

Back to the [README](../README.md) · [Datasette setup](README.md)

The company and incident are fictional. The dashboard overview and its
cold-chain incident section are implemented; the remaining workflows below are
demonstration sketches unless explicitly noted.

## Dashboard landing page (implemented)

The `/shelfwise` database page leads with refrigerator sensor evidence and
affected room-level holds. Cold-room and product selectors are populated from
the database; readings are compared with the selected product's temperature
limits. The batch table shows open or historical holds, current room stock and
expiry. The view uses `cold_room_temperature_log` and
`cold_room_affected_batches`.

The **Start Fair Mode** control switches to the five-act, 17-step presentation
flow and its explicitly illustrative playbook timeline. The step links open
the same Datasette forms and read screens used by the playbook; the operational
dashboard remains available from the mode control.

The shortage section below it retains the `shortage_list` reference-date
parameter, KPIs, charts, action table and CSV export. The incident section
reports sensor and hold records; it does not activate quarantine itself.
Incident progress is derived from sensor readings, room-window hold records
and their opening/closing audit events. It distinguishes the first unsafe
sample from confirmation after seven consecutive five-minute samples. Hold
counts are scoped to the selected room and time window because the schema has
no shared incident identifier.

The dashboard links to the T-40 canned queries for UC1, UC3, UC4, UC6 and UC7;
the interface-specific timeline and hold-history queries remain dedicated to
the dashboard display.

## T-40 charter queries (implemented)

The interface exposes the verified query bundle from
[`queries/queries.sql`](../queries/queries.sql) as parameterized Datasette
canned queries:

| Use case | Datasette query | Parameters |
|---|---|---|
| UC1: safe-stock shortage list | `shortage_list` | `as_of_date` |
| UC3: batches in an excursion window | `UC3_excursion_batches` | `location_id`, `from_ts`, `to_ts` |
| UC4: recall trace | `UC4_recall_trace` | `batch_id` |
| UC6: open quarantine queue | `UC6_quarantine_queue` | none |
| UC7: stock by location | `UC7_stock_by_location` | `product_id` |

These queries use bound parameters and match the corresponding T-40 query
definitions. UC1 is also the single shortage data source used by the dashboard.

## 1. Leviscus: shortage control

**Story role:** inventory planner

Show products that cannot cover outstanding created orders after eligible stock
and active allocations are considered.

- Source: `shortage_list`
- Reference date: `2026-03-16`
- Main columns: product, eligible stock, allocated stock, safe available stock,
  outstanding demand, shortage
- Sort: largest shortage first
- Highlight: cold-chain products and planted hidden shortages

This is the primary management view and the main answer to the first-query
question.

## 2. Roberto: quarantined batches

**Story role:** quality manager

Show batches blocked in a specific location, with their product, lot, expiry
date, hold status and current room stock.

- Source: `batch`, `stock_movement`, `product` and `quarantine_hold`
- Main filter: open `quarantine_hold` records (`to_ts IS NULL`)
- Supporting filter: `quarantine_hold.location_id`, especially cold room 2
- Main columns: lot number, product, expiry date, status, stock on hand
- Demo highlight: the 11 batches that were in cold room 2 when the excursion
  began

## 3. Anshpreet: FEFO pick list

**Story role:** warehouse picker

Show the oldest safe batches available for an order and exclude expired,
destroyed and quarantined stock.

- Source: `batch`, `stock_movement`, `location`, `allocation`
- Main filter: released and unexpired batches
- Sort: earliest expiry date, then batch ID
- Main columns: order, product, batch, lot, location, expiry date, quantity
- Highlight: the insulin order and why it must not use the cold-room 2 batch

This view depends on Sprint 2 FEFO and allocation rules.

## 4. Incident: cold room 2 temperature timeline (implemented)

**Story role:** Roberto, quality manager

Compare cold room 2 readings with the selected product's temperature limits
for a chosen time window, then trace room-level holds that overlap it.

- Source: `cold_room_temperature_log` and `cold_room_affected_batches`
- Filters: cold room, cold-chain product, start and end timestamps
- Main columns: timestamp, temperature, product limits, lot, hold status and
  current stock
- Highlight: 14.0 °C peak, 47 readings above the selected 8 °C limit, and 11
  open holds blocking 1,147 units
- Interpretation: seven consecutive five-minute out-of-range samples confirm
  the excursion; an individual threshold crossing does not create a hold

## 5. Customer: order fulfilment status

**Story role:** customer service and operations

Show outstanding orders and whether line quantities are covered by allocations
or remain at risk.

- Source: `customer_order`, `customer`, `order_line`, `allocation`
- Filters: statuses `created`, `allocated`, `picked` and `packed`
- Main columns: order, customer, status, product, requested quantity,
  allocated quantity, remaining quantity
- Highlight: created insulin order 50 and shortage, followed by lifecycle
  restrictions

## Demo outline v0

Target duration: approximately 12-15 minutes.

1. **The warehouse problem - 1 minute**
   - Introduce the fictional ShelfWise incident and the roles: Leviscus
     (inventory planner), Roberto (quality manager), Erick (receiving clerk)
     and Anshpreet (warehouse picker).
2. **Shortage control - 3 minutes**
   - Open Leviscus's shortage view and explain safe available stock.
   - Show how allocations, expiry and quarantine remove stock from the answer.
3. **Cold-room incident - 3 minutes**
   - Replay cold room 2 on 14 March.
   - Show the 14.0 °C peak, product-specific limit and affected-batch holds.
4. **Quarantine and shipping risk - 2 minutes**
   - Open Roberto's batch view.
   - Explain that released and unexpired batches only remain eligible.
5. **The Monday insulin order - 2 minutes**
   - Follow Anshpreet's FEFO pick list.
   - Show that the only insulin batch cannot be selected safely.
6. **Order lifecycle and close - 2 minutes**
   - Open customer fulfilment status.
   - Explain the transition from created to shipped and the remaining Sprint 2
     integrity work.

## Backup plan

Keep screenshots of the five views and the Datasette startup page after the
Sprint 2 views exist. If live serving fails, use the screenshots and a short
terminal rebuild demonstration instead.
