# Smit Vekariya: Queries & indexes

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you own the project's **first query**, the one the whole story is about, and you make it fast with indexes you can justify with query plans and timings.

**You work with:** Erick (tables), Roberto (the data must contain shortages for your query to find), Chanbopha (your query is what the benchmark times), Ian (it becomes the main view in Datasette).

## Presentation (Thu 17 Dec): your part

The [playbook](../docs/playbook.md) is the director: it says who says what, who clicks what and what the screen must show, minute by minute.

| | |
|---|---|
| **Your role** | Geek time, part 2 |
| **Your lines** | 7:45 to 8:15 (slides 6 and 7: the ER model, 14 tables with one deliberate exception to third normal form) |
| **Good questions for you** | How do you know the numbers are right? Also indexes and the injection test. |

- Stay inside 30 seconds: the data model. Chanbopha follows with the proof numbers.
- Be ready to show the shortage query in `queries/` if asked.

**Everyone, in this order:**

1. Read the [playbook](../docs/playbook.md) by **Sat 12 Dec** and say your lines aloud once with a timer. Use your own words, but keep every number.
2. Come to **rehearsal 1 (Mon 14 Dec)** and **rehearsal 2 (Tue 15 Dec, 19:00, online)**. Our slot is 15 minutes: 10 minutes of pitch plus 5 minutes of questions, on a hard clock. In rehearsal 2 we run the whole 15 minutes twice, once with a deliberate failure.
3. If something breaks at the table: say "that is a bug, here is what you would see", Ian shows the plan B screenshot, and you carry on. No video at the table.
4. **Portfolio:** individually submit the direct personal portfolio and final project repository URLs in ILIAS by **Fri 8 Jan 2027, 23:55** (Ulno's 20 Dec announcement supersedes the earlier 9 Jan planning date). Verify `ulno` has read access to both and the linked video. Link the final project reflection in `docs/team.md` (T-49).


## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-29 | Reservations on stock that became unsafe (the 50 reserved / 30 eligible case): rule, query fix, test | Fri 11 |
| T-31 | Index proof: plan before/after and median of 5 timings, full dataset | Sat 12 |
| T-32 | Injection self-test with committed output | Sat 12 |
| T-40 | `queries/queries.sql` with every named query UC1 to UC7 | Sun 13 |
| Report | Queries and index evidence section; injection part of security | Sun 13 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-02 | **Record decision B** (already agreed with Anshpreet): eligible only if `expiry_date > :as_of_date` | Row in `docs/decision-record.md` marked *agreed*; `queries/definitions.md` updated | Thu 3 Dec |
| T-14 | **Apply decisions A and B** in `queries/first-query.sql` (your 2-line change) once generator v1.1 is merged | Small dataset: product 2 short by 32, product 7 by 50, product 8 by 20 (the generator's answer key; Roberto already checked that your 2-line change gives exactly this) | Fri 4 Dec |
| T-15 | **Baseline proof:** `EXPLAIN QUERY PLAN` and median of 5 timings of the first query on the **full** dataset (`generate.py --full`), before adding indexes | Output in `docs/benchmarks/` | Mon 7 Dec |
| T-22 | One AI-log entry | Entry in `docs/ai-log.md` | Mon 7 Dec |

## Step 0: get set up (first day)

1. Accept the invitation to the **shelfwise-medical** organization on GitHub (check your email or github.com/notifications).
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c smit/sprint-1
   ```
3. Install [uv](https://docs.astral.sh/uv/) if you don't have it (same tool as in our portfolios).
4. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request. This proves your access works and starts your commit history.
   - [x] I have read this file and the sprint plan, and I can push to the repo.
5. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

1. **Define "safe available stock" precisely** in `queries/definitions.md`:
   > safe available stock = on hand − allocated to other orders − quarantined − expired

   For each term, say which table and which condition it comes from (e.g. "expired = `batch.expiry_date` < today"). Which orders count as *outstanding* (which statuses)?
2. **A worked example by hand:** 1 product, 3 batches (one expired, one quarantined, one fine), 2 orders. Compute the shortage on paper. In Sprint 2 the query must give the same number.
3. **First draft of the first query** in `queries/first-query.sql`: it does not need to run yet; it shows the joins and the shortage calculation.
4. Check with Erick that schema v1 has everything your definition needs.

## Definition of done for Sprint 1

- `queries/definitions.md` and the worked example merged and agreed at the Monday meeting.
- The first-query draft is in the repo.
