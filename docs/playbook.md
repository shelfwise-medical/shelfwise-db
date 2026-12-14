# Presentation playbook: ShelfWise Medical at the table fair

**Thursday 17 December 2026.** This playbook is the director: who says what, who clicks what, and what the screen must show. Every value in it was run on the full dataset on 10 December 2026, and the [plan B screenshots](../demo/screenshots/) were taken in that run. It replaces the relay in [demo-plan.md](demo-plan.md) after the professor's briefing of 10 December.

## What the professor asked for (briefing, 10 December)

- **Fair format:** a 15-minute slot: about 10 minutes of pitch and 5 minutes of questions from peers and instructors. The clock is hard and the next team starts on time; shorter is fine (it leaves room for one more question).
- **A business pitch, not a lecture.** About 1 minute: the problem, with someone upset because something spoiled. About 5 minutes: **two positive stories** that show the system working, played by the roles, showing **a lot of the front end**. About 3 to 4 minutes: the technical part ("geek time"). One slide **"What we did not show"** and one slide **"Team"** with what each person did: everyone gets a shout-out.
- **No fallback video at the table.** If something breaks, say "that is a bug" and carry on with the story. Keep a prepared screenshot for every step as plan B.
- **Questions he is likely to ask:** what was the hardest part; why 14 tables and why not denormalize; how the front end is built; show the code or the architecture.
## What the emails of 14 December add (Shruti, then Ulno)

- **On Thursday we need:** the live front end from one of our own laptops; at least two slides, **the ER diagram and the team with roles** (slides 6 and 10); the README, the code and `docs/evidence.md` **in draft**; a practised 15-minute slot.
- **The tech part (3 to 4 minutes)** covers the ER diagram, the team and roles, and the evidence.
- **Rehearse the whole 15 minutes twice**, questions included, once with a deliberate failure.
- **Four deliverables:** `README.md` (story, team and roles, plan table, cut list, data location, rebuild), the code (`schema.sql`, `ingest.py`, `queries.sql`, the interface), `docs/evidence.md` (index proof, injection test, integrity demo, AI log, size) and the pitch. The first three are in draft at the fair and final at portfolio delivery. Extra documents are fine.
- **Shruti's README list also asks for:** front-end and back-end technologies, current implementation status, outstanding features, key decisions, and where AI was used.
- **Take an earlier train** on Thursday.

- **Portfolio (separate from the fair):** ready by **9 January 2027**, with a link to this repository; upload on Ilias.

## Cast

| Person | Role in the play | Does |
|---|---|---|
| **Ian** | Narrator and demo driver | Opens the play, narrates the transitions, clicks every step on the demo laptop |
| **Leviscus** | Inventory planner (main person) | Finds the insulin gap and orders new stock; closes with the "Team" slide |
| **Erick** | Receiving clerk | Books the emergency delivery; tries to release a hold and is refused |
| **Roberto** | Quality manager | Is upset in the problem minute; destroys the warm insulin, releases a safe lot, shows the audit trail |
| **Anshpreet** | Warehouse picker | Is stopped from picking held insulin; picks from the new lot |
| **Chengpu** | Geek time, part 1 | How the database made it happen: triggers, room-level holds, audit |
| **Smit** | Geek time, part 2 | The data model, the shortage query, and the proof numbers |
| **Chanbopha** | Slides and time | Drives the slide laptop and shows the time signals; answers benchmark questions |

Ian drives the demo laptop for everyone, so the actors only speak and point. Proposed by the Product Owner on 10 December; swap people in this table if the team agrees, but keep one person per line.

## Table setup (before the first round)

- **Screen 1, the biggest:** slides (`docs/slides/shelfwise-fair.pptx`, PDF copy beside it), driven by Chanbopha.
- **Screen 2:** the demo laptop with Datasette, driven by Ian. Browser zoom 125 %, one tab, bookmarks bar with the links in [Step links](#step-links) in order.
- Plan B screenshots open in a second window on the demo laptop, in step order.
- Prepare the database once (about 1 minute; it builds the **full** dataset in `data/demo/`, so `data/raw/` is not touched):

  ```powershell
  uv sync
  uv run python demo/prepare.py
  uv run datasette shelfwise.db -m interface/metadata.yml --static assets:interface/static --host 127.0.0.1 --port 8001
  ```

- **Before every round** (the play writes into the database): Ctrl+C in the Datasette terminal, then

  ```powershell
  uv run python demo/prepare.py --reset
  uv run datasette shelfwise.db -m interface/metadata.yml --static assets:interface/static --host 127.0.0.1 --port 8001
  ```

  The reset takes under one second. Then click step 1 and check that the form shows Cold room 2, 03:05 to 06:55, 14.0.

The database starts on **Saturday 14 March 2026 at 03:00, before the compressor fails**: the cold room 2 readings after 03:00 were removed, and the play sends them live in step 1.

## The script

Times are targets for a 9:30 run. **Lines are what the person says**, in their own words if they prefer; the facts and numbers must stay. "Screen" is what must be visible before the next line; if it is not, show the plan B screenshot and say "that is a bug, here is what you would see".

### Minute 0: the problem (0:00 to 1:00) · slides 1 and 2

| Time | Who | Line | Screen |
|---|---|---|---|
| 0:00 | Ian | "We are ShelfWise Medical. We supply 120 pharmacies and clinics around Bielefeld. A third of our products are insulin, vaccines and biologics, and it must stay between 2 and 8 degrees." | Slide 1 |
| 0:15 | Ian | "Saturday, 3 a.m. The compressor of cold room 2 fails. Up to 14 degrees, about four hours above 8, and nobody is in the building. Monday, 7:30: Practice Gütersloh 3 orders 40 packs of insulin pens. The old system says we have 100." | Slide 2 |
| 0:30 | Anshpreet | "So I picked them, and we shipped them. The system said they were fine." | Slide 2 |
| 0:38 | Roberto (upset) | "Tuesday the practice calls me: the pens were warm. Now I have to call every patient who got one. We shipped spoiled insulin, and nobody knew." | Slide 2 |
| 0:55 | Ian | "Let's play the same weekend again. This time with ShelfWise." | Switch to Screen 2; slide 3 stays on Screen 1 |

### Story 1: the night the fridge failed (1:00 to 3:30)

| Time | Who | Line | Click (Ian) | Screen must show | Plan B |
|---|---|---|---|---|---|
| 1:00 | Ian | "Saturday, 3:05. The sensor in cold room 2 sends a reading every five minutes. Tonight it says 14 degrees." | **1** Sensor feed, then **Run SQL** | Green: "Readings received" | 01, 02 |
| 1:20 | Ian | "After 30 minutes out of range, the database put every cold-chain batch in that room on hold. 96 holds, at 3:35 in the morning. Nobody had to be awake." | **2** Quarantine queue | 96 rows; first row insulin, lot L001-01, Cold room 2, 100, held since 03:05, opened by Sensor system | 03 |
| 1:45 | Anshpreet | "Monday, 7:45. Order 3000, Practice Gütersloh 3, 40 packs of insulin pens. My pick list shows the only lot as HELD." | **3** Pick list insulin | One row: HELD, L001-01, Cold room 2 | 04 |
| 2:00 | Anshpreet | "Let me try to pick it anyway." | **4** Record pick (held lot), **Run SQL** | Red: "Cannot pick stock under active quarantine hold" | 05 |
| 2:10 | Anshpreet | "The warm insulin cannot leave the building, even if I make a mistake." | | | |
| 2:20 | Leviscus | "I'm Leviscus, I plan the stock. This is my morning screen: 17 products short, 9 of them cold-chain." | **5** Dashboard | KPI cards: 17 products in shortage | 06 |
| 2:40 | Leviscus | "Insulin glargine pens: 40 packs ordered, zero safe in stock. Short by 40, before the customer even notices. I order 100 packs from Weser Pharma for this afternoon." | **6** Shortage list | Row product 1, shortage_qty 40 | 07 |

### Story 2: making it right (3:30 to 6:30)

| Time | Who | Line | Click (Ian) | Screen must show | Plan B |
|---|---|---|---|---|---|
| 3:30 | Erick | "I'm Erick, receiving. 14:00, the Weser Pharma truck is here. First I register the new lot from the label: WP-INS-0316, expires March 2027." | **7** Register lot, **Run SQL** | Green: "1 row affected" | 08 |
| 3:50 | Erick | "Then I book the 100 packs into cold room 1, the one that works." | **8** Book delivery, **Run SQL** | Green: "1 row affected" | 09 |
| 4:00 | Erick | "The driver's scanner sends the same delivery note again. That happens every week." | Browser **Back**, **Run SQL** again | Green: "**0 rows** affected" | 10 |
| 4:10 | Erick | "Zero rows: the delivery note number is the key, so we never count stock twice." | **9** Stock by room | WP-INS-0316, Cold room 1, **100** (not 200); L001-01, Cold room 2, 100 | 11 |
| 4:25 | Leviscus | "And my shortage list: insulin is gone from it." | **6** Shortage list | 16 rows; no product 1 | 14 |
| 4:40 | Anshpreet | "Now my pick list offers the new lot first, the held one last." | **10** Pick list insulin | PICK WP-INS-0316 Cold room 1; HELD L001-01 | 12 |
| 4:50 | Anshpreet | "40 packs for Practice Gütersloh 3." | **11** Record pick (new lot), **Run SQL** | Green: "1 row affected" | 13 |
| 5:00 | Roberto | "And now my part: what happens to the warm stock. Erick, you were here first, can you just release it?" | | | |
| 5:05 | Erick | "Sure." | **12** Close hold as Erick, **Run SQL** | Red: "Only quality staff may close a quarantine hold" | 15 |
| 5:15 | Roberto | "Only quality decides. About four hours above 8 degrees is too much for insulin. I book the destruction, then close the hold as destroyed, with my reason." | **13** Record destruction, **Run SQL**; **14** Close hold destroyed, **Run SQL** | Green, then green: "1 row affected" | 16 |
| 5:40 | Roberto | "Not everything is lost. This tetanus vaccine lot was split between two rooms. Only the part in cold room 2 is held; the boxes in cold room 1 stay available." | **15** Pick list tetanus | L048-05 Cold room 1: PICK; L048-05 Cold room 2: HELD | 17 |
| 5:55 | Roberto | "The manufacturer's data says it is stable up to 25 degrees for 72 hours. I release it." | **16** Close hold released, **Run SQL**; **15** again | L048-05 Cold room 2: PICK | 18 |
| 6:10 | Roberto | "And every decision has a name, a time and a reason." | **17** Audit trail | Roberto: destroyed, released; Sensor system: open | 19 |
| 6:25 | Ian | "That was the front end. Now, what made it work." | Switch to Screen 1 | | |

**If the run is late at 5:40**, skip the tetanus release (5:40 to 6:05) and go straight to the audit trail.

### Geek time (6:30 to 9:00) · slides 4 to 8

| Time | Who | Line (key points) | Slide |
|---|---|---|---|
| 6:30 | Chengpu | "Everything you saw being refused or allowed was decided by the **database itself**, not by the interface. The interface is Datasette: every screen is a SQL query with bound parameters, and the forms simply insert or update." | 4 Architecture |
| 6:50 | Chengpu | "Five cold-chain triggers. The excursion trigger counts seven readings in 30 minutes outside the product's own range, then opens one hold per **batch and room**, never per whole batch. The held-pick trigger refuses a pick on held stock. Only staff with the quality role can close a hold, only with a reason, and only after destruction is booked. Every open and close writes an audit row." | 5 Triggers |
| 7:45 | Smit | "This is our ER model: 14 tables, and every line is a foreign key. Thirteen are in third normal form; the one exception is on purpose: an allocation repeats the product, so a foreign key can check that the batch really is the product that was ordered. Stock is not a number we overwrite: it is a ledger of movements, so every pick, delivery and destruction is a row with who and when. Quarantine lives in one table, per batch and room. Denormalizing would put the same fact in two places, and in a cold chain the two places will disagree." | 6 ER model, then 7 Data model |
| 8:15 | Smit | "Our shortage list is one query: released, not expired, not held, minus what is already reserved. And we measured it: the full dataset loads in about 30 seconds; damaged files are refused before anything is written; four writers at once gave zero `database is locked` with WAL; one covering index made the shortage query 8.6 times faster; nine injection attempts against our bound parameters all returned nothing." | 8 Proof |
| 8:50 | Leviscus | "What we did not show you" (read two items) "and the team that built it." | 9 and 10 |
| 9:15 | Leviscus | "Thank you. Questions?" | 10 |

## Who answers which question

| Question | First answer | Short answer |
|---|---|---|
| What was the hardest part? | Roberto | Turning a real cold-chain problem into one 10-minute story; and agreeing the rules (what is safe stock, when a hold opens, who may close it) before writing code |
| Why 14 tables? Why not denormalize? | Erick | Each table holds one kind of fact; stock is a movement ledger and quarantine is per batch and room. A denormalized copy would have to be kept in sync by hand, and the shortage list must never be wrong. We denormalized once, on purpose: `allocation` keeps `product_id` so a composite foreign key can check that the batch belongs to the ordered product (`schema/notes.md`). |
| How did you build the front end? Is it React? | Ian | Datasette: a web interface generated from the SQLite database. Our screens are canned SQL queries in `interface/metadata.yml`, the dashboard is plain JavaScript and CSS; no framework, no separate server. |
| Show us the code or the architecture | Chengpu (triggers), Erick (schema) | `integrity/cold-chain.sql`, `schema/schema.sql`; slides 4 and 6 |
| How do you know the numbers are right? | Smit | Seeded data with planted answers: we know insulin must be short by 40 and that 96 holds must open, and our tests check it |
| Why SQLite and not a server database? | Roberto | A cold chain must work when the internet is down, so one file on one machine; we measured four writers at once: zero locks with WAL and a 5 s timeout |
| Calculated or stored stock? | Chanbopha | "We measured both. Stored reads almost 5 times faster (30 ms to 6 ms) and costs 6 to 14% more per write. We kept calculated: it can never disagree with its history, which matters for medicines, and with the covering index 30 ms is already instant. Stored is ready if the volume grows." ([T-33 report](benchmarks/Plan%26Report/benchmark_t33_report.md), section 6) |
| What happens to stock already reserved for an order when it is quarantined? | Smit | It counts as shortage: a reservation can only be covered by stock we can ship, so the part above the eligible stock of its batch is `unsafe_reserved_qty`. If every room of the batch is held, the whole reservation is short. We fixed that last case on 14 December, before the freeze ([decision record](decision-record.md#t-29-reservations-on-batches-whose-rooms-are-all-held-14-december-2026)). |
| What if the sensor stops sending? | Chengpu | A missing reading never confirms an excursion (we need seven in a row); an alarm for missing readings is not built yet |
| Your pick form only books a movement. Where is the order? | Anshpreet | The demo form books the pick movement only, to keep the story short. In the full order flow, moving an order from allocated to picked writes its pick movements in the same transaction and refuses held or expired stock (T-30, `integrity/test_t30.py`) |
| What did AI do for you? | each person, own example | From our AI log (`docs/ai-log.md`): what it suggested, what was wrong, how we checked |

## When something goes wrong

1. **A screen is wrong or an error appears that is not in the script:** say "that is a bug, here is what you would see", open the plan B screenshot with the number in the table, and continue with the next line. Do not debug at the table.
2. **Datasette does not start or the page does not load:** run the reset and start commands again (under 10 seconds). If it still fails, do the whole round with the screenshots.
3. **You are late:** skip the tetanus release (5:40 to 6:05). Never skip the problem minute or the "Team" slide.
4. **A form shows empty fields:** that is normal after **Run SQL**; to repeat a step, use browser Back or click its bookmark again.

## Step links

Datasette on `http://127.0.0.1:8001`. Make one bookmark per step, named with its number.

| # | Step | Link |
|---|---|---|
| 1 | Sensor feed | `/shelfwise/sensor_feed?room=Cold+room+2&from_ts=2026-03-14T03:05:00&to_ts=2026-03-14T06:55:00&temp_c=14.0#fair-step-1` |
| 2 | Quarantine queue | `/shelfwise/quarantine_queue?product_id=&_hide_sql=1#fair-step-2` |
| 3 | Pick list insulin | `/shelfwise/pick_list?product_id=1&as_of_date=2026-03-16&_hide_sql=1#fair-step-3` |
| 4 | Record pick, held lot | `/shelfwise/record_pick?lot_no=L001-01&room=Cold+room+2&qty=40&ts=2026-03-16T07:45:00&pick_ref=PCK-3000-1&picked_by=Anshpreet#fair-step-4` |
| 5 | Dashboard | `/shelfwise#fair-step-5` |
| 6 | Shortage list | `/shelfwise/shortage_list?as_of_date=2026-03-16&_hide_sql=1#fair-step-6` |
| 7 | Register lot | `/shelfwise/register_lot?product_id=1&lot_no=WP-INS-0316&expiry_date=2027-03-31&supplier=Weser+Pharma+GmbH#fair-step-7` |
| 8 | Book delivery | `/shelfwise/book_delivery?lot_no=WP-INS-0316&room=Cold+room+1&qty=100&ts=2026-03-16T14:00:00&delivery_note=DN-WP-0316-01&booked_by=Erick#fair-step-8` |
| 9 | Stock by room | `/shelfwise/stock_by_location?product_id=1&_hide_sql=1#fair-step-9` |
| 10 | Pick list insulin (same as 3) | `/shelfwise/pick_list?product_id=1&as_of_date=2026-03-16&_hide_sql=1#fair-step-10` |
| 11 | Record pick, new lot | `/shelfwise/record_pick?lot_no=WP-INS-0316&room=Cold+room+1&qty=40&ts=2026-03-16T14:30:00&pick_ref=PCK-3000-1&picked_by=Anshpreet#fair-step-11` |
| 12 | Close hold as Erick | `/shelfwise/close_hold?lot_no=L001-01&room=Cold+room+2&outcome=released&reason=Looks+fine+to+me&ts=2026-03-16T15:00:00&closed_by=Erick#fair-step-12` |
| 13 | Record destruction | `/shelfwise/record_destruction?lot_no=L001-01&room=Cold+room+2&ts=2026-03-16T15:00:00&destruction_ref=DES-L001-01-CR2&destroyed_by=Roberto#fair-step-13` |
| 14 | Close hold destroyed | `/shelfwise/close_hold?lot_no=L001-01&room=Cold+room+2&outcome=destroyed&reason=4+h+at+14+C%3B+insulin+not+stable+above+8+C%3A+destroyed&ts=2026-03-16T15:00:00&closed_by=Roberto#fair-step-14` |
| 15 | Pick list tetanus | `/shelfwise/pick_list?product_id=48&as_of_date=2026-03-16&_hide_sql=1#fair-step-15` |
| 16 | Close hold released | `/shelfwise/close_hold?lot_no=L048-05&room=Cold+room+2&outcome=released&reason=Stability+data%3A+stable+up+to+25+C+for+72+h%3B+4+h+at+14+C+is+within+the+limit&ts=2026-03-16T15:05:00&closed_by=Roberto#fair-step-16` |
| 17 | Audit trail | `/shelfwise/audit_trail?lot_no=&_hide_sql=1#fair-step-17` |

The writing forms are canned queries with `write: true` in [interface/metadata.yml](../interface/metadata.yml). They are demo tools: Datasette has no login, so the "who" field is typed, not authenticated (the triggers check the role of the name given). That limit is on the "What we did not show" slide.

## Rehearsals

| When | What | Who leads |
|---|---|---|
| By Sat 12 Dec | Everyone reads this playbook and says their lines aloud once, with a timer | each person |
| Mon 14 Dec, 12:00 | Rehearsal 1 from the frozen `main`: two full rounds with a reset in between; note every step that runs late. Round 1 starts at 12:00 sharp with everyone; Leviscus leaves at 12:30 for a tutor meeting, so in round 2 Chanbopha reads Leviscus's lines | Ian (Chanbopha keeps time) |
| Wed 16 Dec | Rehearsal 2: the **whole 15 minutes twice**, with 5 minutes of questions asked by the team (use the questions table), and one of the two runs with a deliberate failure to practise plan B | Ian (Chanbopha keeps time) |
| Thu 17 Dec | 30 minutes before: prepare, one silent click-through, reset | Ian |
