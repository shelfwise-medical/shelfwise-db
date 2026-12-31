# Erick Liebisch: Data model

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you design the tables everyone else builds on. Because every other role depends on the schema, Sprint 1 is the most important sprint for you.

**You work with:** Roberto (the generator fills your tables), Anshpreet and Chengpu (their triggers run on your tables), Smit (the first query reads them).

## Presentation (Thu 17 Dec): your part

The [playbook](../docs/playbook.md) is the director: it says who says what, who clicks what and what the screen must show, minute by minute.

| | |
|---|---|
| **Your role** | Receiving clerk |
| **Your lines** | 3:30 to 4:10 (register lot WP-INS-0316, book 100 pens into Cold room 1, the re-sent delivery note gives 0 rows, stock by room shows 100), 5:05 ("Sure.", you try to release the hold and are refused) |
| **Good questions for you** | Why 14 tables? Why not denormalize? Also: show the schema (`schema/schema.sql`). |

- Your best moment is the duplicate delivery: say clearly why 0 rows means we never count stock twice (the delivery note number is the key).

**Everyone, in this order:**

1. Read the [playbook](../docs/playbook.md) by **Sat 12 Dec** and say your lines aloud once with a timer. Use your own words, but keep every number.
2. Come to **rehearsal 1 (Mon 14 Dec)** and **rehearsal 2 (Tue 15 Dec, 19:00, online)**. Our slot is 15 minutes: 10 minutes of pitch plus 5 minutes of questions, on a hard clock. In rehearsal 2 we run the whole 15 minutes twice, once with a deliberate failure.
3. If something breaks at the table: say "that is a bug, here is what you would see", Ian shows the plan B screenshot, and you carry on. No video at the table.
4. **Portfolio:** individually submit the direct personal portfolio and final project repository URLs in ILIAS by **Fri 8 Jan 2027, 23:55** (Ulno's 20 Dec announcement supersedes the earlier 9 Jan planning date). Verify `ulno` has read access to both and the linked video. Link the final project reflection in `docs/team.md` (T-49).


## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-27 | Review and merge PR #57; one definition per trigger; index `stock_movement(batch_id, location_id)` (full generator: about 7 min today, 35 s with it) | Thu 10 |
| T-04 | Agree decision D with Chengpu | Thu 10 |
| T-06 | Constraint tests: one bad INSERT per constraint with the exact error (carried) | Fri 11 |
| T-22 | Your AI-log entry (carried) | Fri 11 |
| T-39 | Final ER diagram matching schema v2 and the 3NF rationale | Sun 13 |
| Report | Schema section of `docs/report.md` | Sun 13 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-03 | **Decision C with Chengpu:** quarantine the whole batch, or only the stock in the affected room? The generator's full dataset has 3 cold room 2 batches that also have stock in another room: use them as the example | Row in `docs/decision-record.md` marked *agreed* with both names, plus the schema change it needs | Fri 4 Dec |
| T-05 | **Schema v2:** the columns/tables from decisions T-01 to T-04 (audit table, quarantine at the agreed level) and the remaining `CHECK`s (`min_temp_c < max_temp_c`, date formats) | Builds on a fresh database; `schema/notes.md` lists every change from v1. **Tell Roberto the same day** (the generator must follow) | Sat 5 Dec |
| T-06 | **Constraint tests:** one bad `INSERT` per constraint, with the exact error | `schema/tests.sql` and its committed output | Mon 7 Dec |
| T-22 | One AI-log entry | Entry in `docs/ai-log.md` | Mon 7 Dec |

## Step 0: get set up (first day)

1. Accept the invitation to the **shelfwise-medical** organization on GitHub (check your email or github.com/notifications).
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c erick/sprint-1
   ```
3. Install [uv](https://docs.astral.sh/uv/) if you don't have it (same tool as in our portfolios).
4. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request. This proves your access works and starts your commit history.
   - [x] I have read this file and the [sprint plan](../docs/sprint-plan.md), and I can push to the repo.
5. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

1. **Schema v1** in `schema/schema.sql`, with `STRICT` tables, primary keys and foreign keys. A starting point to discuss (change it if you find something better):

   | Table | Purpose | Key columns |
   |---|---|---|
   | `product` | What we sell | `product_id`, `name`, `cold_chain` (0/1), `min_temp_c`, `max_temp_c` |
   | `supplier` | Who delivers | `supplier_id`, `name` |
   | `location` | Where stock is stored | `location_id`, `name`, `is_cold_room` (0/1) |
   | `batch` | One delivery lot of a product | `batch_id`, `product_id`, `lot_no`, `expiry_date`, `status` (`released` / `quarantined` / `destroyed`) |
   | `stock_movement` | Every stock change (receipt, pick, adjustment) | `movement_id`, `batch_id`, `location_id`, `qty`, `kind`, `ts`, `source_ref` (natural key against duplicates) |
   | `customer` | Pharmacies, clinics | `customer_id`, `name` |
   | `customer_order` | An order and its status | `order_id`, `customer_id`, `status`, `created_at` |
   | `order_line` | A product in an order | `order_id`, `product_id`, `qty` |
   | `allocation` | Stock of a batch reserved for an order line | `order_id`, `product_id`, `batch_id`, `qty` |
   | `sensor_reading` | Cold room temperatures | `location_id`, `ts`, `temp_c` |

2. **ER diagram** in Mermaid (`schema/er-diagram.md`), with the cardinalities (1:n, m:n).
3. **Short notes** (`schema/notes.md`): which design choices keep the schema in 3NF, and what is still open.
4. Share it in the group chat **by Saturday**, so Roberto can start the generator against it.

## Definition of done for Sprint 1

- `sqlite3 shelfwise.db ".read schema/schema.sql"` runs without errors on a fresh database.
- The team approves schema v1 at the Monday meeting.
