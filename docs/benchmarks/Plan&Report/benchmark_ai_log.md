### Entry 004: Benchmark 

**Date:** 4 December 2026 

**Member:** Chanbopha Rin

**AI tool:** ChatGPT

**Task:** Sprint 1 benchmark plan; T-22 AI documentation.

**What AI produced:**

ChatGPT helped define Design A (calculate stock from the movement ledger at query time) and Design B (maintain a stock summary using a trigger). It suggested measuring shortage-query time, the cost of inserting 10,000 movements, and storage, using equivalent seeded datasets and correctness checks.

**What was wrong, uncertain or incomplete:**

The initial methodology needed more explicit cache controls and replay testing. A benchmark cannot be fair if the two designs use different reservation, expiry or quarantine rules. AI also initially suggested adding median and min/max reporting without recognizing that these were already included in my plan.

**What I accepted, corrected or rejected:**

I retained the read/write/storage comparison, warm-up runs, five interleaved repetitions and median/min/max spread. I identified the need to clarify cache conditions and duplicate/replay tests rather than rewrite the existing methodology. Correctness remains a prerequisite for performance comparison.

**How I verified the result:**

I compared the benchmark plan with the team's requirements and checked Sections 6–8 for the measurement protocol, results templates and correctness checks. PR #35 was reviewed and merged on 4 December. This verifies acceptance of the planning documents, not experimental performance.

**Evidence links:**

- [Benchmark plan](/docs/benchmarks/benchmark_plan.md )


**Lesson learned:** Check AI recommendations against existing documentation and project requirements before making changes.

### Entry 005: Numerical benchmark prediction

**Date:** 4 December 2026 (retrospective)
**Member:** Chanbopha Rin
**AI tool:** ChatGPT
**Task:** T-16 — Numerical prediction before measurement.

**What AI produced:**

AI proposed relative estimates using Design A as the 100% baseline: Design B read time of 50%, write time of 120%, and storage of 105%.

**What was wrong, uncertain or incomplete:**

These percentages were assumptions, not values calculated from the schema or measured on the full dataset. I questioned how AI obtained each percentage and whether the additional write cost would be a reasonable trade-off.

**What I accepted, corrected or rejected:**

I accepted the estimates only as testable hypotheses: precomputed totals may reduce read time, trigger maintenance may increase write time, and the additional summary table and indexes may increase storage. I documented the reasoning and uncertainty rather than presenting the numbers as facts.

**How I verified the result:**

I checked that the baseline explicitly identifies the percentages as estimates and records the assumptions before measurement. PR #35 was reviewed and merged on 4 December. The numerical predictions themselves remain unverified until T-17.

**Evidence links:**

- [Numerical prediction](benchmarks/benchmark_baseline.md)
- [PR #35](https://github.com/shelfwise-medical/shelfwise-db/pull/35)

**Lesson learned:** AI-generated estimates are useful for hypotheses but must not be confused with measured evidence.

### Entry 006 — Stock-summary write overhead and operational performance

**Date:** 4 December 2026 (draft; measurement follow-up pending)
**Member:** Chanbopha Rin
**AI tool:** ChatGPT
**Task:** T-17 — Compare Design A and Design B; T-22 — Document AI assistance and verification.

**What AI produced:**

I asked AI whether Design B could delay sales or stock-controller operations because the stock summary must be updated for every stock movement. I considered a situation where a salesperson wants to sell one unit while ten units are in stock and the stock controller is updating inventory at the same time. I also asked whether a bulk receipt of 100 units requires counting each unit separately.

AI explained that the trigger can update the existing summary incrementally (for example, `qty = qty + 100` for one movement row representing 100 units), rather than summing the entire movement history again. If the receipt is represented by 100 separate movement rows, a row-level trigger runs 100 times. AI initially reassured me that sales could proceed normally when sufficient stock was available and explained SQLite's write-lock behaviour.

**What was wrong, uncertain or incomplete:**

The reassurance that sales would not be affected was too strong. The trigger runs within the write transaction and adds work. SQLite permits only one writer at a time, so a sale requiring a database write may have to wait or retry while another write transaction is active, even if the previous stock summary shows sufficient stock. A read may see an earlier committed snapshot, but that does not authorize a sale without a valid transactional stock check. The predicted 20% overhead concerns the 10,000-movement workload, not measured individual sale latency or concurrent-user waiting time.

**What I accepted, corrected or rejected:**

I accepted incremental stock-summary maintenance as the proposed Design B mechanism. I rejected the assumption that sufficient stock guarantees zero waiting. Both designs must enforce safe stock availability, including reservation, expiry and quarantine rules. I will evaluate whether the read benefit justifies the measured write overhead and additional storage, rather than assuming Design B is superior.

**How I verified the result:**

- Completed: questioned the AI explanation and checked the distinction between the documented bulk-write prediction and individual sales latency. No operational performance has been measured yet.
- Planned: use equivalent full seeded datasets and the agreed shortage query; verify summary totals against the ledger at the required batch/location granularity, equivalent query outputs, replay/duplicate behaviour and expired/quarantined stock cases.
- Planned: exclude warm-up runs, use consistent cache conditions, perform at least five interleaved measured runs per design, reset write-test databases, insert 10,000 equivalent movements and measure storage using `dbstat` where available.
- Optional operational follow-up (not a confirmed T-17 requirement): test concurrent sales and stock updates using separate SQLite connections, identical transaction settings and valid stock checks. Record sale latency, lock waiting/retries and correctness for both designs. Without this test, do not claim that sales are unaffected.

**T-17 measurement follow-up — pending:**

| Metric | Design B prediction (A = 100%) | Design A actual | Design B actual | B/A actual |
|---|---:|---|---|---|
| Shortage query read time | 50% | Pending | Pending | Pending |
| Insert 10,000 movements | 120% | Pending | Pending | Pending |
| Storage | 105% | Pending | Pending | Pending |

- Raw read/write runs, median, minimum, maximum and spread: Pending.
- Correctness verification: Pending.
- Concurrent sale latency and lock waiting: Not measured; optional follow-up.
- Actual AI implementation suggestions, errors and corrections: Record after implementation.
- Prediction comparison and final design recommendation: Pending.

**Evidence links:**

- [Benchmark plan](benchmarks/benchmark_plan.md)
- [Numerical prediction](benchmarks/benchmark_baseline.md)
- T-17 script, raw measurements and results: Add links after completion.

**Lesson learned:** Incremental updates avoid repeated aggregation but do not eliminate write overhead or lock contention. Bulk-write performance and individual sale responsiveness are different metrics. Operational impact must be tested before making guarantees.
