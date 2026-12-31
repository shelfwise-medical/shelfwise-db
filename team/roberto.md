# Roberto Navia Guillen: Data generator

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you produce the data everyone tests against. It must be **reproducible** (same seed, same data on every machine) and **interesting** (it has to contain the shortages, expiring batches and excursions the story is about).

**You work with:** Erick (your data must fit his schema), Smit (the first query must find your shortages), Chengpu (sensor readings and the excursion).

## Presentation (Thu 17 Dec): your part

The [playbook](../docs/playbook.md) is the director: it says who says what, who clicks what and what the screen must show, minute by minute.

| | |
|---|---|
| **Your role** | Quality manager |
| **Your lines** | 5:00 to 6:10 (Erick refused, destruction, close as destroyed, tetanus release room by room, audit trail) |
| **Good questions for you** | What was the hardest part? Why SQLite and not a server database? |

- If the round is late at 5:40, skip the tetanus release and go straight to the audit trail.
- Check before the fair that the PR with the playbook, slides and forms is merged and the frozen `main` runs on the demo laptop.

**Everyone, in this order:**

1. Read the [playbook](../docs/playbook.md) by **Sat 12 Dec** and say your lines aloud once with a timer. Use your own words, but keep every number.
2. Come to **rehearsal 1 (Mon 14 Dec)** and **rehearsal 2 (Tue 15 Dec, 19:00, online)**. Our slot is 15 minutes: 10 minutes of pitch plus 5 minutes of questions, on a hard clock. In rehearsal 2 we run the whole 15 minutes twice, once with a deliberate failure.
3. If something breaks at the table: say "that is a bug, here is what you would see", Ian shows the plan B screenshot, and you carry on. No video at the table.
4. **Portfolio:** individually submit the direct personal portfolio and final project repository URLs in ILIAS by **Fri 8 Jan 2027, 23:55** (Ulno's 20 Dec announcement supersedes the earlier 9 Jan planning date). Verify `ulno` has read access to both and the linked video. Link the final project reflection in `docs/team.md` (T-49).


## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-28 | Integrated build: `ingest.py --rebuild` with every trigger; `ingest/check.py` small and full | Fri 11 |
| T-34 | Concurrency test and engine decision with numbers | Sat 12 |
| T-35 | Reliability: missing file, corrupt row, cut-off line | Sat 12 |
| T-45 | Mid-sprint review Sun 13, acceptance review Mon 14, cut list confirmation, Appendix B sentence | Sun 13 / Mon 14 |
| Report | Story and contributions (with Leviscus), ingestion, concurrency and reliability | Sun 13 |
| T-47 | Fresh-clone verification of the frozen `main` | Tue 15 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-00 | Merge generator v1.1 (closes #9): pick movements for picked/packed orders, expiry after the reference date, fresh-clone evidence | Merged | Thu 3 Dec |
| T-24 | Merge `docs/requirements.md`, `docs/backlog.md` and this Sprint 2 plan | Merged | Thu 3 Dec |
| T-23 | `docs/charter.md` as Product Owner: organisation, actors, workflows with states, use cases as named queries, the slice, where the data lives, the cut list | Merged; the team agrees on the cut list | Sat 5 Dec |
| T-07 | Generator also writes the dataset as CSV files in `data/raw/` | Same seed gives identical files | Sun 6 Dec |
| T-08 | `ingest.py`: loads `data/raw/` with bound parameters and `UPSERT` on the natural keys | Running it twice gives the same row counts (output committed) | Mon 7 Dec |
| T-09 | Generator on Erick's schema v2 | Internal checks PASS, small and full | Mon 7 Dec |
| T-25 | Weekly review of every merged package | Notes in each Sprint 2 issue before Monday | Sun 6 Dec |
| T-22 | One AI-log entry | Entry in `docs/ai-log.md` | Mon 7 Dec |

## Step 0: get set up (first day)

1. You created the **shelfwise-medical** organization, so you already have access.
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c roberto/sprint-1
   ```
3. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request.
   - [x] I have read this file and the [sprint plan](../docs/sprint-plan.md), and I can push to the repo.
4. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

1. **`uv` project:** run `uv init`, add the dependencies we will need (`datasette`, `duckdb`), commit `pyproject.toml`, `uv.lock` and a `.python-version` with 3.14. Merge this **first**, so everyone can run `uv sync`.
2. **`.gitignore` additions** (if not there yet): `*.db`, `*.db-wal`, `*.db-shm`, `*.parquet`, `generator/output/`.
3. **`generator/generate.py` v1:** a small seeded dataset (for example 20 products, 50 batches, 1,000 movements, 200 order lines) that loads into Erick's schema v1. Use `random.seed(42)` and `executemany` with `?` parameters.
4. **Design the "interesting" parts** (written down in `generator/README.md`, built in Sprint 2): which products will be short, which batches expire soon, when the cold-room excursion happens.

## Definition of done for Sprint 1

- `uv sync` works on a fresh clone.
- `uv run python generator/generate.py` builds `shelfwise.db` from `schema/schema.sql` and prints row counts per table.
- Running it twice gives the same row counts (reproducible).
