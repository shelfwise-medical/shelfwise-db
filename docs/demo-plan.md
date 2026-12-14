# Module 7 Demonstration Plan (T-43)

> **Superseded on 10 December 2026.** After the professor's briefing the presentation follows the minute-by-minute [playbook](playbook.md): a 10-minute business pitch given six times, two stories played by the roles, geek time, and no video. This plan is kept as the record of the earlier relay.

**Work package:** [T-43 #76](https://github.com/shelfwise-medical/shelfwise-db/issues/76)

**Target:** 12-15 minutes

**Presentation:** Thursday, 17 December 2026

**Story:** ShelfWise Medical and the cold-room incident are fictional. Team members play the people in the story; the remaining presenters explain the parts they built without taking a story role.

## Story roles and presenters

| Presenter | Presentation identity | Part |
|---|---|---|
| Leviscus Njeru | **Leviscus, inventory planner and main person** | Shortage list (`shortage_list`, UC1), expiring stock (`expiring_soon`, UC5), and the reorder decision |
| Roberto Navia Guillen | **Roberto, quality manager** | Open quarantine holds (`quarantine_queue`, UC6), excursion batches (UC3), and recall trace (UC4) |
| Erick Liebisch | **Erick, receiving clerk** | Recording deliveries and checking stock split by location (`stock_by_location`, UC7) |
| Anshpreet Singh | **Anshpreet, warehouse picker** | FEFO pick list (`fefo_pick_list`, UC2) and the refusal to pick held or expired stock |
| Smit Vekariya | No story role | Safe-stock query and index proof |
| Chengpu Li | No story role | Cold-chain triggers and hold/audit behavior |
| Chanbopha Rin | No story role | Final benchmark and measured recommendation |
| Ian Okach | No story role | Datasette interface and demo navigation |

## Relay order

Each member gets approximately one minute for the part they own. The complete relay, transitions, opening and questions should fit the 12-15 minute target.

| Order | Presenter | Relay |
|---:|---|---|
| 1 | Leviscus | Set the planner's problem. Show the shortage list and expiring stock; state what needs attention or reordering. |
| 2 | Erick | Show how a delivery enters the inventory story, then use stock by location to explain where the product and batches are held. |
| 3 | Roberto | Move from the cold-room incident to blocked batch/location stock, identify excursion batches, and follow a recalled batch to customers. |
| 4 | Chengpu | Explain how the cold-chain triggers open and audit holds, and how quality closure is recorded. |
| 5 | Anshpreet | Use the FEFO list to choose a safe batch; show that held or expired stock cannot be picked. |
| 6 | Smit | Explain the safe-stock calculation and show the before/after query plan and final index evidence. |
| 7 | Chanbopha | Present the final measured comparison, its recommendation, and the limits of the benchmark. |
| 8 | Ian | Show how the interface brings the views together, where parameters are entered, and how to navigate or export results. |

Allow about one minute for the opening and one minute total for handoffs, then reserve 2-3 minutes for questions. That gives the eight one-minute presentations a 12-13 minute run, with up to two minutes of flex. The four story-role presenters speak as their assigned characters during their demonstrations; Smit, Chengpu, Chanbopha and Ian present technical work in their own voices.

## Who answers what

| Topic or question | First responder |
|---|---|
| Shortage, reorder decision, or expiring stock | Leviscus |
| Delivery recording or stock by location | Erick |
| Quarantine, excursion batches, recall trace, or quality disposition | Roberto |
| FEFO choice or why a pick is refused | Anshpreet |
| Query definition, parameters, or index plan | Smit |
| Trigger behavior, hold creation, or audit trail | Chengpu |
| Benchmark method, measurements, or recommendation | Chanbopha |
| Normalization or calculated-versus-stored stock | Erick for the data model; Chanbopha for benchmark results |
| Datasette navigation, startup, or prepared demo materials | Ian |

If a question crosses topics, the first responder gives the short answer and hands the detail to the relevant owner.

### If asked about normalization and stored stock

The operational schema is designed in 3NF. Current stock is calculated by
summing the append-only `stock_movement` ledger for each batch and location;
there is no trigger-maintained stock-summary table. This avoids storing a
second copy of a derived quantity and keeps receipts, transfers and picks
auditable.

A stored summary is a reasonable read-optimization, not automatically a better
whole-system design. The preliminary T-17 benchmark measured the summary design
at 4.499 ms median read time versus 186.164 ms for ledger aggregation, while
its 10,000-row bulk write took 83.303 ms versus 70.445 ms. That benchmark
predates the current location-level quarantine rules, so it is not the final
decision: the T-33 comparison under final rules remains pending. If asked,
explain that the summary may be worthwhile for a read-heavy workload, but it
must stay transactionally consistent with the ledger and pass equivalence and
write-performance tests before adoption. See the [benchmark report](benchmarks/Plan%26Report/benchmark_report.md)
and [decision record](decision-record.md).

## Table and laptop setup

Complete setup before the audience arrives:

- Place the demo laptop where the audience can see the screen; connect power, the projector/display adapter, and any required audio.
- Keep the slide/role order and the fallback materials available offline. The laptop and local SQLite database are the primary demo path; do not depend on internet access.
- On the laptop, from the repository root, prepare and verify the small integrated database:
  ```powershell
  uv sync
  uv run python generator/generate.py
  uv run python ingest/ingest.py --rebuild
  uv run python ingest/check.py
  ```
- Start the local Datasette instance:
  ```powershell
  uv run datasette shelfwise.db -m interface/metadata.yml --host 127.0.0.1 --port 8001
  ```
- Open the interface and prepare the accepted query pages and their parameters in the relay order. Confirm that each page and its evidence works before the presentation. Keep the terminal ready for a local JSON/API or rebuild demonstration only if needed.
- Put the prepared screenshots, committed query outputs and (once recorded for T-46) fallback video in an offline-accessible folder. Verify the video plays with sound if used.

The final interface and query set are still governed by T-40/T-41 acceptance. Do not present a planned query or result as implemented until its query, parameter behavior and evidence have been verified.

## Failure and fallback

1. **A query page or Datasette view fails:** continue the relay with its prepared screenshot and committed query output; state that the live view is unavailable rather than implying it worked.
2. **The database is missing or incorrect:** use the prepared screenshots/output, or demonstrate the already-tested local rebuild and check commands if time permits. Do not spend the presentation slot debugging.
3. **Live interface or display cannot be used:** play the T-46 recorded fallback video offline. Until that recording is made and checked, use the screenshots and terminal/API evidence as the fallback.
4. **Questions need evidence not visible on screen:** point to the committed scripts, query output, test receipts or benchmark report; avoid claiming unverified behavior.

**Existing preliminary evidence:** [T-18 shortage screenshot](../interface/evidence/T-18-shortage-list.png). Add final query screenshots and the T-46 recording only after they have been captured and verified.
