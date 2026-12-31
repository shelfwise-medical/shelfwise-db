# Chengpu Li: Integrity & transactions (cold chain)

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you turn the story's incident into rules the database enforces by itself: when a cold room leaves 2 to 8 °C, every batch in it goes into quarantine and can no longer be picked. You share the integrity work with Anshpreet, who handles the order lifecycle.

**You work with:** Erick (tables), Roberto (sensor readings and the excursion in the data), Anshpreet (a quarantined batch can never be allocated).

## Presentation (Thu 17 Dec): your part

The [playbook](../docs/playbook.md) is the director: it says who says what, who clicks what and what the screen must show, minute by minute.

| | |
|---|---|
| **Your role** | Geek time, part 1 |
| **Your lines** | 6:30 to 7:45 (slides 4 and 5: architecture, then the triggers with the code on screen) |
| **Good questions for you** | Show us the code or the architecture. What if the sensor stops sending? |

- Your message: everything the audience saw refused or allowed was decided by the database itself, not by the interface.
- Be ready to open `integrity/cold-chain.sql` if the professor asks to see the real code.

**Everyone, in this order:**

1. Read the [playbook](../docs/playbook.md) by **Sat 12 Dec** and say your lines aloud once with a timer. Use your own words, but keep every number.
2. Come to **rehearsal 1 (Mon 14 Dec)** and **rehearsal 2 (Tue 15 Dec, 19:00, online)**. Our slot is 15 minutes: 10 minutes of pitch plus 5 minutes of questions, on a hard clock. In rehearsal 2 we run the whole 15 minutes twice, once with a deliberate failure.
3. If something breaks at the table: say "that is a bug, here is what you would see", Ian shows the plan B screenshot, and you carry on. No video at the table.
4. **Portfolio:** individually submit the direct personal portfolio and final project repository URLs in ILIAS by **Fri 8 Jan 2027, 23:55** (Ulno's 20 Dec announcement supersedes the earlier 9 Jan planning date). Verify `ulno` has read access to both and the linked video. Link the final project reflection in `docs/team.md` (T-49).


## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-26 | Tick the setup checkbox below | Thu 10 |
| T-04 | Decision D agreed with Erick (30 minutes, who releases, audit row) | Thu 10 |
| T-12, T-13 | Merge PR #56 into PR #16, then PR #16 into `main`: 11 / 96 holds, insulin short by 40, one audit row per hold | Fri 11 |
| T-22 | Your AI-log entry (carried) | Fri 11 |
| T-38 | Incident replay script; `excursion_batches` (UC3) and `recall_trace` (UC4) | Sat 12 |
| Report | Cold-chain part of the security, integrity and evaluation section | Sun 13 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-26 | Tick the setup checkbox below (Step 0) | Merged | Thu 3 Dec |
| T-04 | **Decision D with Erick:** update PR #16 to the schema v1 table names, describe the rules as *proposed*, agree threshold, minimum duration and release with Erick, then merge | PR #16 merged; row in `docs/decision-record.md` marked *agreed* | Fri 4 Dec |
| T-03 | **Decision C with Erick:** whole batch or only the stock in the affected room (see Erick's file) | Row marked *agreed* | Fri 4 Dec |
| T-12 | **Excursion trigger:** an `INSERT` into `sensor_reading` outside the agreed range quarantines the affected stock | On the generated data: 11 batches quarantined (small), 96 (full); the Monday insulin order becomes short by 40 | Mon 7 Dec |
| T-13 | **Audit trail:** every batch status change writes an audit row (old, new, who, when) | Test: quarantine and release each leave one audit row | Mon 7 Dec |
| T-22 | One AI-log entry | Entry in `docs/ai-log.md` | Mon 7 Dec |

## Step 0: get set up (first day)

1. Accept the invitation to the **shelfwise-medical** organization on GitHub (check your email or github.com/notifications).
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c chengpu/sprint-1
   ```
3. Install [uv](https://docs.astral.sh/uv/) if you don't have it (same tool as in our portfolios).
4. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request. This proves your access works and starts your commit history.
   - [X] I have read this file and the [sprint plan](../docs/sprint-plan.md), and I can push to the repo.
5. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

Sprint 1 is about **rules on paper**. Write `integrity/cold-chain-rules.md` with:

1. **Sensor readings:** what one reading contains (cold room, timestamp, temperature), how often it arrives, and which natural key prevents duplicates when a sensor re-sends (`(location_id, ts)`, like `(sensor_id, ts)` in Module 4).
2. **Excursion:** when exactly is a reading an excursion? Any single reading outside 2 to 8 °C, or only if it lasts a certain time? Decide and justify.
3. **Quarantine:** what happens automatically on an excursion (a trigger sets the batches in that room to `quarantined`), and how the quality manager releases a batch again.
4. **Audit trail:** which changes must be recorded (batch status, stock movements), and what an audit row contains (old value, new value, who, when), as in the Module 4 audit trigger.
5. Give Erick any column these rules need **by Saturday**.

## Definition of done for Sprint 1

- `integrity/cold-chain-rules.md` merged and agreed at the Monday meeting.
- Erick's schema v1 has the columns your rules need.
