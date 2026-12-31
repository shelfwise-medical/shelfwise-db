# Anshpreet Singh: Integrity & transactions (order lifecycle)

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you make the database refuse impossible orders and stock: no negative stock, no skipped order states, no duplicated movements. You share the integrity work with Chengpu, who handles the cold chain.

**You work with:** Erick (your rules run on his tables), Chengpu (the same trigger style), Smit (allocations feed the first query).

## Presentation (Thu 17 Dec): your part

The [playbook](../docs/playbook.md) is the director: it says who says what, who clicks what and what the screen must show, minute by minute.

| | |
|---|---|
| **Your role** | Narrator of the problem minute and warehouse picker |
| **Your lines** | 0:00 to 0:55 (you narrate the whole problem minute on slides 1 and 2: who we are, the failed compressor, the warm insulin that was shipped, "Let's play the same weekend again"), 1:45 to 2:10 (pick list shows HELD, the pick is refused), 4:40 and 4:50 (the new lot first, pick 40 for Practice Gütersloh 3) |
| **Good questions for you** | What did AI do for you? (your own example from `docs/ai-log.md`). Also order rules and first expiring first out. |

- Point at the red error when the pick is refused: that refusal comes from the database, not from the screen.

**Everyone, in this order:**

1. Read the [playbook](../docs/playbook.md) by **Sat 12 Dec** and say your lines aloud once with a timer. Use your own words, but keep every number.
2. Come to **rehearsal 1 (Mon 14 Dec)** and **rehearsal 2 (Tue 15 Dec, 19:00, online)**. Our slot is 15 minutes: 10 minutes of pitch plus 5 minutes of questions, on a hard clock. In rehearsal 2 we run the whole 15 minutes twice, once with a deliberate failure.
3. If something breaks at the table: say "that is a bug, here is what you would see", Ian shows the plan B screenshot, and you carry on. No video at the table.
4. **Portfolio:** individually submit the direct personal portfolio and final project repository URLs in ILIAS by **Fri 8 Jan 2027, 23:55** (Ulno's 20 Dec announcement supersedes the earlier 9 Jan planning date). Verify `ulno` has read access to both and the linked video. Link the final project reflection in `docs/team.md` (T-49).


## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-27 | Review the trigger line of PR #57 with Erick | Thu 10 |
| T-29 | Agree the reservation rule with Smit | Fri 11 |
| T-30 | Atomic picking: `allocated → picked` writes its pick movements in the same transaction, refuses held or expired stock | Fri 11 |
| T-22 | Your AI-log entry (carried) | Fri 11 |
| T-36 | Full lifecycle test and cancellation that puts stock back | Sat 12 |
| T-37 | `fefo_pick_list` (UC2) named query | Sun 13 |
| Report | Integrity part of the security, integrity and evaluation section | Sun 13 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-01 | **Record decision A** (already agreed with Smit): only `allocated` orders reserve stock; `allocated → picked` writes the pick movements in the same transaction. The generator v1.1 already follows it | Row in `docs/decision-record.md` marked *agreed*, with the names of Smit, Roberto and Erick | Thu 3 Dec |
| T-10 | **No negative stock:** `BEFORE INSERT` trigger on `stock_movement` that rejects a pick larger than the stock of that batch in that location (option B of your rules) | Test with the trigger's error committed; the generated data still loads (the generator checks that no movement goes below zero in time order) | Sun 6 Dec |
| T-11 | **Status transitions:** trigger that only allows the transitions in `integrity/order-rules.md` | Test: `created → shipped` rejected, `created → allocated` accepted | Mon 7 Dec |
| T-22 | One AI-log entry | Entry in `docs/ai-log.md` | Mon 7 Dec |

## Step 0: get set up (first day)

1. Accept the invitation to the **shelfwise-medical** organization on GitHub (check your email or github.com/notifications).
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c anshpreet/sprint-1
   ```
3. Install [uv](https://docs.astral.sh/uv/) if you don't have it (same tool as in our portfolios).
4. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request. This proves your access works and starts your commit history.
   - [x] I have read this file and the [sprint plan](../docs/sprint-plan.md), and I can push to the repo.
5. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

Sprint 1 is about **rules on paper**, so the schema can support them. Write `integrity/order-rules.md` with:

1. **The allowed status transitions:** `created → allocated → picked → packed → shipped`. Which jumps are forbidden (e.g. `created → shipped`)? Can an order be cancelled, and from which states?
2. **What "allocated" means:** stock from specific batches is reserved for an order line. Which batches may be allocated (released, not expired), and in which order (FEFO: first expiring, first out)?
3. **Negative stock:** how will we stop it? A `CHECK` on a stock table, or a `BEFORE INSERT` trigger on `stock_movement` that rejects a pick larger than what is there? Write down both options and their trade-off.
4. **Duplicated movements:** which natural key identifies one movement (for example `source_ref`), so a re-sent delivery is absorbed by `UPSERT` instead of counted twice (as in Module 4)?
5. Give Erick any column these rules need **by Saturday**.

## Definition of done for Sprint 1

- `integrity/order-rules.md` merged and agreed at the Monday meeting.
- Erick's schema v1 has the columns your rules need.
