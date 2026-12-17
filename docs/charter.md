# Project charter

Back to the [README](../README.md) · [Story](story.md) · [Requirements](requirements.md) · [Backlog](backlog.md) · Owner: Roberto Navia Guillen (Product Owner) · Backlog: T-23

**Status:** written on 3 December 2026. The **cut list** (section 7) was applied throughout the project and recorded as a Product Owner decision on 17 December 2026 (see the agreement at the end of this page).

## 1. The organisation

**ShelfWise Medical** (fictional) is a regional distribution warehouse in Bielefeld that supplies pharmacies, clinics, doctors' practices and hospitals in Ostwestfalen-Lippe. About a third of its products are **cold-chain goods** (vaccines, insulin, biologics) that must stay between 2 °C and 8 °C. The full story is in [story.md](story.md).

**The decision the data changes:** what to reorder, and what may be allocated, picked and shipped. Today an unsafe batch (expired, or too warm during a fridge failure) can still be shipped, and a shortage is found only when the picker sees an empty shelf.

**Why it matters:** to the clinic at the end of the chain, insulin that was stored at 14 °C may not work, and nobody can see it from the outside. To us (each member who wants to adds one line):

- **Roberto:** we are building a scenario very close to reality, and I think it prepares me well for my future as an industrial engineer.

## 2. Actors

| Actor | Does | Needs from the database |
|---|---|---|
| **Leviscus**, inventory planner (**main person**) | Plans reorders, watches outstanding orders | Which products are short for outstanding orders, and by how much |
| **Roberto**, quality manager | Releases or destroys quarantined batches, runs recalls | Which batches were in a cold room during an excursion; who received a batch |
| **Erick**, receiving clerk | Books deliveries into a location | Every delivery stored once, with lot number and expiry date, even if the delivery note is sent twice |
| **Anshpreet**, warehouse picker | Picks and packs orders | The batch to pick (first expiring, first out), never a quarantined or expired one |

The **cold-room sensors** are not an actor but a data source: a temperature reading every 5 minutes per cold room.

## 3. Workflows and their states

**W1. Order fulfilment** (`customer_order.status`, rules in [integrity/order-rules.md](../integrity/order-rules.md)):

```
created ──▶ allocated ──▶ picked ──▶ packed ──▶ shipped
   └──────────┴────────────┴──────────┴──▶ cancelled
```

- `allocated`: specific batches are reserved (FEFO); only allocated orders reserve stock (decision A).
- `allocated → picked`: the pick movements are written in the same transaction (decision A).
- `shipped` and `cancelled` are final.

**W2. Quarantine of stock in a cold room** (`quarantine_hold`, schema v2, decisions C and D):

```
no hold ──▶ open hold ──▶ closed: released   (quality manager releases it)
                   └────▶ closed: destroyed  (quality manager destroys it; batch.status = 'destroyed')
```

- A hold blocks **one batch in one location**, not the whole lot (decision C): if part of a lot was moved to another cold room, that part stays available.
- `no hold → open hold`: automatic, by the excursion trigger, when a cold-room reading is outside 2 to 8 °C (threshold and duration: decision D); opened by staff 0 (system).
- Only a quality manager closes a hold. Every opening and closing leaves an audit row (old, new, who, when) in `audit_log`.
- Stock is never allocated or picked if its batch is `destroyed`, has an open hold in that location, or has `expiry_date <= :as_of_date` (decision B).

**W3. Stock movement** (`stock_movement.kind`, append-only):

```
receipt (+) ──▶ transfer (− in one room, + in another) ──▶ pick (−)
                                     └──▶ adjustment (±) / destruction (−)
```

- Stock on hand of a batch in a location = the sum of its movements there; it may never go below zero (trigger T-10).
- A movement is never edited or deleted; a correction is a new movement. A re-sent movement (same `source_ref`) is absorbed.

## 4. Use cases as named queries

Parameters are bound (`:name`), never pasted into the SQL text.

| # | Named query | Actor | Question it answers | Parameters | When |
|---|---|---|---|---|---|
| UC1 | **`shortage_list`** (the first query) | Leviscus | Which products have insufficient safe available stock for outstanding orders, and how much more is needed? | `:as_of_date` | **Slice**, Sprint 2 (T-14) |
| UC2 | `fefo_pick_list` | Anshpreet | Which batches, from which location, should be picked for this order (first expiring, first out)? | `:order_id`, `:as_of_date` | Sprint 3 (Anshpreet) |
| UC3 | `excursion_batches` | Roberto | Which batches had stock in this cold room during this time window? | `:location_id`, `:from_ts`, `:to_ts` | Sprint 3 (Chengpu) |
| UC4 | `recall_trace` | Roberto | Which customers received units of this batch, when, and how many? | `:batch_id` | Sprint 3 (Chengpu) |
| UC5 | `expiring_soon` | Leviscus | Which batches with stock left expire within the next N days? | `:as_of_date`, `:days` | Sprint 3 (Smit) |
| UC6 | `quarantine_queue` | Roberto | Which batch/location pairs have an open hold, since when, and how much stock is blocked? | none | Sprint 3 (Chengpu) |
| UC7 | `stock_by_location` | Erick, Leviscus | How much of this product is in each location, split by batch and status? | `:product_id` | Sprint 3 (Ian, interface) |

## 5. The slice we build first

**One path end to end, before anything else:**

```
generator/generate.py ──▶ data/raw/*.csv ──▶ ingest/ingest.py ──▶ shelfwise.db ──▶ shortage_list ──▶ Datasette
     (seed 42)             (raw files)        (UPSERT, twice)     (schema v2:      (UC1, bound      (canned
                                                                  FKs, CHECKs,     :as_of_date)     query)
                                                                  triggers)
```

| Step | Package | Status on 3 December |
|---|---|---|
| Reproducible raw files | T-07 | merged (PR #36) |
| `ingest.py` that runs twice without duplicates | T-08 | merged (PR #36) |
| `schema.sql` with foreign keys and `CHECK`s | T-05 | v1 merged; v2 due Sat 5 Dec |
| Headline query on the agreed rules | T-14 | due Fri 4 Dec |
| Smallest interface: Datasette canned query | T-18 | due Sat 5 Dec |

**Acceptance of the slice:** on a fresh clone, the README's rebuild commands produce `shelfwise.db`, and Datasette shows product 2 short by 32, product 7 by 50 and product 8 by 20 (small dataset). After the excursion trigger runs, the Monday insulin order is short by 40.

## 6. Where the data lives, and why

| Database | Where | Why | Status |
|---|---|---|---|
| **`shelfwise.db`** (SQLite, operational) | One file on a machine inside the warehouse | Receiving, picking, sensors and the quarantine trigger must keep working when the internet is down; a cold chain cannot depend on a network. One writer process at a time is enough for one warehouse | In use |
| **Parquet export** (reporting copy) | Off-site storage, written nightly | Quarter and year reports (excursions, expiry losses) without load on the operational file. It is a report copy, **not** a backup | Proposed, Sprint 3, only if measured to help |
| **Backup** of `shelfwise.db` | Off-site | Recovery after a disk failure; needs a tested restore | Proposed, Sprint 3 |
| **PostgreSQL** on-premises | Warehouse server | Only if our concurrency test shows `database is locked` too often with several writers | Not planned; decided by measurement (Sprint 3) |

We do **not** turn SQLite into a server and do **not** put the operational database in the cloud (reason above; Module 6b answer to the professor).

## 7. Cut list: what we will not build

**Decided:** recorded as a Product Owner decision on 17 December 2026.

| We will not build | Instead |
|---|---|
| Real sensor hardware or an IoT connection | Seeded sensor readings from the generator, same format as a real feed |
| User accounts, logins and permissions in the interface | Datasette read-only on the local machine; the audit trail records a "who" text |
| More than one warehouse | One warehouse, several locations (zones and cold rooms) |
| Purchasing: purchase orders, suppliers' prices, automatic reordering | `shortage_list` says what and how much to reorder; ordering stays manual |
| Prices, invoices, payments | Quantities only |
| Transport, delivery routes, customer returns | An order ends at `shipped`; a return would be a separate process |
| A custom web or mobile app | Datasette with canned queries (and a small `app.py` only if Ian needs it for parameters) |
| Real customer or patient data | Fictional names only; no personal data in the repo |
| Regulatory reporting forms (e.g. to the authorities after an incident) | The recall and excursion queries give the facts such a report needs |
| A second dataset or real-world import | One seeded generator, small and full sizes |

## 8. Team and roles

Roles (Product Owner, process keeper, pod leads) and who built, tested, reviewed and presented what: [docs/team.md](team.md) (Leviscus, T-20). Requirements and dates: [requirements.md](requirements.md). Work packages: [backlog.md](backlog.md).

## Agreement

| Date | What was agreed | Who |
|---|---|---|
| Thu 17 Dec | Cut list (section 7): the cut list was applied throughout the project and presented at the fair on 17 December (slide 8, "What we did not show you"). Recorded as a Product Owner decision (T-45). | Roberto (Product Owner) |
