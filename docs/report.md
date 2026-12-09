# ShelfWise Medical — Projektbericht

**Databases (10D) · HSBI · Winter semester 2026/27**
**T-42:** [Report skeleton #75](https://github.com/shelfwise-medical/shelfwise-db/issues/75)
**Status:** Working skeleton, 9 December 2026; not the final report.
**Section contributions due:** Sunday, 13 December 2026. **Final edit:** Leviscus, Monday, 14 December 2026. **Table fair:** Thursday, 17 December 2026.

[Project README](../README.md) · [Requirements](requirements.md) · [Backlog](backlog.md) · [Sprint plan](sprint-plan.md) · [Sprint Tracker](https://github.com/orgs/shelfwise-medical/projects/1) · [Module 7 brief, Appendix C](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md#c-repository-and-report-template)

This report summarizes the repository evidence using the five headings required in Appendix C. Each named owner writes their own concise contribution, links the relevant commit, test receipt or measurement, and identifies any remaining limitation. Work on branches and use pull requests. The repository and README remain the primary evidence. The prompts and starting evidence below are not claims of final acceptance. Replace prompts with verified results before the final edit; retain unresolved limitations explicitly.

## 1. Story and contributions

**Owners: Roberto Navia Guillen (story and scope), Leviscus Njeru (contributions and coordination).**

- [ ] **Roberto:** Summarize the fictional warehouse, the named personas, the cold-room incident, the planner's stock decision, the first query, data source, the delivered vertical slice and the cut list. Explain why the problem matters to the team. Link the agreed charter and requirements; distinguish implemented features from deferred work. Related review: [T-45 #78](https://github.com/shelfwise-medical/shelfwise-db/issues/78).
- [ ] **Leviscus:** Summarize the eight members' actual contributions and ownership, including both pods, Product Owner and process keeper. Link the contribution record and evidence of implementation, testing, review, debugging and demonstration; do not treat an assignment alone as a completed contribution. Related final evidence register: [T-44 #77](https://github.com/shelfwise-medical/shelfwise-db/issues/77).

**Starting evidence:** [Story](story.md), [Charter](charter.md), [Team and contribution record](team.md), [Sprint plan](sprint-plan.md), [Requirements](requirements.md), [Demo plan](demo-plan.md). The story is fictional and the data are seeded; do not present either as actual patient or warehouse data.

## 2. Schema

**Owner: Erick Liebisch.**

- [ ] Explain the final ER model, primary and foreign keys, `STRICT` tables, key constraints and natural keys; justify normalization (3NF) and the eventual stored/calculated-stock choice with T-33 evidence.
- [ ] Explain room-level quarantine, the movement ledger, order/line/allocation relationships, and the final constraint and trigger installation contract. Link the final diagram and schema notes.
- [ ] Link the constraint rejection suite and exact SQLite errors; distinguish focused date/time tests from the broader T-06 suite. Record any intentionally unenforced rule.

**Work packages:** [T-39 #72](https://github.com/shelfwise-medical/shelfwise-db/issues/72), [T-27 #60](https://github.com/shelfwise-medical/shelfwise-db/issues/60), [T-06 carry-over #28](https://github.com/shelfwise-medical/shelfwise-db/issues/28), [T-33 #66](https://github.com/shelfwise-medical/shelfwise-db/issues/66).

**Starting evidence:** [Schema](../schema/schema.sql), [ER diagram](../schema/er-diagram.md), [Schema notes](../schema/notes.md), [Decision record](decision-record.md), [PR #57 date/replay corrections](https://github.com/shelfwise-medical/shelfwise-db/pull/57), [PR #83 trigger/index consolidation](https://github.com/shelfwise-medical/shelfwise-db/pull/83), [T-27 test receipt](../integrity/tests-t27.out). The canonical T-10/T-11 triggers remain in the schema; cold-chain SQL resides in `integrity/`. The final location convention is subject to Product Owner confirmation.

## 3. Ingestion

**Owner: Roberto Navia Guillen.**

- [ ] Describe seed 42, small/full datasets, raw CSV sources and reproducibility. State actual row counts, fingerprints or equivalent evidence.
- [ ] Explain the fixed schema/trigger installation and load order, bound parameters, natural-key UPSERT/conflict behavior and transaction boundaries. Show a fresh build and a second load with unchanged content, zero rejects and zero foreign-key violations on valid data.
- [ ] Link the final `ingest/check.py` and receipts, including cold-chain hold counts, audit counts and the insulin answer key. State rebuild commands as actually verified. Distinguish the pre-quarantine generator from the integrated ingestion result.
- [ ] Summarize reliability behavior and refer to the failure-injection evidence in section 5.

**Work packages:** [T-28 #61](https://github.com/shelfwise-medical/shelfwise-db/issues/61), [T-35 #68](https://github.com/shelfwise-medical/shelfwise-db/issues/68), [T-47 #80](https://github.com/shelfwise-medical/shelfwise-db/issues/80).

**Starting evidence:** [Generator](../generator/generate.py), [Generator instructions](../generator/README.md), [Loader](../ingest/ingest.py), [Ingestion check](../ingest/check.py), [Ingestion evidence](../ingest/evidence/), [Explicit cold-chain CSV compatibility test](../integrity/test_cold_chain_ingest.py), [Compatibility receipt](../integrity/tests-cold-chain-integrated.out). At 9 December, explicit pre-load activation has been verified, but normal `--rebuild` activation and final fresh-clone evidence are pending T-28/T-47.

## 4. Queries and index evidence

**Owner: Smit Vekariya.**

- [ ] State the headline query and explain safe available stock, strict expiry, allocated-only reservations, room-level holds and the agreed T-29 rule for invalidated reservations. Link the fixture and final small/full answer keys, clearly identifying baseline versus post-excursion results.
- [ ] Collect the named UC1–UC7 queries from their owners into `queries/queries.sql`, with bound parameters and one committed output for each. Link the final Datasette interface evidence supplied by Ian (T-41); Ian remains the interface/demo owner.
- [ ] Present a controlled before/after index comparison using `EXPLAIN QUERY PLAN`, five interleaved full-dataset timings, median and min–max. State the tested index, dataset, method, units and conclusion. Explain the result rather than just pasting a timing.

**Work packages:** [T-29 #62](https://github.com/shelfwise-medical/shelfwise-db/issues/62), [T-31 #64](https://github.com/shelfwise-medical/shelfwise-db/issues/64), [T-40 #73](https://github.com/shelfwise-medical/shelfwise-db/issues/73), [T-37 #70](https://github.com/shelfwise-medical/shelfwise-db/issues/70), [T-38 #71](https://github.com/shelfwise-medical/shelfwise-db/issues/71), [T-41 #74](https://github.com/shelfwise-medical/shelfwise-db/issues/74).

**Starting evidence:** [Query definitions](../queries/definitions.md), [First query](../queries/first-query.sql), [Decision record](decision-record.md), [Benchmark directory](benchmarks/), [T-27 lookup plan and single-run measurements](../integrity/tests-t27.out), [Datasette configuration](../interface/metadata.yml), [Interface instructions](../interface/README.md). T-27 is not the final five-run T-31 index proof. Do not claim the reservation rule or all seven named queries are complete until the corresponding evidence exists.

## 5. Security, integrity and evaluation

**Owners: Anshpreet Singh (order integrity), Chengpu Li (cold-chain integrity), Smit Vekariya (injection), Chanbopha Rin (benchmark), Roberto Navia Guillen (concurrency and reliability).**

- [ ] **Anshpreet:** Explain atomic picking, allowed transitions, FEFO and cancellation compensation. Show the accepted and rejected cases, including held/expired stock and all-or-nothing transaction behavior. Link [T-30 #63](https://github.com/shelfwise-medical/shelfwise-db/issues/63), [T-36 #69](https://github.com/shelfwise-medical/shelfwise-db/issues/69) and [T-37 #70](https://github.com/shelfwise-medical/shelfwise-db/issues/70). Starting evidence: [Order rules](../integrity/order-rules.md), [T-10/T-11 receipts](../integrity/), [T-27 receipt](../integrity/tests-t27.out).
- [ ] **Chengpu:** Explain the product-specific 30-minute excursion rule, room-level hold, quality closure, release/destruction audit and incident/recall queries. Link the agreed Decision D and integrated small/full evidence; distinguish role-field checks from authenticated identity and record any remaining audit limitation. Link [T-04/T-12/T-13 carry-over #31](https://github.com/shelfwise-medical/shelfwise-db/issues/31) and [T-38 #71](https://github.com/shelfwise-medical/shelfwise-db/issues/71). Starting evidence: [Cold-chain rules](../integrity/cold-chain-rules.md), [SQL](../integrity/cold-chain.sql), [Integration notes](../integrity/cold-chain-integration.md), [63-check receipt](../integrity/tests-cold-chain-integrated.out), [PR #16](https://github.com/shelfwise-medical/shelfwise-db/pull/16).
- [ ] **Smit:** Describe bound parameters at the external input boundary and show the injection self-test: vulnerable string-built query versus safe bound query in a disposable test. Link [T-32 #65](https://github.com/shelfwise-medical/shelfwise-db/issues/65), the script and committed output; check the final named queries and interface inputs. Do not claim security of untested inputs.
- [ ] **Chanbopha:** Compare calculated versus stored stock under the final rules. Establish identical answers before comparing read time, write cost and storage; report measured values and recommendation. Link [T-33 #66](https://github.com/shelfwise-medical/shelfwise-db/issues/66), [preliminary report](benchmarks/Plan%26Report/benchmark_report.md) and final benchmark evidence separately.
- [ ] **Roberto:** Report concurrent sensor, picker and receiving writers with/without WAL and `busy_timeout`, lock counts and measured engine recommendation. Report missing-file, corrupt-row and truncated-last-line handling with rejects evidence and transaction consistency. Link [T-34 #67](https://github.com/shelfwise-medical/shelfwise-db/issues/67), [T-35 #68](https://github.com/shelfwise-medical/shelfwise-db/issues/68), [decision record](decision-record.md) and final test receipts.

**Shared evidence and final evaluation:** Link the [AI verification log](ai-log.md), [Requirements](requirements.md), [Demo plan](demo-plan.md) and [T-47 frozen-main verification #80](https://github.com/shelfwise-medical/shelfwise-db/issues/80) when available. Ian supplies the final interface/demo and rehearsal evidence ([T-41 #74](https://github.com/shelfwise-medical/shelfwise-db/issues/74), [T-43 #76](https://github.com/shelfwise-medical/shelfwise-db/issues/76), [T-46 #79](https://github.com/shelfwise-medical/shelfwise-db/issues/79)); Leviscus integrates the summary during the final edit. Each member writes their own authentic AI-log and portfolio reflection contribution; link the actual reflection file under [T-49 #82](https://github.com/shelfwise-medical/shelfwise-db/issues/82).

**Starting verification boundary (9 December):** PRs #57, #83, #56 and #16 are merged; `main` at `f609f09` matches the tested cold-chain candidate. T-27 recorded 94/94 focused and 27/27 integration checks, full baseline generation 38.268 s, rebuild 34.478 s, repeat 3.222 s. Cold-chain checks recorded 31/31 replay/fixture and 32/32 CSV compatibility checks (overlapping scenarios), 11/96 holds, one opening audit per hold, insulin shortage 40 in both datasets, zero valid-load rejects and exact replay stability. Full explicitly activated ingestion took 73.132 s, not a controlled comparison with the earlier baseline. Final T-28 default integration, T-04 formal agreement, broader T-06/T-13 coverage, T-29/T-30 and final measured proof remain outstanding. These observations are starting evidence, not final system acceptance or a production safety guarantee.
