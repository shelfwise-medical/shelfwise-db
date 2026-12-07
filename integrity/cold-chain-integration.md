# Cold-chain integration candidate (T-12/T-13)

Collaborative follow-up to Chengpu Li's [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16), preserving his original commits and policy. SQLite adaptation and verification assistance: Leviscus Njeru. This is a proposed implementation for Chengpu, Erick and the team to review, not a transfer of workstream ownership.

## Run the evidence tests

From the repository root:

```powershell
uv run python integrity/test_cold_chain.py
uv run python integrity/test_cold_chain.py --seeded
```

The second command generates disposable small and full databases, installs `schema/trigger.sql` and replays the seeded readings in order. Expected targets: 11/96 holds, the insulin shortage of 40, one opening audit per hold, no duplicate holds on replay. A failed target remains a failed test. Neither command modifies the repository's normal `shelfwise.db` or raw files.

The default generator/ingest path intentionally remains the pre-quarantine baseline used by existing answer keys and performance evidence. `schema/trigger.sql` is an explicit activation increment; installation alone does not retrospectively process stored readings. For a live application, install on an empty sensor stream before readings arrive, and arrange the chronological stock/readings feed and authentication. Do not delete/replay live history. The tests demonstrate a separate disposable incident replay, not an integrated production workflow.

## Design decisions to review

- Exact five-minute samples across the last 30 minutes, with no in-range sample inside the window; a missing grid sample prevents confirmation. This is a conservative interpretation of the agreed consecutive-sample rule. Assumes chronological arrival. Holds record the first qualifying sample as `from_ts`; audit change timestamps record UTC wall-clock time when the trigger writes the audit row (distinct from the historical event timestamps in the hold).
- The current `staff` role is checked on closure, but SQLite alone cannot authenticate a person. The application must enforce identity. Closure changes `reason` to the assessment justification (the opening reason is retained in `audit_log`). Destruction must first be recorded in the ledger. A continuing excursion may reopen a released hold on a later reading; release policy needs explicit owner confirmation.
- A new pick from a held batch/location is rejected. Atomic pick/status transitions, FEFO, cancellation compensation, allocation provenance/reallocation, held-stock transfers and stock received during or moved away during an excursion remain separate integration work. The candidate does not make a blanket safety or audit-immutability claim. T-13's broader batch status and cancellation audit requirements are not implemented here.
- Keep the original PR history and review this adaptation before merging. Existing measurements predate these triggers and must not be presented as final integrated measurements.
