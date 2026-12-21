# ShelfWise Datasette Interface

Back to the [README](../README.md) · Interface owner: Ian Okach

## Prerequisites

Run all commands from the repository root.

```powershell
uv sync
uv run python generator/generate.py
uv run python ingest/ingest.py --rebuild
uv run python ingest/check.py
```

The generator writes the seeded raw CSV files. The ingestion rebuild creates
the local integrated `shelfwise.db`, installing the cold-chain triggers before
loading the data. The database file is generated locally and is not committed.

For a larger demo database, use:

```powershell
uv run python generator/generate.py --full
```

## Start Datasette

```powershell
uv run datasette shelfwise.db -m interface/metadata.yml --static assets:interface/static --host 127.0.0.1 --port 8001
```

Open:

- `http://127.0.0.1:8001/` - Datasette database index
- `http://127.0.0.1:8001/shelfwise` - ShelfWise dashboard and database explorer
- `http://127.0.0.1:8001/shelfwise/product` - example table
- `http://127.0.0.1:8001/shelfwise/shortage_list?as_of_date=2026-03-16` - canned shortage query

## Presentation demo (write forms)

For the fair the interface also has **write forms**: canned queries with `write: true` in `metadata.yml` (`sensor_feed`, `register_lot`, `book_delivery`, `record_pick`, `record_destruction`, `close_hold`) and read screens for the play (`quarantine_queue`, `pick_list`, `stock_by_location`, `audit_trail`). `static/forms.js` gives each form a title and a short description and folds its SQL away.

The demo uses its own database, built from the full dataset with cold room 2 stopped at Saturday 03:00, and four demo staff (Leviscus planner, Roberto quality, Erick receiving, Anshpreet picker):

```powershell
uv run python demo/prepare.py
```

Before every round (stop Datasette with Ctrl+C first), then start Datasette as above:

```powershell
uv run python demo/prepare.py --reset
```

The forms are demo tools: Datasette has no login, so the person's name is typed and the triggers check that name's role. The full script, links and plan B screenshots are in the [playbook](../docs/playbook.md).

## Dashboard guide

The ShelfWise overview leads with refrigerator incident evidence: select a cold
room, a cold-chain product (to apply its temperature limits), and a time window.
The timeline distinguishes readings inside and outside that product's limits.
The affected-batches table comes from room-level quarantine holds; open holds
show the current stock blocked in that room. A single out-of-range reading is
not treated as a confirmed excursion—the database trigger requires seven
consecutive five-minute samples.

The dashboard defaults to Cold room 2 and the incident window shows its seeded
14 March 2026 event when using the integrated database built by the
prerequisite commands above. Cold-room and product selectors are populated
from the database, so the dashboard does not rely on fixed IDs. The two
interface-owned canned queries, `cold_room_temperature_log` and
`cold_room_affected_batches`, support the timeline and hold-history display.
The dashboard also links to the T-40 charter queries, including the canonical
UC1 shortage query and UC3 excursion batch query.

The presentation database created by `demo/prepare.py` intentionally starts
before the compressor failure; its incident readings and holds appear only
after the sensor-feed steps are played. To see the completed seeded incident
immediately, rebuild `shelfwise.db` using the prerequisite commands above
instead of resetting the presentation database.

The T-40 query bundle is available as Datasette canned queries:

| Use case | Query | Parameters | Evidence |
|---|---|---|---|
| UC1: shortage list | `shortage_list` | `as_of_date` | [Screenshot](evidence/T-41-UC1-shortage-list.png) |
| UC3: excursion batches | `UC3_excursion_batches` | `location_id`, `from_ts`, `to_ts` | [Screenshot](evidence/T-41-UC3-excursion-batches.png) |
| UC4: recall trace | `UC4_recall_trace` | `batch_id` | [Screenshot](evidence/T-41-UC4-recall-trace.png) |
| UC6: quarantine queue | `UC6_quarantine_queue` | none | [Screenshot](evidence/T-41-UC6-quarantine-queue.png) |
| UC7: stock by location | `UC7_stock_by_location` | `product_id` | [Screenshot](evidence/T-41-UC7-stock-by-location.png) |

The **Incident progress** panel derives its five stages from the selected
room/window's readings, overlapping quarantine holds, and audit events for
those holds. Confirmation is shown only when seven consecutive five-minute
out-of-range samples appear in the selected readings. The panel verifies one
opening audit per hold and one closing audit per closed hold. Because the
schema has no shared incident ID, hold counts describe records overlapping the
selected room and time window; they are not asserted to belong to one uniquely
tracked incident.

The existing shortage section remains available below the incident view. It
loads the T-40 `shortage_list` query for the selected reference date
and uses its results for the shortage KPIs, triage charts, action table and CSV
export. The bar chart distinguishes cold-chain from ambient products; the
supply chart compares positive safe availability with the calculated deficit.
The table keeps actual safe-availability values, including negative values.

The dashboard assets are local files in `interface/static/`; the `--static`
option in the startup command serves them without adding a package dependency.
Other demonstration views in [`views.md`](views.md) remain proposals. The
dashboard reports what the current database queries return; it does not imply
that a closed hold is still blocking stock. A generated dataset may contain no
open holds.

## Fair Mode

For the 17-step Fair Mode, first stop Datasette and run
`uv run python demo/prepare.py`. This builds the full presentation database
and adds the demo staff identities. The regular small database does not include
Cold room 1, the Step 16 tetanus lot, or the receiving/quality staff required by
the presentation steps. Start Datasette again after preparation. Before
another round, stop it and run `uv run python demo/prepare.py --reset` to
restore the initial state.

Select **Start Fair Mode** on `/shelfwise` to open the presentation story:
an illustrative incident timeline followed by five acts and 17 numbered links
to the existing Datasette forms and read screens. Each linked screen includes
its demo cue, expected outcome, and previous/next navigation. Select **Return
to operational dashboard** to leave presentation mode.
On Step 5, the shortage-count button opens Step 6; the insulin glargine row is
highlighted and brought into view on the shortage list.
Step 9 shows the stock-by-room list and links forward to Step 10. Step 15
highlights the tetanus lot's PICK and HELD room rows in different colors; Step
17 highlights the insulin destruction and tetanus release audit rows.

The timeline is explicitly a playbook scenario, not a live feed. Its 03:05
event is the first out-of-range reading; the database confirms the excursion
at 03:35 after seven consecutive samples and records the hold as effective from
03:05. The playbook's 96 figure is the unfiltered open-hold queue count; the
incident dashboard filters by location and time window, so its count has a
different scope. Replacement receipt is 100 pens before the 40-pen pick, leaving
60 after that pick. The demo has no purchase-order record, and typed demo
identities are not authenticated users.

The step definitions and page context live in `static/fair-mode.js`; the story
panel and its responsive styles are in `metadata.yml` and `static/dashboard.css`.

The [`T-18 screenshot`](evidence/T-18-shortage-list.png) documents the earlier
shortage-only layout.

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

The `shortage_list` canned query is the dashboard's single source of shortage
data and follows the T-40 UC1 query. `views.md` records its current dashboard
use and the remaining proposed operational views.
