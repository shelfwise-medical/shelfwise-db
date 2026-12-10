# Demonstration Views

Back to the [README](../README.md) · [Datasette setup](README.md)

These are proposed demo views for review on 30 November 2026. View names,
filters and displayed columns may change when Sprint 2 query and integrity work
lands.

## Dashboard landing page (implemented)

The `/shelfwise` database page loads the parameterized `shortage_list` query and
displays the total number of shortage products, total deficit units and
cold-chain shortage count. Two responsive horizontal bar charts compare
shortage sizes and safe availability against the deficit. The action table
includes cold-chain badges, right-aligned quantities, links to product records
and a CSV export.

All dashboard totals and charts are derived from the same query response and
reference date. The other views below remain proposals; this dashboard does not
claim that their operational workflows or automatic quarantine activation are
complete.

## 1. Leviscus: shortage control

**Story role:** inventory planner

Show products that cannot cover outstanding created orders after eligible stock
and active allocations are considered.

- Source: `queries/first-query.sql`
- Reference date: `2026-03-16`
- Main columns: product, eligible stock, allocated stock, safe available stock,
  outstanding demand, shortage
- Sort: largest shortage first
- Highlight: cold-chain products and planted hidden shortages

This is the primary management view and the main answer to the first-query
question.

## 2. Roberto: quarantined batches

**Story role:** quality manager

Show batches that must not be released or shipped, with their product, lot,
expiry date, status and remaining stock.

- Source: `batch` joined to `stock_movement` and `product`
- Main filter: `batch.status = 'quarantined'`
- Supporting filter: batch location, especially cold room 2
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

## 4. Incident: cold room 2 temperature timeline

**Story role:** cold-chain incident replay

Plot `temp_c` for cold room 2 over 14 March 2026, with the 2 °C to 8 °C safe
band and the excursion period marked.

- Source: `sensor_reading`
- Filter: cold room 2, `2026-03-14`
- Main columns: timestamp, temperature
- Highlight: threshold crossings, peak of 14.0 °C and 47 readings above 8 °C
- Follow-on: show affected batches and the planned quarantine action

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
   - Introduce ShelfWise, the cold chain and the three operational roles.
2. **Shortage control - 3 minutes**
   - Open Leviscus's shortage view and explain safe available stock.
   - Show how allocations, expiry and quarantine remove stock from the answer.
3. **Cold-room incident - 3 minutes**
   - Replay cold room 2 on 14 March.
   - Show the 14.0 °C peak and identify affected batches.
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
