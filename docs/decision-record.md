# ShelfWise Medical — Engineering decision record

[Project home](../README.md) · [Project story](story.md) · [Sprint plan](sprint-plan.md)

**Purpose:** Make the design choices for the final database project inspectable and revisable. Record evidence from *this project* as it becomes available; do not substitute benchmark numbers from individual portfolios for project results.

**Status:** Updated following the asynchronous Sprint 1 review compiled on 1 December 2026. Project test evidence has been recorded, but business-rule choices remain proposed until the relevant team members confirm them. No in-person review took place on 30 November.

| Decision | Options | Choice | Evidence | Cost accepted |
| --- | --- | --- | --- | --- |
| Operational database location and engine | Local SQLite; cloud database; on-premises PostgreSQL | **Proposed:** one local SQLite file on the warehouse machine | [Story and offline requirement](story.md); [team architecture starting point](../README.md). **Project concurrency, load and recovery tests pending.** Prior module tests are background only. | Single-machine availability, backup/recovery design, coordination of concurrent writers and local security controls |
| What constitutes safe available stock? | Raw on-hand count; on-hand minus exclusions and prior reservations; lot-by-lot eligibility | **To decide with Smit, Erick, Anshpreet and Chengpu:** exclude expired/quarantined lots and quantities already reserved, without double-counting overlapping exclusions | [Story's stock requirement](story.md); [Safe-stock definitions](../queries/definitions.md) and [first shortage query](../queries/first-query.sql). Independently tested on the seed-42 small dataset: shortages `(2, 58)`, `(7, 50)` and `(8, 34)` reproduced using both explicit and fallback reference dates. **Reservation/picking semantics and expiry eligibility still require team agreement.** | More complex lot-level accounting and reservation state changes |
| How to handle cold-room excursions? | Alert only; automatically quarantine affected lots until documented release | **Proposed:** quarantine affected lots and reject allocation/picking while quarantined; approval and precise excursion threshold TBD | [Incident story](story.md); [Chengpu's cold-chain proposal (PR #16)](https://github.com/shelfwise-medical/shelfwise-db/pull/16) remains under review, pending schema alignment and agreement on quarantine granularity. **No cold-chain trigger has been independently verified.** | False positives, audit/release workflow, validation and recovery effort |
| Historical reporting and backups | Report directly on operational file; scheduled snapshot/export; remote operational DB | **Proposed:** report export (Parquet/DuckDB) only if workload justifies it; independent backup/recovery procedure required | [Sprint 3 plan](sprint-plan.md). **Export/backup not implemented or measured.** | Stale snapshots, refresh validation and monitoring; reporting export is not a backup by itself |

## How to add or change a decision

1. Name the decision, alternatives and the person proposing it.
2. Link a **project** issue, PR, code/test output, query plan or measured timing; if none exists, label the claim **proposal**.
3. State the failure mode or cost the team accepts, not only the benefit.
4. Record the team review date and whether the decision was approved, revised or rejected.
5. When superseded, keep a short dated note; do not silently overwrite the reasoning.


## Sprint 1 review — asynchronous close-out (compiled 1 December 2026)

**Review method:** Coordinator-led evidence assessment using GitHub, the Sprint Tracker and independent local tests. The planned 30 November meeting did not take place.

**Team approval:** No unanimous decisions or meeting attendance are claimed.

**Full close-out record:** [Sprint 1 asynchronous review](meetings/2026-11-30.md).

### Verified technical evidence

- Schema v1 and its ER diagram are merged.
- The seeded SQLite generator produces 174 order lines and 6 allocations in the small dataset. Its internal shortage and non-negative stock checks passed.
- The independently executed first shortage query returned product shortages of `(2, 58)`, `(7, 50)` and `(8, 34)` using both the explicit and fallback reference dates.
- Datasette startup was independently verified; all ten table JSON endpoints returned HTTP 200.
- Ian's Issue #14 was accepted and closed following the independent checks.

These results verify the small dataset and current implementation assumptions, not full-scale performance or final agreement on every operational policy.

### Open design decisions

| Decision | Current position | Required agreement |
| --- | --- | --- |
| Picking versus reservation | **Proposed:** `allocated` reserves stock; `picked` deducts physical stock atomically | Anshpreet, Smit, Roberto, Erick |
| Expiry-date eligibility | **Agreed (T-02, 3 Dec 2026):** Batches are eligible only when `expiry_date > :as_of_date` (batches expiring on or before the reference date are excluded). Recorded in `queries/definitions.md` and `queries/first-query.sql`, and verified against generator v1.1 | Smit, Anshpreet, Erick, Chengpu |
| Cold-chain quarantine granularity | Batch-wide status exists in schema v1; location-specific quarantine remains an alternative | Erick, Chengpu |
| Temperature excursion and release | Chengpu's PR #16 proposes detection and release rules | Chengpu, Erick |
| Calculated versus stored stock | Benchmark protocol exists; performance decision awaits project measurements | Chanbopha, Erick |

### Pending review and follow-up

- [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16): cold-chain schema compatibility and quarantine decision.
- [PR #23](https://github.com/shelfwise-medical/shelfwise-db/pull/23): generator documentation correction and archived seed-42 receipt; Roberto's review requested.
- [Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1): outstanding issue statuses and named owners.

**Conclusion:** Sprint 1 is closed for reporting purposes, with unfinished work explicitly carried forward. The unresolved decisions remain open until the responsible team members document their agreement and supporting evidence.
