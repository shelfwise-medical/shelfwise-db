# Requirements: one-page plan

Back to the [README](../README.md) · [Backlog](backlog.md) · [Sprint plan](sprint-plan.md)

**Presentation (table fair): Thursday 17 December 2026.** Dates below are the ones **we** chose; if a date moves, we change it here and say why in the meeting notes (the "Plan" point is graded on following *or revising* this plan).

## The seven must-haves (syllabus, Final Project Requirements)

| # | Must-have | How ShelfWise meets it | Owner | Items | Date |
|---|---|---|---|---|---|
| 1 | **Embedded database with a real schema** | SQLite file `shelfwise.db`, 10 `STRICT` tables with foreign keys (`schema/schema.sql`), ER diagram | Erick | T-05 | v1 done 26 Nov; v2 Sat 5 Dec |
| 2 | **Real-world data ingestion** | Seeded generator writes the raw files; `ingest.py` loads them reproducibly with `UPSERT`, twice without duplicates | Roberto | T-07, T-08, T-09 | Mon 7 Dec |
| 3 | **Measured indexing proof** | Baseline plan and timing of the first query on 117,993 movements, then one index with before/after plan and timing | Smit | T-15 (baseline), Sprint 3 (index) | Mon 7 Dec / Mon 14 Dec |
| 4 | **Parameterization and security** | Every query with external input uses `?` / named parameters; an injection self-test shows a string-built version is injectable | Smit (queries), Ian (interface) | Sprint 3 | Mon 14 Dec |
| 5 | **Integrity and automation at the edge** | `CHECK`s and foreign keys; triggers: no negative stock, allowed status transitions, excursion → quarantine, audit trail | Anshpreet, Chengpu, Erick | T-05, T-06, T-10 to T-13 | Mon 7 Dec |
| 6 | **Evaluation** | Plans, timings (median of 5), storage size, double-run counts, benchmark of calculated vs. stored stock | Chanbopha, Smit | T-15 to T-17, Sprint 3 | Mon 7 Dec / Mon 14 Dec |
| 7 | **Reliability and a reachable interface** | Datasette with the first query as a canned query; the ingestion skips a corrupt or missing row and reports it instead of crashing | Ian (interface), Roberto (ingestion) | T-18, Sprint 3 | Sat 5 Dec / Mon 14 Dec |

## Module 7 documents

| Document | Content | Owner | Date |
|---|---|---|---|
| `docs/team.md` | Roles, pod leads, Product Owner, process keeper, who built/tested/reviewed/presented what | Leviscus | Fri 4 Dec |
| `docs/charter.md` | Organisation, actors, workflows with states, 5-8 use cases as named queries, the slice, where the data lives, the cut list | Roberto | Sat 5 Dec |
| `docs/requirements.md` | This page | Roberto | Thu 3 Dec |
| `docs/backlog.md` | Work packages with delivery, owner and acceptance | Roberto | Thu 3 Dec |
| `docs/ai-log.md` | What an AI produced, what was wrong, what we changed, evidence (at least one rejected suggestion each) | Leviscus collects, everyone writes | Mon 7 Dec, then ongoing |
| `docs/benchmarks/` | Plan outputs and timings | Smit, Chanbopha | Mon 7 Dec / Mon 14 Dec |
| `docs/demo-plan.md` | Table setup, fallback video, who presents and answers what | Ian | v0 Mon 7 Dec, final Mon 14 Dec |
| `docs/report.md` | Projektbericht: story and contributions; schema; ingestion; queries and index evidence; security, integrity and evaluation | Leviscus (editor), each owner writes their section | Mon 14 Dec |
| `README.md` | Rebuild in three commands; no `.db`, credentials or personal data in Git | Leviscus | Mon 14 Dec |
| `Reflections/ref07.md` | In each member's own portfolio | Everyone | Wed 16 Dec |

## Proposed Module 7 roles (to confirm in `docs/team.md`)

- **Product Owner** (what and why): Roberto, who wrote the story and the ticket.
- **Process keeper** (stand-up, board, commit watch): Leviscus, already coordinating.
- **Pod leads:** Pod 16 (Leviscus, Erick, Ian, Chanbopha, Roberto): Erick · Pod 06 (Anshpreet, Chengpu, Smit): Anshpreet.

## Where our repository differs from the brief's skeleton

The brief suggests `schema.sql`, `ingest.py`, `queries.sql` and `app.py` at the root. We keep them in role folders (`schema/`, `generator/`, `queries/`, `interface/`) so each owner's work stays in one place; the README's rebuild section lists the exact paths.

## Appendix B: systems that broke the classic stack

**GoToSocial** removed the separate database server, cache and job queue by shipping one binary with SQLite inside, trading away easy horizontal scaling and many concurrent writers for a server one person can install, back up and run; **Chatto** removed the reverse proxy and the external database by serving its own frontend from one executable with NATS JetStream embedded, trading away independent scaling of each part for the same gain in simplicity. ShelfWise makes the same bet for one warehouse: one SQLite file that keeps working when the internet is down, and our T-34 test measures where that bet stops holding (several writers at once).
