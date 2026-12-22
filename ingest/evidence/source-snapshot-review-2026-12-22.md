# Supplementary source-snapshot verification — 22 December 2026

**Reference:** `00f1b3514be04000165420a2633f2263405a9e96` (main after video PR #124).  
**Executor:** AI-assisted independent review in a disposable Linux workspace, Python 3.12.16, SQLite 3.55.0. Not a personal Windows run or formal T-47 fresh clone. GitHub fetched 35 Python/SQL/YAML/TOML files; each file was verified against its Git blob SHA before the extended checks. No application source changes.

## Rebuild and replay

- Small `python ingest/check.py`: generator fingerprints identical, 11 holds/11 open audit rows, initial and replay rejects 0, insulin short by 40, integrity ok. Corrupt-row scenario rejected two malformed rows as intended.
- Full `python generator/generate.py --full`; `python ingest/ingest.py --rebuild`; `python ingest/ingest.py`: all exit 0. First load and replay: zero rejects, FK problems 0; 96 open holds and 96 audit rows, all rows absorbed on replay. Full integrated query with `as_of_date=2026-03-16`: 17 products, 9 cold-chain shortages, 827 deficit units, insulin product 1 short by 40. PRAGMA integrity_check returned 'ok', foreign_key_check returned no rows. File size: 20,537,344 bytes.
- Full row counts: 117,993 movements, 64,227 sensor readings, 14,755 order lines, 865 allocations, 200 products.

## Actual suite results

| Script / scenario | Result |
|---|---|
| `schema/run_tests.py` | 67/67 as expected, exit 0 |
| `integrity/test_integrity_corrections.py` | 94/94, exit 0 |
| `integrity/test_t27.py` | 27/27, exit 0 (full gen 6.668 s, rebuild 7.348 s, replay 2.810 s; single observations) |
| `integrity/test_t29.py` and `--full` | 30/30 each, exit 0; full FEFO/trigger agreement on 61/61 allocated orders |
| `integrity/test_t30.py` | 23/23, exit 0 |
| `integrity/test_t36.py` | 26/26, exit 0 |
| `queries/test_fefo_pick_list.py` | 15/15, exit 0 |
| `integrity/test_cold_chain.py` and `--seeded` | 17 and 31 PASS lines respectively, no failed checks, exit 0 |
| `integrity/test_cold_chain_ingest.py` | 32/32, exit 0 |
| `ingest/test_reliability.py` (full raw inputs) | 53/53, exit 0 |
| `queries/run_queries.py` | 21/21, exit 0; UC1 8/17 small/full, UC3 11/96, UC4 1/9 |
| `docs/benchmarks/Injection/test_injection.py` | 9/9, exit 0; unsafe results 20/170, five bound lookups empty, date literal safe (2 rows), product table intact |
| `docs/benchmarks/IndexProof/index_proof.py` | exit 0; 11 equivalent pre-quarantine shortages; SEARCH with non-covering to COVERING index; five interleaved runs, 156.704 ms to 41.263 ms median (3.80x); +2.73 MiB storage |

Index timing ranges: before 141.525–166.912 ms; after 33.848–68.951 ms. The machine/runtime differs from the original T-31 proof; do not combine or replace the original figures.

**Scope:** the source snapshot did not include the full Git checkout or the declared Python 3.14, uv lock and Datasette environment. Existing team receipts retain their authority for earlier measurements; this supplementary review does not certify fresh-clone T-47, live HTTP startup, video playback or authenticated access control. The 22 December source review is documentation-only; no team member is credited with personally running these assistant-executed results.
