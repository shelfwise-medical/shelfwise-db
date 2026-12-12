# Ian Okach: Interface & demo

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you make the project visible. On 17 December the professor will see our work through your interface and your demo, so you decide what the story looks like on screen.

**You work with:** Smit (the first query becomes the main view), Chengpu (the incident replay), Leviscus (the presentation outline).

## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-41 | Final Datasette: canned queries UC1, UC3, UC4, UC6, UC7 with parameters, screenshots | Sun 13 |
| T-43 | Final demo plan: Appendix E relay order, one part per member, table setup, fallback | Sun 13 |
| T-46 | Rehearsal 1 and the recorded fallback video | Mon 14 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-26 | Tick the setup checkbox below (Step 0) | Merged | Thu 3 Dec |
| T-18 | **First query in Datasette:** a canned query in `interface/metadata.yml` once Smit's T-14 is merged | `uv run datasette shelfwise.db -m interface/metadata.yml` shows the shortage list; screenshot committed | Sat 5 Dec |
| T-19 | **Demo plan v0** in `docs/demo-plan.md`: the Module 7 segments (story, live end-to-end, proof, integrity, discussion) and who presents each; every member gets a part | Merged | Mon 7 Dec |
| T-22 | One AI-log entry | Entry in `docs/ai-log.md` | Mon 7 Dec |

## Step 0: get set up (first day)

1. Accept the invitation to the **shelfwise-medical** organization on GitHub (check your email or github.com/notifications).
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c ian/sprint-1
   ```
3. Install [uv](https://docs.astral.sh/uv/) if you don't have it (same tool as in our portfolios).
4. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request. This proves your access works and starts your commit history.
   - [X] I have read this file and the [sprint plan](../docs/sprint-plan.md), and I can push to the repo.
5. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

1. **Datasette runs:** once Roberto's generator v1 is merged, run `uv run datasette shelfwise.db` and check that every table opens. Write the exact commands in `interface/README.md`.
2. **Plan the views** in `interface/views.md`: the 3 to 5 screens the demo needs, one per person in the story. For example: Jonas's shortage list (the first query), Dr. Hoffmann's quarantined batches, the picker's FEFO pick list, the excursion timeline of cold room 2.
3. **Demo outline v0** (in the same file): the order in which we tell the story in about 15 minutes.

## Definition of done for Sprint 1

- `interface/README.md` with the commands to start Datasette, tested on your machine.
- `interface/views.md` merged and agreed at the Monday meeting.
