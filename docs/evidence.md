# ShelfWise Medical — Fair evidence index

**Draft, 14 December 2026.** Reviewed implementation reference: `db500db` (PR #118). This page indexes committed evidence rather than claiming new execution. Earlier receipts retain their original scope; final frozen-main verification is T-47.

[README](../README.md) · [Decision record](decision-record.md) · [Report](report.md) · [Contributions](team.md) · [Playbook](playbook.md)

| Required evidence | Result and scope | Reproducible source / receipt |
|---|---|---|
| Index proof (T-31) | Five interleaved full-data runs: 256.227 to 29.701 ms median, 8.63x speedup; +2.56 MiB storage. Earlier query configuration, not a new post-PR #117 benchmark. | [Script](benchmarks/IndexProof/index_proof.py), [plans and timings](benchmarks/IndexProof/index-proof-full.txt) |
| Injection test (T-32) | 9/9 checks on small data: two string-built queries leak rows (the unsafe baseline), six injection attempts against bound parameters all fail, and the `product` table stays intact. Not an authentication or comprehensive security audit. | [Script](benchmarks/Injection/test_injection.py), [receipt](benchmarks/Injection/injection-small.txt) |
| Integrity demo | Schema rejection suite 67/67; held-pick refusal, room-level holds, quality-role closure and hold audit; T-30 atomic picking 23/23, T-36 cancellation 26/26, T-37 FEFO 15/15. | [Schema tests](../schema/tests.sql), [receipt](../schema/tests-output.txt), [cold-chain tests](../integrity/tests-cold-chain-integrated.out), [T-30](../integrity/tests-t30.out), [T-36](../integrity/tests-t36.out), [T-37](../queries/tests-fefo-pick-list.out) |
| Reservation accounting (T-29) | PR #117 fixes the all-held case. 30/30 checks on each dataset size. Full: 17 shortages, 827 deficit units, 9 cold-chain shortages and insulin short by 40; small: 8 shortages and 378 deficit units. | [Test](../integrity/test_t29.py), [receipt](../integrity/tests-t29.out), [decisions](decision-record.md) |
| AI verification | Individually attributed suggestions, corrections and verification; Chengpu entry still listed as pending in the log. | [Shared AI log](ai-log.md) |
| Size | T-33 full benchmark: 117,993 movements, 14,755 order lines, 64,227 readings and 865 allocations. Checkpointed Design A: 19.5625 MiB; Design B: 19.6133 MiB. Measured benchmark copies, not a fresh-clone file-size receipt. | [T-33 report](benchmarks/Plan%26Report/benchmark_t33_report.md) |
| Stock architecture (T-33) | Retain calculated stock. Pooled read medians 30.5/6.4 ms (A/B), measured before all-held correction. A/B outputs rechecked after PR #117: 17 rows, 827 units. | [Benchmark](benchmarks/Plan%26Report/benchmark_t33_report.md), [implementation](benchmarks/Implementation/benchmark_t33.py) |
| Concurrency (T-34) | Four processes: three writers, one reader. Selected WAL/timeout/transaction configuration: 0/3,906 lock errors, 388 committed writes/s. No recovery or multi-host proof. | [Concurrency evidence](../concurrency/README.md) |
| Ingestion and reliability (T-28/T-35) | Prior small/full seeded checks, replay stability and 53/53 reliability tests. | [Independent review](../ingest/evidence/T-28-independent-review-2026-12-10.md), [reliability receipt](../ingest/evidence/reliability-small-2026-12-10.txt) |
| Queries and live interface | Seven named queries and outputs; five T-41 views with screenshots; fair steps and screenshot fallback. | [Queries](../queries/queries.sql), [outputs](../queries/outputs/), [interface evidence](../interface/evidence/), [fair screenshots](../demo/screenshots/) |

## Remaining acceptance

- T-47: Roberto's fresh-clone verification receipt for the frozen implementation.
- T-46/T-48: timed rehearsals, reset, fallback, Q&A and rehearsal notes. The initial quick rehearsal is not evidence that all criteria passed.
- T-45: final owner reviews and explicit charter/cut-list confirmation.
- T-49 and T-22: individual reflections and outstanding AI evidence. Chengpu reported completing his AI entry on 14 December; it is not yet merged into main.
- T-38: UC3 and UC4 are already integrated in the named queries. The existing incident demonstration and cold-chain tests provide replay evidence. Separate replay-script acceptance remains with the owner and Product Owner; do not merge obsolete branch implementations.

The project uses synthetic data. The live demonstration is not a production safety guarantee; staff names are typed, not authenticated, and no automatic purchasing or clinical disposition recommendation is provided.
