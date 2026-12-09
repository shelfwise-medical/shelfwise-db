# Leviscus Njeru: Coordination & documentation

Back to the [README](../README.md) · [Sprint plan](../docs/sprint-plan.md)

**Your role:** you keep the team moving and the evidence in one place. You make sure every decision has a reason and a number, and that anyone can rebuild the project from the repo.

**You work with:** everyone. You run the Monday meetings.

## Sprint 3 tasks (Thu 10 Dec → Mon 14 Dec)

Full details, dependencies and acceptance lines: [backlog](../docs/backlog.md#sprint-3-it-is-integrated-and-measured-thu-10-dec--mon-14-dec). Feature freeze on **Mon 14 Dec**; after that only fixes. Put the package ID in your commits and pull requests.

| ID | Task | Due |
|---|---|---|
| T-42 | `docs/report.md` skeleton with the five Appendix C headings and section owners; final edit Mon 14 | Fri 11 / Mon 14 |
| T-44 | Decision record final (A to D, engine decision, stock design), contributions table, issue-to-evidence links | Mon 14 |
| T-46 | Keep time at rehearsal 1 | Mon 14 |
| T-48 | README final (rebuild in three commands) and rehearsal 2 | Wed 16 |
| T-49 | `Reflections/ref07.md` in your portfolio | Wed 16 |

## Sprint 2 tasks (Thu 3 Dec → Mon 7 Dec)

Full details, acceptance lines and due dates: [backlog](../docs/backlog.md). Put the package ID in your commit messages and pull request titles (e.g. `T-10: negative stock trigger`).

| ID | Task | Done when | Due |
|---|---|---|---|
| T-20 | Write `docs/team.md`: roles (proposed: Product Owner Roberto, process keeper you, pod leads Erick and Anshpreet, see [requirements.md](../docs/requirements.md)) and a contributions table per member: built, tested, reviewed, debugged, presented | Merged and confirmed by every member | Fri 4 Dec |
| T-21 | Put the Sprint 2 issues on the board; record decisions T-01 to T-04 in `docs/decision-record.md` as *agreed* once their owners confirm | Board matches the backlog on Monday | Mon 7 Dec |
| T-22 | Create `docs/ai-log.md` (what the AI produced, what was wrong, what we changed, evidence) and collect at least one entry per member, including one rejected suggestion. Add your own entry too | Every member has an entry | Mon 7 Dec |

## Step 0: get set up (first day)

1. Accept the invitation to the **shelfwise-medical** organization on GitHub (check your email or github.com/notifications).
2. Clone the repo and create your branch:
   ```bash
   git clone https://github.com/shelfwise-medical/shelfwise-db.git
   cd shelfwise-db
   git switch -c leviscus/sprint-1
   ```
3. Install [uv](https://docs.astral.sh/uv/) if you don't have it (same tool as in our portfolios).
4. **Your first commit:** tick the checkbox below in *this* file, commit it from your own account, push your branch and open a pull request. This proves your access works and starts your commit history.
   - [X] I have read this file and the [sprint plan](../docs/sprint-plan.md), and I can push to the repo.
5. From now on: one branch per task and a pull request for every change. You can merge your own pull request once your work runs; Roberto reviews everyone's merged work every week before the Monday meeting.

## Sprint 1 tasks (closed 30 November)

1. **Protect `main` from accidents:** Settings → Rules → Rulesets → block force pushes and deletion of `main` (no approval required: we merge our own pull requests). You need to be an organization owner for this; ask Roberto to make you one.
2. **Issues and a project board:** create a GitHub Project (board view: To do / In progress / Review / Done). Create one issue per Sprint 1 task in the [sprint plan](../docs/sprint-plan.md) and assign it to its owner.
3. **Meeting notes:** create `docs/meetings/` with a template (date, who attended, what each person merged, decisions, blockers, next tasks), and write the notes of the 30 November meeting.
4. **Decision record skeleton:** create `docs/decision-record.md` with the columns *Decision | Options | Choice | Evidence | Cost accepted*. First row: "SQLite local-first vs. cloud vs. PostgreSQL" (see the README).

## Definition of done for Sprint 1

- `main` cannot be force-pushed or deleted.
- Every Sprint 1 task has an issue with an owner.
- The 30 November meeting notes are merged.
