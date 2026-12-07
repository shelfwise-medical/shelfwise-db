# Module 7 Demonstration Plan v0

**Work package:** T-19
**Target:** 12-15 minutes
**Backup:** screenshots and a terminal rebuild if live Datasette serving fails

## Presentation segments

| Segment | Approx. time | Presenter | Work and evidence |
|---|---:|---|---|
| 1. Story and scope | 2 minutes | Roberto Navia Guillen | Explain the ShelfWise medical cold-chain problem, the inventory-planner decision and the agreed Sprint 2 slice. |
| 2. Live end-to-end slice | 2 minutes | Ian Okach | Start from the repository, rebuild or open `shelfwise.db`, launch Datasette and open `shortage_list`. Show eligible stock, allocations and outstanding demand. |
| 3. Schema and integrity | 3 minutes | Erick Liebisch | Explain schema v2, constraints and the evidence for rejecting invalid inserts. |
| 4. Cold-chain integrity | 2 minutes | Anshpreet Singh and Chengpu Li | Recount the order lifecycle and stock-movement trigger; replay the cold-room excursion and quarantine/release audit trail. |
| 5. Query and proof | 3 minutes | Smit Vekariya and Chanbopha Rin | Explain the safe-stock definition, first-query result and baseline; compare calculated versus stored stock, plans and timings. |
| 6. Discussion, trade-offs and close | 2 minutes | Leviscus Njeru | Summarise cuts, recovery/export/demo fallback and the trade-off between read speed, write cost and storage. |

Every team member has a speaking part:

| Member | Assignment |
|---|---|
| Roberto Navia Guillen | Story, problem and scope |
| Erick Liebisch | Schema v2 and constraints |
| Anshpreet Singh | Order status and negative-stock integrity |
| Chengpu Li | Excursion quarantine and audit evidence |
| Smit Vekariya | Safe-stock query and result |
| Chanbopha Rin | Benchmark design and measurements |
| Ian Okach | Datasette live demonstration |
| Leviscus Njeru | Discussion, trade-offs and close |

## Live flow

1. Open the repository and confirm that `shelfwise.db` exists.
2. Run:
   ```powershell
   uv run datasette shelfwise.db -m interface/metadata.yml --host 127.0.0.1 --port 8001
   ```
3. Open `http://127.0.0.1:8001/shelfwise/shortage_list?as_of_date=2026-03-16`.
4. State the three small-dataset answer-key shortages: product 2 = 32, product 7 = 50 and product 8 = 20.
5. Show the cold-room incident and quarantined batches.
6. Show a rejected bad insert or status transition and one audit row.
7. Present benchmark plan, timing evidence and the calculated-versus-stored trade-off.

## Rehearsal and fallback

- **First rehearsal:** after all Sprint 2 evidence is merged, rehearse once in presentation order.
- **Second rehearsal:** after the final interface and report are ready, rehearse recovery and the backup path.
- **Primary fallback:** screenshots from the canned query, quarantine view and benchmark evidence.
- **Secondary fallback:** a short terminal rebuild plus JSON API output from Datasette.
- **If the database is missing:** regenerate it from the existing seed and ingest the raw CSV files.
