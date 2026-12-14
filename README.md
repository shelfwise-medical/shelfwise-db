# ShelfWise Medical: Inventory, Cold Chain and Order Fulfilment

Final project for the **Databases** course at HSBI (Prof. Ulrich Norbisrath, winter semester 2026/27). **Presentation: Thursday, 17 December 2026.**

ShelfWise Medical is a **fictional** regional distribution warehouse for medical supplies. Every person and company in this project is invented.

## The story

**ShelfWise Medical** is a regional distribution warehouse in Bielefeld that supplies pharmacies, clinics and doctors' practices across Ostwestfalen-Lippe. About a third of its products are **cold-chain goods**: vaccines, insulin and biologics that must stay between **2 °C and 8 °C** from the moment they arrive until the moment they leave.

On a Saturday in March, the compressor of cold room 2 failed. The temperature climbed to 14 °C and stayed above 8 °C for about four hours before anyone noticed. On Monday morning a picker shipped 40 packs of insulin from that room to a clinic, because the system still listed them as available. The quality manager, **Roberto**, had to recall the whole batch, call every customer and report the incident to the authorities.

The inventory planner, **Leviscus**, has a second problem. The planning spreadsheet counts what is on the shelf, but not what is already reserved for other orders, what has expired, or what is in quarantine after a temperature excursion. Twice this quarter a hospital order could not be filled, and Leviscus only found out when **Anshpreet**, the warehouse picker, reported an empty shelf.

Their question to us: *"Can the database refuse to ship what is not safe to ship, and tell us what we are short of before an order fails?"*

Full story and cast: [docs/story.md](docs/story.md)

## The first query

> *"Which products have insufficient **safe available stock** to fulfil outstanding customer orders, and how much more is needed?"*
>
> **Working definition:** determine eligible lot/location stock first, then subtract applicable active reservations without double-counting expired or quarantined units. [Decision record](docs/decision-record.md) records strict expiry, allocated-only reservations and room-level holds as agreed rules. [Current query and worked example](queries/definitions.md) implement those physical-stock and reservation filters. Independent pre-quarantine and manual split-room hold checks passed. The SQLite cold-chain implementation is merged ([PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), following [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56)). Explicit pre-load activation and CSV ingestion tests confirmed 11/96 holds and a 40-unit insulin shortage on both datasets ([verification receipt](integrity/tests-cold-chain-integrated.out)). Since [T-28 #61](https://github.com/shelfwise-medical/shelfwise-db/issues/61) the normal rebuild installs the cold-chain triggers and reproduces the same result ([ingest evidence](ingest/README.md#evidence-10-december-2026-t-28-integrated-build-seed-42)). Reservation coverage ([T-29 #62](https://github.com/shelfwise-medical/shelfwise-db/issues/62)) remains outstanding.

## Architecture decision

**Local-first.** The operational database is **SQLite** on a machine inside the warehouse, so receiving, picking and the cold-room sensors keep working when the internet is down. A cold chain must never depend on a network connection: if the database were in the cloud, an outage would stop the temperature readings and the quarantine trigger at the same time.

A **nightly Parquet export** is **proposed** for historical reporting, if performance testing justifies it. A Parquet reporting snapshot is **not** a verified operational SQLite backup. A separate, consistent SQLite backup **and tested restore procedure** must be designed before recovery claims can be made. Neither export scheduling nor backup/restore has been demonstrated in this project yet.

We will **measure concurrent writes** (sensors, clerks, pickers). If `database is locked` happens too often, that is our measured reason to move the operational database to PostgreSQL on-premises.

## Team and roles

| Role | Member | Instructions |
|---|---|---|
| Coordination & documentation | Leviscus Njeru | [team/leviscus.md](team/leviscus.md) |
| Data model | Erick Liebisch | [team/erick.md](team/erick.md) |
| Data generator | Roberto Navia Guillen | [team/roberto.md](team/roberto.md) |
| Integrity & transactions: order lifecycle | Anshpreet Singh | [team/anshpreet.md](team/anshpreet.md) |
| Integrity & transactions: cold chain | Chengpu Li | [team/chengpu.md](team/chengpu.md) |
| Queries & indexes | Smit Vekariya | [team/smit.md](team/smit.md) |
| Benchmark (our measured decision) | Chanbopha Rin | [team/chanbopha.md](team/chanbopha.md) |
| Interface & demo | Ian Okach | [team/ian.md](team/ian.md) |

**Sprint plan:** [docs/sprint-plan.md](docs/sprint-plan.md) · **[Live Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1)** · [Sprint 1 issues and evidence index](docs/coordination/sprint1-issue-plan.md) · **[Backlog (T-xx work packages)](docs/backlog.md)** · [Requirements (Module 7 plan)](docs/requirements.md) · [Charter](docs/charter.md) · [Report skeleton](docs/report.md) · [9 December integration handover](docs/meetings/2026-12-09.md)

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

Open `http://127.0.0.1:8001/shelfwise`. See [interface instructions](interface/README.md) and the [Sprint 2 review](docs/meetings/2026-12-07.md) for the verified scope and remaining blockers.
