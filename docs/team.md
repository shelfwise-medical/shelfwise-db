# ShelfWise Medical — Team Roles and Contribution Record

**Module 7 — Final Database Project**
**Work package:** T-20 · [Issue #27](https://github.com/shelfwise-medical/shelfwise-db/issues/27)
**Prepared:** 3 December 2026
**Status:** Team-approved — 3 December 2026

[Project home](../README.md) · [Requirements](requirements.md) · [Backlog](backlog.md) · [Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1)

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

Every member must be able to identify a real contribution they built, tested, reviewed, debugged or presented, with supporting evidence. The final live-demonstration speaking roles will be coordinated through Ian's `docs/demo-plan.md` (T-19).

**Presentation assignments:** [Demo plan v0](demo-plan.md) merged in PR #55 with proposed speaking segments for all eight members. Final assignments and rehearsal acceptance remain pending.

## 5. Team confirmation

Before T-20 is marked Done:

- Each member confirms their role and contribution entry.
- The Product Owner, process keeper and pod leads are confirmed.
- Missing or incorrectly attributed contributions are corrected.
- This document is merged through a PR.

**Confirmation status:** Team-wide agreement confirmed by the project coordinator on 3 December 2026. Individual technical contributions will continue to be updated as new PRs and evidence are merged. Final presentation assignments remain pending.

## Sprint 2 contribution evidence — 7 December 2026

This dated update supersedes earlier pending-status descriptions in the contribution table; it does not claim final acceptance. See the [Sprint 2 review](meetings/2026-12-07.md) for evidence and limitations.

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

## Individual reflections (T-49)

Each member links `Reflections/ref07.md` in their own portfolio ([T-49 #82](https://github.com/shelfwise-medical/shelfwise-db/issues/82)).

| Member | Reflection |
|---|---|
| Leviscus | Pending |
| Erick | Pending |
| Roberto | Pending |
| Anshpreet | [ref07.md](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07.md), one file per sprint: [7a](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07a.md), [7b](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07b.md), [7c](https://github.com/singhanshpreet269/databases-portfolio-ap/blob/main/Reflections/ref07c.md) |
| Chengpu | Pending |
| Smit | Pending |
| Chanbopha | Pending |
| Ian | Pending |

## Module 7 portfolio reflections (T-49)

| Member | Portfolio reflection |
|---|---|
| Smit Vekariya | [`Reflections/ref07.md`](https://github.com/smitvekariyaa-code/databases-portfolio/blob/main/Reflections/ref07.md) |