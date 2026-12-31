# ShelfWise Medical — Team Roles and Contribution Record

**Module 7 — Final Database Project**
**Work package:** T-20 · [Issue #27](https://github.com/shelfwise-medical/shelfwise-db/issues/27)
**Prepared:** 3 December 2026
**Status:** Team-approved — 3 December 2026

[Project home](../README.md) · [Requirements](requirements.md) · [Backlog](backlog.md) · [Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1)

**Current close-out status — 31 December 2026:** The technical, coordination, documentation and verification work packages are closed. [T-49 / #82](https://github.com/shelfwise-medical/shelfwise-db/issues/82) is the only open issue: six of eight individual reflection links are recorded; Roberto's and Ian's links remain to be supplied or confirmed. All dated progress tables below retain their historical status as of the stated date; their earlier pending entries are not current blockers. See the [reflection register](#individual-reflections-t-49) and [final backlog reconciliation](backlog.md#final-submission-reconciliation--22-december-2026).

## 1. Team structure

ShelfWise Medical combines two Task Pods into one eight-member project team.

| Task Pod | Members | Pod lead |
|---|---|---|
| Pod 16 | Leviscus Njeru, Erick Liebisch, Roberto Navia Guillen, Chanbopha Rin, Ian Okach | Erick Liebisch |
| Pod 06 | Anshpreet Singh, Chengpu Li, Smit Vekariya | Anshpreet Singh |

### Confirmed coordination roles

| Role | Confirmed member | Responsibility |
|---|---|---|
| Product Owner | Roberto Navia Guillen | Project story, stakeholder requirements, scope and cut list |
| Process keeper | Leviscus Njeru | Sprint coordination, GitHub board, documentation and evidence tracking |
| Pod 16 lead | Erick Liebisch | Coordinate Pod 16 dependencies and technical integration |
| Pod 06 lead | Anshpreet Singh | Coordinate Pod 06 integrity, query and transaction dependencies |

**Team agreement:** The project coordinator reports that all eight members from Pod 16 and Pod 06 have confirmed their support for the T-20 team structure, coordination roles and contribution record on 3 December 2026.

## 2. Individual contributions and evidence

This table records contributions visible in the repository as of 3 December 2026. A merged PR proves a contribution was delivered; testing or team acceptance is stated separately.

| Member | Built or documented | Tested, reviewed or debugged | Evidence |
|---|---|---|---|
| **Leviscus Njeru** | Repository governance, sprint coordination, decision records and Sprint 1 close-out | Independently verified generator counts, shortage query and Datasette endpoints; reviewed cold-chain integration | [PR #15](https://github.com/shelfwise-medical/shelfwise-db/pull/15), [PR #22](https://github.com/shelfwise-medical/shelfwise-db/pull/22), [PR #23](https://github.com/shelfwise-medical/shelfwise-db/pull/23), [PR #24](https://github.com/shelfwise-medical/shelfwise-db/pull/24) |
| **Erick Liebisch** | Schema v1, ER diagram and model notes | Identified the split-batch quarantine design issue; proposed location-specific holds | [PR #4](https://github.com/shelfwise-medical/shelfwise-db/pull/4), [Schema notes](../schema/notes.md) |
| **Roberto Navia Guillen** | Seeded generator, raw CSV pipeline, idempotent ingestion, Sprint 2 plan and charter | Recorded fresh-clone generator evidence, ingestion replay checks and malformed-row tests | [PR #25](https://github.com/shelfwise-medical/shelfwise-db/pull/25), [PR #26](https://github.com/shelfwise-medical/shelfwise-db/pull/26), [PR #36](https://github.com/shelfwise-medical/shelfwise-db/pull/36), [PR #37](https://github.com/shelfwise-medical/shelfwise-db/pull/37) |
| **Anshpreet Singh** | Order lifecycle, FEFO and allocation rules | Reviewed reservation/picking semantics; agreed accounting approach with Smit | [PR #21](https://github.com/shelfwise-medical/shelfwise-db/pull/21), [Order rules](../integrity/order-rules.md) |
| **Chengpu Li** | Cold-chain excursion, quarantine and release proposal | Revised the proposal for schema compatibility; agreed in discussion with Erick on location-specific quarantine | [PR #16 — under review](https://github.com/shelfwise-medical/shelfwise-db/pull/16) |
| **Smit Vekariya** | Safe-stock definitions, first shortage query and reference-date handling | Tested and reviewed expiry and reservation accounting assumptions | [PR #18](https://github.com/shelfwise-medical/shelfwise-db/pull/18), [Query definitions](../queries/definitions.md) |
| **Chanbopha Rin** | Calculated-versus-stored stock benchmark methodology and numerical prediction | Designed a comparison of read time, write cost and storage; actual project measurements still pending | [PR #19](https://github.com/shelfwise-medical/shelfwise-db/pull/19), [PR #35 — under review](https://github.com/shelfwise-medical/shelfwise-db/pull/35) |
| **Ian Okach** | Datasette startup instructions and proposed interface views | Startup and ten table endpoints independently verified by Leviscus; Ian's setup confirmation subsequently merged | [PR #20](https://github.com/shelfwise-medical/shelfwise-db/pull/20), [PR #38](https://github.com/shelfwise-medical/shelfwise-db/pull/38) |

**Evidence boundary:** Proposed rules, pending PRs and reported team discussions are not described as independently tested implementations.

## 3. Sprint 2 accountability

| Responsibility | Owner | GitHub issue |
|---|---|---|
| Coordination, role confirmation, decision record, AI log | Leviscus | [#27](https://github.com/shelfwise-medical/shelfwise-db/issues/27) |
| Schema v2 and constraint tests | Erick | [#28](https://github.com/shelfwise-medical/shelfwise-db/issues/28) |
| Generator, ingestion, charter and weekly review | Roberto | [#29](https://github.com/shelfwise-medical/shelfwise-db/issues/29) |
| Order and stock-integrity triggers | Anshpreet | [#30](https://github.com/shelfwise-medical/shelfwise-db/issues/30) |
| Cold-chain triggers and audit trail | Chengpu | [#31](https://github.com/shelfwise-medical/shelfwise-db/issues/31) |
| Safe-stock query and index evidence | Smit | [#32](https://github.com/shelfwise-medical/shelfwise-db/issues/32) |
| Calculated-versus-stored benchmark | Chanbopha | [#33](https://github.com/shelfwise-medical/shelfwise-db/issues/33) |
| Datasette interface and demo plan | Ian | [#34](https://github.com/shelfwise-medical/shelfwise-db/issues/34) |

## 4. Final demonstration and individual contributions

**Presentation:** 17 December 2026.

Every member must be able to identify a real contribution they built, tested, reviewed, debugged or presented, with supporting evidence. The current speaking roles and demo responsibilities are in [the playbook](playbook.md), introduced in PR #97 after the 10 December briefing. The earlier demo plan remains historical.

**Presentation assignments:** [Demo plan v0](demo-plan.md) merged in PR #55 with proposed speaking segments for all eight members. Current assignments are recorded in the playbook; rehearsal acceptance remains pending.

## 5. Team confirmation

Before T-20 is marked Done:

- Each member confirms their role and contribution entry.
- The Product Owner, process keeper and pod leads are confirmed.
- Missing or incorrectly attributed contributions are corrected.
- This document is merged through a PR.

**Confirmation status:** Team-wide agreement confirmed by the project coordinator on 3 December 2026. Individual technical contributions will continue to be updated as new PRs and evidence are merged. Current presentation assignments are recorded in the playbook; rehearsal acceptance remains pending.

## Sprint 2 contribution evidence — 7 December 2026

This dated update supersedes earlier pending-status descriptions in the contribution table as of 7 December; it is a historical snapshot, not the current acceptance status. See the [Sprint 2 review](meetings/2026-12-07.md) for evidence and limitations.

| Member | Additional contribution / evidence |
|---|---|
| Leviscus | [PR #50](https://github.com/shelfwise-medical/shelfwise-db/pull/50), [PR #51](https://github.com/shelfwise-medical/shelfwise-db/pull/51), independent verification, PR #16 review, issue #30/#34 evidence comments, board reconciliation; collaborative [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56) and [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57) (131 checks across separate candidates, awaiting review); private Sprint 3 planning handover to Roberto |
| Erick | [Schema v2 #39](https://github.com/shelfwise-medical/shelfwise-db/pull/39), [room-level decision #43](https://github.com/shelfwise-medical/shelfwise-db/pull/43); focused date correction and tests proposed in PR #57; broader constraint suite pending |
| Roberto | [Schema-v2 adaptation #41](https://github.com/shelfwise-medical/shelfwise-db/pull/41), [AI log #42](https://github.com/shelfwise-medical/shelfwise-db/pull/42); weekly review pending |
| Anshpreet | [Negative-stock trigger #53](https://github.com/shelfwise-medical/shelfwise-db/pull/53), [status trigger #54](https://github.com/shelfwise-medical/shelfwise-db/pull/54); independent targeted tests passed |
| Chengpu | [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16) revised policy and proposed triggers; SQLite adaptation proposed in PR #56 and locally verified; Chengpu remains owner; review and operational integration pending |
| Smit | [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47), [baseline #48](https://github.com/shelfwise-medical/shelfwise-db/pull/48), [room-level filter #52](https://github.com/shelfwise-medical/shelfwise-db/pull/52); independent manual-hold and answer-key checks passed |
| Chanbopha | [Prediction #35](https://github.com/shelfwise-medical/shelfwise-db/pull/35), [preliminary benchmark #49](https://github.com/shelfwise-medical/shelfwise-db/pull/49); final equivalent comparison pending |
| Ian | [PR #55](https://github.com/shelfwise-medical/shelfwise-db/pull/55): canned query, demo plan v0, AI log; independent HTTP and JSON checks passed |

## Sprint 3 coordination and contribution update — 9 December 2026

This update supersedes earlier pending-PR descriptions, without altering original authorship or workstream ownership. It records work observed or committed, not new collective approval.

| Member | Evidence / next responsibility |
|---|---|
| Leviscus | Published T-27–T-49 as 23 individual work-package issues, reconciled carry-over checklists; collaborative corrections and verification in [#57](https://github.com/shelfwise-medical/shelfwise-db/pull/57), [#83](https://github.com/shelfwise-medical/shelfwise-db/pull/83), [#56](https://github.com/shelfwise-medical/shelfwise-db/pull/56); integrated through [#16](https://github.com/shelfwise-medical/shelfwise-db/pull/16). [Report skeleton #84](https://github.com/shelfwise-medical/shelfwise-db/pull/84) merged, T-42 closed; final edit remains due 14 Dec. |
| Erick | Original schema v2 and room-level design retained; review T-27 [#60](https://github.com/shelfwise-medical/shelfwise-db/issues/60), broader T-06 tests and individual AI entry outstanding, final ER/3NF T-39. |
| Chengpu | Original cold-chain rules and contribution history retained in merged [#16](https://github.com/shelfwise-medical/shelfwise-db/pull/16); setup confirmation merged; Decision D, broader audit and T-38 remain with Chengpu. |
| Roberto | Product Owner's approved Sprint 3 plan [#59](https://github.com/shelfwise-medical/shelfwise-db/pull/59) implemented in tracker. Integrated build handover [#61](https://github.com/shelfwise-medical/shelfwise-db/issues/61#issuecomment-7554030459); T-28, T-34, T-35, T-45 and T-47 remain assigned. |
| Anshpreet | Original T-10/T-11 triggers retained; T-27 review, T-30/T-36/T-37 and personal AI entry remain. |
| Smit | Existing shortage query and baseline evidence retained; T-29/T-31/T-32/T-40 remain. |
| Chanbopha | Preliminary benchmark retained separately; T-33 final comparison awaits final stock rules. |
| Ian | Preliminary interface/demo evidence retained; T-41/T-43/T-46 remain. |

All eight setup checkboxes are now checked on main. Report section ownership and deadlines are in [report.md](report.md). Individual AI-log entries and reflections must be supplied by their actual authors. See the [integration handover](meetings/2026-12-09.md).

## Sprint 3 contribution reconciliation — 10 December 2026

Evidence snapshot at `5cfe3fd`; supersedes earlier pending descriptions. Merged work is credited to its contributors. Review execution is credited separately from implementation; future presentation roles are not yet completed performances. Individual confirmation at the fair and final owner evidence remain required.

| Member | Delivered contribution | Evidence | Fair role / outstanding work |
| --- | --- | --- | --- |
| Leviscus Njeru | Process keeper; governance, work-package tracking, report skeleton, decision/evidence integration; collaborative date/trigger fixes and independent tests. | [PR #57](https://github.com/shelfwise-medical/shelfwise-db/pull/57), [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83), [PR #84](https://github.com/shelfwise-medical/shelfwise-db/pull/84), [PR #85](https://github.com/shelfwise-medical/shelfwise-db/pull/85), [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91); 66/66 on PR #92, 67/67 on open PR #96, 53/53 T-35; issue review comments. | Inventory planner; closes pitch. T-44, report final edit, T-48 pending. |
| Erick Liebisch | Pod 16 lead; schema v2, ER diagram, room-level model and constraint tests; Decision D documentation. | [PR #39](https://github.com/shelfwise-medical/shelfwise-db/pull/39), [PR #87](https://github.com/shelfwise-medical/shelfwise-db/pull/87), [PR #90](https://github.com/shelfwise-medical/shelfwise-db/pull/90), [PR #92](https://github.com/shelfwise-medical/shelfwise-db/pull/92), [PR #93](https://github.com/shelfwise-medical/shelfwise-db/pull/93); AI log Entry 010. | Receiving clerk; PR #96 open, report section 2 and final T-33 link pending. |
| Roberto Navia Guillen | Product Owner; seeded generator, idempotent ingestion, normal trigger activation, reliability, concurrency, report sections and new fair playbook. | [PR #25](https://github.com/shelfwise-medical/shelfwise-db/pull/25), [PR #37](https://github.com/shelfwise-medical/shelfwise-db/pull/37), [PR #41](https://github.com/shelfwise-medical/shelfwise-db/pull/41), [PR #59](https://github.com/shelfwise-medical/shelfwise-db/pull/59), [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86), [PR #94](https://github.com/shelfwise-medical/shelfwise-db/pull/94), [PR #95](https://github.com/shelfwise-medical/shelfwise-db/pull/95), [PR #97](https://github.com/shelfwise-medical/shelfwise-db/pull/97). | Quality manager; T-45 and T-47 acceptance, charter agreement pending. |
| Anshpreet Singh | Pod 06 lead; lifecycle/FEFO rules and negative-stock/status triggers. | [PR #21](https://github.com/shelfwise-medical/shelfwise-db/pull/21), [PR #53](https://github.com/shelfwise-medical/shelfwise-db/pull/53), [PR #54](https://github.com/shelfwise-medical/shelfwise-db/pull/54); canonical trigger integration [PR #83](https://github.com/shelfwise-medical/shelfwise-db/pull/83). | Picker; T-30/T-36/T-37 and personal AI entry pending. |
| Chengpu Li | Cold-chain policy and trigger/audit work; room-level hold and Decision D agreement; collaborative SQLite adaptation preserves original authorship. | [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), [PR #56](https://github.com/shelfwise-medical/shelfwise-db/pull/56), [PR #93](https://github.com/shelfwise-medical/shelfwise-db/pull/93); [regression receipt](../integrity/tests-cold-chain-integrated.out). | Technical explanation of triggers; AI entry 013 delivered (PR #120); T-38 acceptance pending. |
| Smit Vekariya | Safe-stock and strict-expiry definitions, shortage query, preliminary index timing, room-level filter. | [PR #47](https://github.com/shelfwise-medical/shelfwise-db/pull/47), [PR #48](https://github.com/shelfwise-medical/shelfwise-db/pull/48), [PR #52](https://github.com/shelfwise-medical/shelfwise-db/pull/52); [baseline](benchmarks/Plan%26Report/first-query-baseline.md). | Technical data model/query proof; T-29/T-31/T-32/T-40 pending. |
| Chanbopha Rin | Benchmark methodology, numerical prediction, preliminary measured calculated/stored comparison. | [PR #19](https://github.com/shelfwise-medical/shelfwise-db/pull/19), [PR #35](https://github.com/shelfwise-medical/shelfwise-db/pull/35), [PR #49](https://github.com/shelfwise-medical/shelfwise-db/pull/49); [preliminary report](benchmarks/Plan%26Report/benchmark_report.md). | Slides and time signals; T-33 final benchmark/recommendation pending. |
| Ian Okach | Datasette startup, interface views, initial canned shortage query and demo plan. | [PR #20](https://github.com/shelfwise-medical/shelfwise-db/pull/20), [PR #38](https://github.com/shelfwise-medical/shelfwise-db/pull/38), [PR #55](https://github.com/shelfwise-medical/shelfwise-db/pull/55); independent interface evidence [PR #91](https://github.com/shelfwise-medical/shelfwise-db/pull/91). | Narrator/demo driver; reviews Roberto-authored PR #97 playbook; T-41/T-43/T-46 pending. |

Shared AI log: six of eight individual entries are present; Anshpreet and Chengpu still supply their own entries. [Evidence register](backlog.md#t-44-issue-to-evidence-register--10-december-2026).

## Individual reflections (T-49)

Each member links `Reflections/ref07.md` in their own portfolio ([T-49 #82](https://github.com/shelfwise-medical/shelfwise-db/issues/82)).

| Member | Reflection |
|---|---|
| Leviscus | [Final Module 7 reflection](https://github.com/leviscusgnjeru/databases/blob/main/Reflections/ref07.md) |
| Erick | [Reflections/ref07.md](https://github.com/ErickLiebisch/databases-portfolio/blob/main/Reflections/ref07.md) |
| Roberto | Pending |
| Anshpreet | [ref07.md](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07.md), one file per sprint: [7a](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07a.md), [7b](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07b.md), [7c](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07c.md) |
| Chengpu | [Reflections/ref07.md](https://github.com/chengpuli-sketch/databases-portfolio/blob/main/Reflections/ref07.md) |
| Smit | [Reflections/ref07.md](https://github.com/smitvekariyaa-code/databases-portfolio/blob/main/Reflections/ref07.md) |
| Chanbopha | [ref07.md](https://github.com/chanbopharin/databasepractice/blob/main/Reflections/ref07.md) |
| Ian | Pending |

## Contribution reconciliation - 14 December 2026

This update supplements the historical 10 December table
and preserves individual authorship.

| Member | Additional delivered contribution and evidence |
| --- | --- |
| Leviscus | Independent schema, reservation, lifecycle, ingestion and live-demo verification; T-44 documentation reconciliation. |
| Erick | Final schema refinements, normalization rationale, report section 2 and integrated regression correction (PRs #96, #111, #112). |
| Roberto | Revised playbook, ER presentation slide and T-33 decision communication (PRs #114, #115, #116). |
| Anshpreet | Atomic picking, cancellation, FEFO, reservation correction, integrity report and AI entry (PRs #99-#103, #107, #108). |
| Chengpu | Cold-chain policy and quarantine/audit implementation retained; AI entry 013 (PR #120); final owner evidence remains to be confirmed. |
| Smit | Index proof, injection tests, seven named queries, report evidence and individual reflection (PRs #104, #105, #109, #110). |
| Chanbopha | Final equivalent-output benchmark comparing calculated (A) and stored (B) stock ([PR #106](https://github.com/shelfwise-medical/shelfwise-db/pull/106)); individual recommendation favored B, while the team selected A for implementation on 14 December (clarified 31 December). See the [benchmark report](benchmarks/Plan%26Report/benchmark_t33_report.md). |
| Ian | Final interface query coverage, evidence screenshots and fair mode (PR #113). |

The shared AI log now contains Anshpreet's entry 012.
Chengpu's entry 013 was added on 15 December (PR #120).
Individual reflection links are maintained in the T-49
table above. Rehearsal and final acceptance remain
separate from implementation delivery.

## Final contribution update — 22 December 2026

- Process keeper confirmed that each of the eight members accessed the organization GitHub project tracker during the project. This resolves the outstanding tracker-access confirmation (issue #7).

- Leviscus: PR #119 fair README/evidence and feature-freeze meeting record; [final personal reflection](https://github.com/leviscusgnjeru/databases/blob/main/Reflections/ref07.md).
- Roberto: PR #122 cut-list decision and PR #124 final video; Ian: refined fair-mode interface (PR #123). The team recorded the full pitch on 21 December following Ulno's final-submission announcement.
- Chengpu: PR #120 delivered entry 013 and confirms the existing SQLite incident replay/UC3–UC4 approach. All eight members now have an AI-log entry.
- The reflection links above include the personally verified Leviscus, Erick and Chengpu files on 22 December, plus previously linked Anshpreet and Smit. Other individual links remain to be supplied by their authors; lack of connector visibility does not prove that a private reflection is missing.
- Ulno's email of 20 December requires both portfolio and project URLs individually in ILIAS by **8 January 2027, 23:55** and read access to both and the video. The public project and [video](../demo/video/shelfwise-demo.mp4) are accessible; each member checks their own portfolio permissions.

## Reflection and contribution status — 31 December 2026

- [PR #126](https://github.com/shelfwise-medical/shelfwise-db/pull/126) merged Chanbopha's reflection link on 30 December: six of eight links are now recorded in the table above. Only Roberto's and Ian's links remain unconfirmed in this register; this does not establish that their private reflections are unwritten.
- Chanbopha delivered the final benchmark in [PR #106](https://github.com/shelfwise-medical/shelfwise-db/pull/106); [T-33 / #66](https://github.com/shelfwise-medical/shelfwise-db/issues/66) is closed. Her individual recommendation favored stored stock (Design B), distinct from the team's retained calculated-stock implementation (Design A). The measured findings and collective decision are unchanged.
- All other project issues are closed. Keep [#82](https://github.com/shelfwise-medical/shelfwise-db/issues/82) open until the remaining reflection links are recorded.
