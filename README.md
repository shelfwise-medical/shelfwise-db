# ShelfWise Medical: Inventory, Cold Chain and Order Fulfilment

Final project for the **Databases** course at HSBI (Prof. Ulrich Norbisrath, winter semester 2026/27). **Presentation: Thursday, 17 December 2026.**

ShelfWise Medical is a **fictional** regional distribution warehouse for medical supplies. Every person and company in this project is invented.

## The story

**ShelfWise Medical** is a regional distribution warehouse in Bielefeld that supplies pharmacies, clinics and doctors' practices across Ostwestfalen-Lippe. About a third of its products are **cold-chain goods**: vaccines, insulin and biologics that must stay between **2 °C and 8 °C** from the moment they arrive until the moment they leave.

On a Saturday in March, the compressor of cold room 2 failed. The temperature climbed to 14 °C and stayed above 8 °C for about four hours before anyone noticed. On Monday morning a picker shipped 40 packs of insulin from that room to a clinic, because the system still listed them as available. The quality manager, **Roberto**, had to recall the whole batch, call every customer and report the incident to the authorities.

The inventory planner, **Leviscus**, has a second problem. The planning spreadsheet counts what is on the shelf, but not what is already reserved for other orders, what has expired, or what is in quarantine after a temperature excursion. Twice this quarter a hospital order could not be filled, and Leviscus only found out when **Anshpreet**, the warehouse picker, reported an empty shelf.

Their question to us: *"Can the database refuse to ship what is not safe to ship, and tell us what we are short of before an order fails?"*

**Why it matters:** temperature damage is not necessarily visible on a package, yet it affects the patients receiving it. For Roberto, this realistic industrial-engineering scenario is useful preparation for his professional work. See the [story and cast](docs/story.md) and [report](docs/report.md#story-and-scope-roberto-navia-guillen-product-owner).

## The first query

> *"Which products have insufficient **safe available stock** to fulfil outstanding customer orders, and how much more is needed?"*
>
> **Working definition:** determine eligible lot/location stock first, then subtract applicable active reservations without double-counting expired or quarantined units. [Decision record](docs/decision-record.md) records strict expiry, allocated-only reservations and room-level holds as agreed rules. [Current query and worked example](queries/definitions.md) implement those physical-stock and reservation filters. Independent pre-quarantine and manual split-room hold checks passed. The SQLite cold-chain implementation is merged ([PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), following [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56)). Explicit pre-load activation and CSV ingestion tests confirmed 11/96 holds and a 40-unit insulin shortage on both datasets ([verification receipt](integrity/tests-cold-chain-integrated.out)). Since [T-28 #61](https://github.com/shelfwise-medical/shelfwise-db/issues/61) the normal rebuild installs the cold-chain triggers and reproduces the same result ([ingest evidence](ingest/README.md#evidence-10-december-2026-t-28-integrated-build-seed-42)). Reservation reconciliation is implemented in [T-29 #62](https://github.com/shelfwise-medical/shelfwise-db/issues/62), including the all-held case fixed in [PR #117](https://github.com/shelfwise-medical/shelfwise-db/pull/117). The updated full integrated answer key has 17 shortage products, 9 cold-chain shortages, 827 deficit units and insulin short by 40 packs; the small key has 8 products and 378 deficit units. See the [current decision record](docs/decision-record.md) and [30/30 small/full checks](integrity/tests-t29.out).

## Architecture decision

**Local-first.** The operational database is **SQLite** on a machine inside the warehouse, so receiving, picking and the cold-room sensors keep working when the internet is down. A cold chain must never depend on a network connection: if the database were in the cloud, an outage would stop the temperature readings and the quarantine trigger at the same time.

A **nightly Parquet export** is **proposed** for historical reporting, if performance testing justifies it. A Parquet reporting snapshot is **not** a verified operational SQLite backup. A separate, consistent SQLite backup **and tested restore procedure** must be designed before recovery claims can be made. Neither export scheduling nor backup/restore has been demonstrated in this project yet.

**Measured engine decision (T-34):** retain local SQLite with WAL, a 5000 ms per-connection busy timeout and BEGIN IMMEDIATE for read-then-write transactions. The tested four-process workload (three writers and one reader) recorded zero lock errors in 3,906 attempts and 388 committed writes/s in the selected configuration. One writer at a time, local disk and untested backup/restore remain limitations. See [concurrency evidence](concurrency/README.md) and the [decision record](docs/decision-record.md).

**Stock design (T-33):** retain calculated stock from the movement ledger rather than a second stored balance. The measured pooled read medians were 30.5 ms and 6.4 ms, respectively; the stored design adds write cost and storage. A/B answer equivalence was rechecked after PR #117; timings were not repeated. See the [final benchmark](docs/benchmarks/Plan%26Report/benchmark_t33_report.md).

## Team and roles

**Product Owner:** Roberto Navia Guillen · **Process keeper:** Leviscus Njeru · **Pod 16 lead:** Erick Liebisch · **Pod 06 lead:** Anshpreet Singh.

| Role / delivered contribution | Member | Instructions |
|---|---|---|
| Governance, tracking, review, evidence, fair documentation | Leviscus Njeru | [team/leviscus.md](team/leviscus.md) |
| Schema, ER diagram, 3NF and rejection tests | Erick Liebisch | [team/erick.md](team/erick.md) |
| Generator, ingestion, reliability, engine decision and video | Roberto Navia Guillen | [team/roberto.md](team/roberto.md) |
| Atomic picking, lifecycle and FEFO | Anshpreet Singh | [team/anshpreet.md](team/anshpreet.md) |
| Cold-chain policy, quarantine and recall queries | Chengpu Li | [team/chengpu.md](team/chengpu.md) |
| Named queries, index and injection proof | Smit Vekariya | [team/smit.md](team/smit.md) |
| Calculated-vs-stored benchmark, presentation proof | Chanbopha Rin | [team/chanbopha.md](team/chanbopha.md) |
| Datasette views, fair mode and refined interface | Ian Okach | [team/ian.md](team/ian.md) |

**Sprint plan:** [docs/sprint-plan.md](docs/sprint-plan.md) · **[Live Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1)** · [Sprint 1 issues and evidence index](docs/coordination/sprint1-issue-plan.md) · **[Backlog (T-xx work packages)](docs/backlog.md)** · [Requirements (Module 7 plan)](docs/requirements.md) · [Charter](docs/charter.md) · [Project report](docs/report.md) · [9 December integration handover](docs/meetings/2026-12-09.md)

## Final delivery plan and status — 22 December 2026

The 14 December feature freeze protected the fair presentation. The 17 December fair is complete; Ian's post-fair interface refinement ([PR #123](https://github.com/shelfwise-medical/shelfwise-db/pull/123)) and the 21 December recorded pitch ([PR #124](https://github.com/shelfwise-medical/shelfwise-db/pull/124)) are merged. This documentation close-out makes no further code or schema changes.

**Technologies:** Python and uv for deterministic synthetic CSV data and ingestion; SQLite for SQL, constraints and triggers; Datasette with parameterized canned queries and HTML/CSS/JavaScript. No custom React app or separate database server is needed.

| Workbook must-have | Owner(s) | Planned milestone | Delivered evidence |
|---|---|---|---|
| 1. Embedded schema and enforced relationship | Erick | 13 Dec | [Schema/ER](schema/er-diagram.md), [67/67 constraint checks](schema/tests-output.txt) |
| 2. Reproducible, idempotent ingestion | Roberto | 10 Dec | [T-28 pipeline](ingest/README.md), deterministic seed 42, small/full and replay receipts |
| 3. Measured index proof | Smit | 12 Dec | [Full dataset plans and interleaved timings](docs/benchmarks/IndexProof/index-proof-full.txt) |
| 4. Bound parameters and injection demonstration | Smit | 12 Dec | [Named queries](queries/queries.sql), [9/9 checks](docs/benchmarks/Injection/injection-small.txt) |
| 5. Integrity and automation | Chengpu, Anshpreet, Erick | 12–13 Dec | [Cold-chain and lifecycle evidence](docs/evidence.md), [atomic picking](integrity/tests-t30.out) |
| 6. Evaluation | Chanbopha, Smit, Roberto | 13 Dec | [Measured stock decision](docs/benchmarks/Plan%26Report/benchmark_t33_report.md), [concurrency/reliability](docs/evidence.md) |
| 7. Reliability and reachable interface | Roberto, Ian | 13 Dec | [Reliability](ingest/evidence/reliability-small-2026-12-10.txt), [Datasette](interface/README.md), [demo video](demo/video/shelfwise-demo.mp4) |

These are the seven architecture criteria from the syllabus, not seven separate points. The implementation and evidence are delivered; formal acceptance status is recorded separately in the [evidence index](docs/evidence.md) and [final backlog reconciliation](docs/backlog.md#final-submission-reconciliation--22-december-2026). See the [contribution record](docs/team.md).

**Fair roles:** Anshpreet opens and plays the picker; Leviscus narrates the sensor incident, plays the planner and closes; Erick plays receiving; Roberto plays quality; Chengpu explains architecture and triggers; Smit explains the ER/data model; Chanbopha presents proof numbers and manages slides/time; Ian drives the demo. See the [current playbook](docs/playbook.md).

| Date | Plan | Responsibility |
|---|---|---|
| 14 Dec | Feature freeze; initial rehearsal | Team |
| 15 Dec | Fresh-clone verification (T-47); online rehearsal at 19:00 | Roberto; Ian and team |
| 16 Dec | Documentation and individual reflections | Leviscus and team |
| 17 Dec | Table fair | Team |
| 21 Dec | Record final pitch / live interface video; merge after interface refinements | Team, Ian and Roberto |
| 8 Jan 2027, 23:55 | Submit portfolio and project URLs individually in ILIAS (Ulno, 20 Dec) | Each member |

See the [sprint plan](docs/sprint-plan.md).

**Demo video:** [demo/video/shelfwise-demo.mp4](demo/video/shelfwise-demo.mp4) (9 minutes, 41 MiB): the full pitch with the slides and the live interface.

**Cut list / limitations:** no real sensor hardware, authenticated accounts, multi-warehouse support, automated purchasing, prices/payments, transport/returns, customer portal, custom mobile app, actual patient data or regulatory forms. The demo pick form records a movement rather than invoking the full order transition; the database implementation of atomic picking is separate. Historical export and tested backup/restore are not delivered. The [charter](docs/charter.md#agreement) records the cut list as Roberto's Product Owner decision on 17 December (PR #122).

**Data location:** generated CSVs are in `data/raw/`; `shelfwise.db` is a local generated database. The isolated full fair dataset is generated in `data/demo/` by `demo/prepare.py`. Do not commit generated databases or raw datasets. See the rebuild commands below and the [fair reset instructions](docs/playbook.md).

**Local-first examples:** GoToSocial removes the mandatory external database/cache stack by using embedded SQLite by default; Chatto uses embedded NATS JetStream instead of a separate database. Both simplify deployment but trade away parts of a multi-service architecture ([requirements, Appendix B](docs/requirements.md)).

**Evidence and AI:** [fair evidence index](docs/evidence.md), [engineering decisions](docs/decision-record.md), [contributions](docs/team.md), [AI verification log](docs/ai-log.md). AI assisted implementation and documentation; individual members record the actual suggestions, corrections and verification. All eight members have at least one entry in the log.

## How we work

- **Everyone commits their own work** from their own GitHub account. The commit history is part of our evidence of who did what.
- **Work on a branch, merge with a pull request.** Use a branch per task (`<your-name>/<task>`, e.g. `roberto/generator`) and open a pull request; you can merge it yourself once your work runs. No approval is required.
- **Weekly review:** Roberto reviews everyone's merged work every week before the Monday meeting and raises problems there or in the pull request.
- **Small, clear commits** with messages that say what changed.
- **Never commit databases, generated data or secrets** (`*.db`, `*.csv` outputs, `*.parquet`, `.env`). Commit only the scripts that build them; anyone must be able to rebuild everything from the repo.
- **Every claim needs evidence:** a script, its output, a query plan or a measurement.

## Repository layout

```
shelfwise-db/
├── README.md
├── docs/                 ← project documentation
│   ├── ai-log.md         ← shared AI verification log
│   └── benchmarks/       ← benchmark implementation and evidence
│       ├── Implementation/ ← Python and SQL scripts
│       ├── Evidence/       ← raw results and verification outputs
│       └── Plan&Report/    ← plans, baselines and reports
├── team/                 ← individual team responsibilities
├── schema/               ← tables, constraints and ER diagram
├── generator/            ← seeded data generator
├── ingest/               ← idempotent data ingestion
├── integrity/            ← triggers and integrity rules
├── concurrency/          ← concurrent writers test (T-34)
├── queries/              ← shortage query and indexes
└── interface/            ← Datasette setup and demo
```

### Benchmark documentation

Following the professor's Module 7 workbook, `docs/benchmarks/` is the canonical location for benchmark implementation, plans, timings, reports and verification evidence.

See the [benchmark folder](docs/benchmarks/) and the [preliminary benchmark report](docs/benchmarks/Plan%26Report/benchmark_report.md).

### Shared AI assistance and verification log

All team members contribute their own dated and individually attributed entries to the shared [AI log](docs/ai-log.md).

Each entry documents the AI suggestion, what was wrong or uncertain, what was corrected or rejected, and the evidence used to verify the result.

Personal learning reflections remain in individual portfolios.


## Rebuild everything

From a fresh clone (Python 3.14 and `uv` installed):

```bash
uv sync
uv run python generator/generate.py          # raw files in data/raw/ (add --full for ~118,000 movements)
uv run python ingest/ingest.py --rebuild     # shelfwise.db from schema/schema.sql + integrity/cold-chain.sql, then data/raw/
```

These three commands build the integrated database (T-28): every trigger is installed before the load, so the sensor file opens the quarantine holds (11 small, 96 full, one audit row each) and the first query shows the insulin shortage of 40. Running `ingest/ingest.py` again rejects 0 rows and changes nothing; `uv run python ingest/check.py` (add `--full`) proves both (see [ingest/README.md](ingest/README.md)).

Start the Datasette dashboard with:

```powershell
uv run datasette shelfwise.db -m interface/metadata.yml --static assets:interface/static --host 127.0.0.1 --port 8001
```

Open `http://127.0.0.1:8001/shelfwise`. See [interface instructions](interface/README.md) and the [final evidence index](docs/evidence.md) for the verified scope and remaining acceptance documentation.
