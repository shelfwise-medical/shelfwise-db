# Chanbopha Rin: Benchmark (our measured decision)

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you run the measurement that defends our main design decision. The professor grades decisions defended with numbers, so this is the evidence the presentation will lean on.

**The decision:** how do we know the current stock?
- **Design A, calculate:** sum all stock movements every time we ask (always correct, nothing duplicated, slower to read).
- **Design B, store:** keep a `stock` table that a trigger updates on every movement (instant to read, slower to write, duplicated data).

This is Module 5 (normalized vs. denormalized) and Module 4 (trigger cost) applied to our project.

**You work with:** Smit (his first query is what you time), Roberto (data volume), Anshpreet (the trigger in design B).

## Presentation (Thu 17 Dec): your part

The [playbook](../docs/playbook.md) is the director: it says who says what, who clicks what and what the screen must show, minute by minute.

| | |
|---|---|
| **Your role** | Slides, time and proof |
| **Your lines** | 8:15 (slide 8: the shortage query and the proof numbers) |
| **Good questions for you** | Calculated or stored stock? Team decision: calculated (design A). Answer: "We measured both. Stored reads almost 5 times faster (30 ms to 6 ms) and costs 6 to 14% more per write. We kept calculated: it can never disagree with its history, which matters for medicines, and with the covering index 30 ms is already instant. Stored is ready if the volume grows." Reasons in section 6 of your [T-33 report](../docs/benchmarks/Plan%26Report/benchmark_t33_report.md). |

- Drive the slide laptop (Screen 1): `docs/slides/shelfwise-fair.pptx` (PDF copy beside it). Slide 3 stays on screen during the live demo.
- Keep time with signals the speakers can see: 1:00 (problem over), 3:30 (story 1 over), 6:30 (stories over), 9:00 (closing). Agree the signal at rehearsal 1.
- Write the time of each round in the rehearsal notes.

**Everyone, in this order:**

1. Read the [playbook](../docs/playbook.md) by **Sat 12 Dec** and say your lines aloud once with a timer. Use your own words, but keep every number.
2. Come to **rehearsal 1 (Mon 14 Dec)** and **rehearsal 2 (Tue 15 Dec, 19:00, online)**. Our slot is 15 minutes: 10 minutes of pitch plus 5 minutes of questions, on a hard clock. In rehearsal 2 we run the whole 15 minutes twice, once with a deliberate failure.
3. If something breaks at the table: say "that is a bug, here is what you would see", Ian shows the plan B screenshot, and you carry on. No video at the table.
4. **Portfolio:** individually submit the direct personal portfolio and final project repository URLs in ILIAS by **Fri 8 Jan 2027, 23:55** (Ulno's 20 Dec announcement supersedes the earlier 9 Jan planning date). Verify `ulno` has read access to both and the linked video. Link the final project reflection in `docs/team.md` (T-49).


## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-33 | Final benchmark of both stock designs under the final rules (after T-29), with a recommendation | Sun 13 |
| Report | Benchmark part of the evaluation section | Sun 13 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-26 | Tick the setup checkbox below (Step 0) | Merged | Thu 3 Dec |
| T-16 | **Prediction first:** write your numerical prediction (read time, write cost, storage) for calculated vs. stored stock **before** measuring | Committed in `docs/benchmark.md`, dated before T-17 | Thu 3 Dec |
| T-17 | **Both designs and first timings** on the full dataset (`generate.py --full`): A sums movements, B keeps a stock table updated by a trigger | Median and min-max of 5 interleaved runs in `docs/benchmarks/` | Mon 7 Dec |
| T-22 | One AI-log entry | Entry in `docs/ai-log.md` | Mon 7 Dec |

## Step 0: get set up (first day)

1. Accept the invitation to the **shelfwise-medical** organization on GitHub (check your email or github.com/notifications).
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c chanbopha/sprint-1
   ```
3. Install [uv](https://docs.astral.sh/uv/) if you don't have it (same tool as in our portfolios).
4. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request. This proves your access works and starts your commit history.
   - [X] I have read this file and the [sprint plan](../docs/sprint-plan.md), and I can push to the repo.
5. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

Write `benchmark/plan.md` with:

1. **The two designs** in a few sentences each, and which tables each needs.
2. **What you will measure:** read time of the first query, write cost (time to insert 10,000 movements with and without the trigger), and storage (`dbstat`, as in Module 5).
3. **How you will measure:** warm-up run, at least 5 interleaved runs, median and min-max spread (as in Modules 5 and 6a).
4. **Your prediction:** which design wins at reading, which at writing, and by how much. Write it down **before** measuring; being wrong is a finding.

## Definition of done for Sprint 1

- `benchmark/plan.md` merged and agreed at the Monday meeting.
