# T-28 — Independent integrated-build verification (10 December 2026)

**Reviewer:** Leviscus Njeru (process keeper)
**Implementation owner:** Roberto Navia Guillen
**Scope:** [PR #86](https://github.com/shelfwise-medical/shelfwise-db/pull/86), [T-28 / Issue #61](https://github.com/shelfwise-medical/shelfwise-db/issues/61)
**Tested repository state:** `c9bfa73` (main, including T-28 merge `48087bb`).

This record summarizes the independent local runs and browser observations made on 10 December. It is not a verbatim terminal transcript or a new test execution. Roberto's original implementation and receipts remain unchanged: [small](seed42-small-2026-12-10-t28.txt), [full](seed42-full-2026-12-10-t28.txt).

## Reproduction

Run from the repository root with the course toolchain installed:

```sh
uv run python ingest/check.py
uv run python ingest/check.py --full
```

The generator was run twice for each dataset; the loader built a temporary database with `schema/schema.sql` followed by `integrity/cold-chain.sql` before loading the CSV files. The loader was then run again. A damaged copy of the input was also tested. This was an independent run in an existing synchronized checkout, not a new fresh-clone test.

## Results — seed 42

| Observation | Small | Full |
|---|---:|---:|
| Raw fingerprints identical across generator runs | True | True |
| Products | 20 | 200 |
| Batches | 50 | 1,500 |
| Stock movements read / stored | 1,003 / 1,002 | 118,008 / 117,993 |
| Sensor readings read / stored | 289 / 288 | 64,548 / 64,227 |
| Customer orders | 50 | 3,000 |
| Order lines | 170 | 14,755 |
| Allocations | 4 | 865 |
| Triggers listed as installed | 7 | 7 |
| Rejected rows, first / second valid load | 0 / 0 | 0 / 0 |
| Inserted / updated rows, second valid load | 0 / 0 | 0 / 0 |
| Source-table content comparison against generator | True | True |
| Open holds, first / second load | 11 / 11 | 96 / 96 |
| Hold opening audit rows, first / second load | 11 / 11 | 96 / 96 |
| Holds with exactly one opening audit record | 11 | 96 |
| Insulin glargine (product 1) shortage | 40 | 40 |
| Foreign-key violations reported | 0 | 0 |
| SQLite integrity check | ok | ok |
| Cold-chain verification verdicts | 7/7 PASS | 7/7 PASS |
| Deliberately damaged rows rejected | 2 | 2 |

Raw-file fingerprints (SHA-256):

- Small: `e2c3aa52387dfd109f327f18f3d919a9ed95a0e0ccf09d79fb1afe67b6c5f932`
- Full: `920f534c4a1f8393c3f3590893f96166f61cc18b7bc3fcce6f965bf2c0424464`

The damaged-copy tests rejected a non-integer quantity (`twelve`) and an unknown batch (`99999`); the re-sent movement was absorbed, one legitimate order-line update was applied, and the reported hold/audit counts and foreign-key integrity were preserved. These tests do not establish all T-35 missing-file, truncated-row or recovery requirements.

## Headline query results

For `:as_of_date = '2026-03-16'`, sorted by product ID as `(product_id, shortage_qty)`:

```text
Small, generator (before quarantine):
[(2, 32), (7, 50), (8, 20)]
Small, integrated:
[(1, 40), (2, 207), (3, 12), (5, 20), (6, 21), (7, 50), (8, 20)]

Full, generator (before quarantine):
[(5, 60), (16, 14), (37, 42), (67, 50), (76, 40), (90, 51),
 (94, 22), (103, 27), (125, 43), (130, 59), (176, 56)]
Full, integrated:
[(1, 40), (5, 60), (12, 9), (15, 8), (16, 137), (30, 38), (37, 76),
 (45, 3), (49, 19), (67, 50), (76, 40), (90, 51), (94, 22), (103, 27),
 (125, 43), (130, 59), (176, 56)]
```

These match Roberto's T-28 receipts and the prior [explicit-activation compatibility evidence](../../integrity/tests-cold-chain-integrated.out). They describe the current query, not final reservation-policy acceptance; [T-29 / #62](https://github.com/shelfwise-medical/shelfwise-db/issues/62) remains relevant.

## Integrated interface — small dataset

After the verification runs, the small dataset was regenerated and the root database explicitly rebuilt, rather than serving the generator's pre-quarantine database:

```sh
uv run python generator/generate.py
uv run python ingest/ingest.py --rebuild
uv run datasette shelfwise.db -m interface/metadata.yml --host 127.0.0.1 --port 8001
```

Open `http://127.0.0.1:8001/shelfwise/shortage_list?as_of_date=2026-03-16&_hide_sql=1`.

The browser returned HTTP 200 and displayed all seven expected shortage rows, including insulin glargine (40), paracetamol (50), and insulin aspart (207). The displayed times of 5.817 ms and 8.735 ms are individual interface observations, not a controlled benchmark. Datasette shut down normally after verification.

[Integrated shortage-list screenshot (10 December)](../../interface/evidence/T-28-integrated-shortage-list-2026-12-10.png) — all seven rows and the date parameter visible.

[Original T-18 screenshot](../../interface/evidence/T-18-shortage-list.png) — earlier interface evidence, retained for historical comparison.

## Review conclusion and follow-up

The normal rebuild path and the small-dataset end-to-end interface have been independently reproduced successfully within the tested scope. The full backend run also matches the committed results. This confirms Roberto's T-28 implementation progress, without claiming final project acceptance or verification of later work packages.

Recommended follow-up with the respective owners:

- Roberto: make `ingest/check.py` return a nonzero exit status on failed verification verdicts; assert complete expected answer keys and compare hold/audit contents before and after replay, not only printed totals. The separate explicit-activation suite already provides stronger replay evidence. Complete the remaining T-35 scenarios and record integrated load performance; no new load timings were captured in these runs.
- Smit and Anshpreet: reconcile reservation eligibility (T-29) and atomic picking (T-30) before treating the answer keys as final.
- Smit, Chanbopha and Ian: use the integrated database for the final index proof, benchmark and interface (T-31, T-33, T-41). Retain historical evidence separately.
- Team: independently rebuild the frozen main (T-47), complete peer review, and rehearse the live path under the professor's fair format.

No new source-code changes or collective design agreements are implied by this record.
