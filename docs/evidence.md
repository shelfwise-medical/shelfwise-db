# ShelfWise Medical — Fair evidence index

**Final evidence index, 22 December 2026.** Reviewed implementation reference: `00f1b3514be04000165420a2633f2263405a9e96` (PR #124). Earlier receipts retain their original scope. The supplementary [source-snapshot review](../ingest/evidence/source-snapshot-review-2026-12-22.md) re-executed the core checks on Linux (Python 3.12.16 / SQLite 3.55.0); it is not the formal Python 3.14/uv fresh-clone verification T-47.

[README](../README.md) · [Decision record](decision-record.md) · [Report](report.md) · [Contributions](team.md) · [Playbook](playbook.md)

| Required evidence | Result and scope | Reproducible source / receipt |
|---|---|---|
| Index proof (T-31) | Five interleaved full-data runs: 256.227 to 29.701 ms median, 8.63x speedup; +2.56 MiB storage. 11 shortage products, identical before/after; original pre-quarantine proof. Plan changes from `SEARCH sm USING INDEX ix_movement_batch_location` to `SEARCH sm USING COVERING INDEX ix_movement_batch_location_qty`. Separate [22 Dec re-run](../ingest/evidence/source-snapshot-review-2026-12-22.md) on latest source: 156.704 to 41.263 ms median (3.80x; different machine/runtime). | [Script](benchmarks/IndexProof/index_proof.py), [plans and timings](benchmarks/IndexProof/index-proof-full.txt) |
| Injection test (T-32) | 9/9 checks on small data: two string-built queries leak rows (the unsafe baseline), six bound-input checks prevent injection (five return zero rows; the date payload is treated as literal text and returns two rows in the test), and the `product` table stays intact. Not an authentication or comprehensive security audit. | [Script](benchmarks/Injection/test_injection.py), [receipt](benchmarks/Injection/injection-small.txt) |
| Integrity demo | Schema rejection suite 67/67; held-pick refusal, room-level holds, quality-role closure and hold audit; T-30 atomic picking 23/23, T-36 cancellation 26/26, T-37 FEFO 15/15. | [Schema tests](../schema/tests.sql), [receipt](../schema/tests-output.txt), [cold-chain tests](../integrity/tests-cold-chain-integrated.out), [T-30](../integrity/tests-t30.out), [T-36](../integrity/tests-t36.out), [T-37](../queries/tests-fefo-pick-list.out) |
| Reservation accounting (T-29) | PR #117 fixes the all-held case. 30/30 checks on each dataset size. Full: 17 shortages, 827 deficit units, 9 cold-chain shortages and insulin short by 40; small: 8 shortages and 378 deficit units. | [Test](../integrity/test_t29.py), [receipt](../integrity/tests-t29.out), [decisions](decision-record.md) |
| AI verification | Individually attributed suggestions, corrections and verification; all eight members have at least one entry. See three examples below. | [Shared AI log](ai-log.md) |
| Size | T-33 full benchmark: 117,993 movements, 14,755 order lines, 64,227 readings and 865 allocations. Checkpointed Design A: 19.5625 MiB; Design B: 19.6133 MiB. Measured benchmark copies. Supplementary integrated full rebuild: 20,537,344 bytes on the Linux source-snapshot run. Not a formal fresh-clone file-size receipt. | [T-33 report](benchmarks/Plan%26Report/benchmark_t33_report.md) |
| Stock architecture (T-33) | Retain calculated stock. Pooled read medians 30.5/6.4 ms (A/B), measured before all-held correction. A/B outputs rechecked after PR #117: 17 rows, 827 units. | [Benchmark](benchmarks/Plan%26Report/benchmark_t33_report.md), [implementation](benchmarks/Implementation/benchmark_t33.py) |
| Concurrency (T-34) | Four processes: three writers, one reader. Selected WAL/timeout/transaction configuration: 0/3,906 lock errors, 388 committed writes/s. No recovery or multi-host proof. | [Concurrency evidence](../concurrency/README.md) |
| Ingestion and reliability (T-28/T-35) | Prior small/full seeded checks, replay stability and 53/53 reliability tests. | [Independent review](../ingest/evidence/T-28-independent-review-2026-12-10.md), [reliability receipt](../ingest/evidence/reliability-small-2026-12-10.txt) |
| Queries and live interface | Seven named queries and outputs; five T-41 views with screenshots; fair steps and screenshot fallback. | [Queries](../queries/queries.sql), [outputs](../queries/outputs/), [interface evidence](../interface/evidence/), [fair screenshots](../demo/screenshots/) |

## Three AI verification examples

| AI suggestion | What was wrong / changed | Verification |
|---|---|---|
| Entry 002, generator INSERTs | Schema v2 changed the insertion contract; align the generator with actual columns and constraints. | Seeded generator and ingestion checks; [AI log](ai-log.md#entry-002-generator-inserts-that-broke-on-schema-v2). |
| Entry 009, trigger consolidation | Conflicting trigger definitions and insufficient lookup indexing; retain canonical trigger and verify integrity/replay. | [T-27 receipt](../integrity/tests-t27.out); [AI log](ai-log.md). |
| Entry 013, incident replay | PostgreSQL-specific script and mismatched queries; reject non-SQLite script, retain integrated UC3/UC4 and existing replay. | [T-40 query outputs](../queries/outputs/) and [cold-chain tests](../integrity/tests-cold-chain-integrated.out); [AI log](ai-log.md). |

**Injection evidence in brief:** the deliberately unsafe product-name lookup inserts the input directly into SQL, while the shipped test binds `:name`. The string-built control returned all 20 products; the bound lookup returned none for the same injection input. The original [script and receipt](benchmarks/Injection/test_injection.py) record the exact input and checks.

**Integrity example:** a pick from a batch/location with an open quarantine hold is refused by `trg_no_held_pick` (see [trigger](../integrity/cold-chain.sql) and [actual held-pick refusal](../integrity/tests-cold-chain-integrated.out)). The role-field authorization is not authenticated access control.

## Final acceptance and remaining reflection links

**Status — 31 December 2026:** The verification, benchmark and rehearsal work packages documented below are closed. [T-49 / #82](https://github.com/shelfwise-medical/shelfwise-db/issues/82) is the only open issue; see the [current reflection register](team.md#individual-reflections-t-49).

- T-47: [actual fresh-clone receipt](../ingest/evidence/fresh-clone-2026-12-22.txt) verifies the reviewed video-commit source using uv and Python 3.14; all selected checks passed.
- T-46/T-48: [15 December rehearsal and final fair record](meetings/2026-12-15.md), [final pitch video](../demo/video/shelfwise-demo.mp4). On 22 December the process keeper confirmed that the team completed two timed rehearsal rounds before the fair, reset the database between rounds and checked the screenshot fallback. Exact elapsed times and a separate deliberate-failure/phone-recording receipt were not retained.
- T-22: all eight AI entries delivered; the last entry (Chengpu, 013) arrived with PR #120. T-49: [individual reflection links](team.md#individual-reflections-t-49); any unverified links remain with their respective authors.
- T-38: UC3 and UC4 are already integrated in the named queries. The existing incident demonstration and cold-chain tests provide replay evidence. Chengpu's own AI-log entry 013 confirms the unsuitable PostgreSQL replay was rejected; the SQLite demo and tested replay provide the equivalent evidence. Do not merge obsolete branch implementations.

The project uses synthetic data. The live demonstration is not a production safety guarantee; staff names are typed, not authenticated, and no automatic purchasing or clinical disposition recommendation is provided.
