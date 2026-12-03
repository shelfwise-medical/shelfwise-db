# ShelfWise Medical — AI Assistance and Verification Log

**Module 7 — Final Database Project**
**Work package:** T-22 · [Issue #27](https://github.com/shelfwise-medical/shelfwise-db/issues/27)
**Started:** 3 December 2026
**Coordinator:** Leviscus Njeru

[Project home](../README.md) · [Requirements](requirements.md) · [Team responsibilities](team.md)

## 1. Purpose

This log documents how the team uses AI tools during the project and, more importantly, how we evaluate their suggestions.

AI-generated material is treated as a proposal, not as verified evidence. Each entry should identify:

1. The task and AI tool used.
2. What the AI produced or recommended.
3. What was incorrect, incomplete or uncertain.
4. What the team accepted, corrected or rejected.
5. The evidence used to verify the final decision.

Only actual AI interactions and verification activities should be recorded. Team members remain responsible for their own contributions.

## 2. Recorded AI interactions

### Entry 001 — Benchmark documentation review

**Date:** 3 December 2026
**Member:** Leviscus Njeru
**AI tool:** ChatGPT
**Task:** Review Sprint 2 repository progress and Chanbopha's PR #35 against the course requirements.

**What AI produced:**

ChatGPT identified a possible documentation-maintenance concern: PR #35 introduced a benchmark plan under `docs/benchmarks/`, while the existing plan remained at `docs/benchmark.md`. It recommended establishing one canonical source before merging.

**What was challenged:**

The review risked treating the new directory as an obstacle to accepting Chanbopha's valid contribution without first giving sufficient weight to the professor's explicit evidence checklist.

**Human verification:**

I checked the official Module 7 workbook and identified its requirement for benchmark evidence under `docs/benchmarks/`.

I also examined the actual PR changes, including the numerical prediction and the existing benchmark plan.

**Correction and decision:**

I rejected any implication that Chanbopha's chosen directory was incorrect. The professor's guidance takes precedence over our earlier repository layout.

The remaining duplication concern is administrative: we should designate `docs/benchmarks/` as the canonical location and update references to the older plan as appropriate.

**Outcome:** AI recommendation corrected following source verification. PR #35 remains subject to normal acceptance and merge checks; no completed merge is claimed here.

**Verification evidence:**

- [Official Module 7 project brief](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md)
- [PR #35 — Chanbopha's benchmark prediction](https://github.com/shelfwise-medical/shelfwise-db/pull/35)
- [Original benchmark plan](benchmark.md)

**Lesson:** A plausible AI recommendation about repository organization must be checked against the instructor's requirements before it influences acceptance decisions.

## 3. Team contributions — awaiting individual entries

Each member should contribute at least one genuine example from their own project work.

| Member | Workstream | AI-log entry |
|---|---|---|
| Leviscus Njeru | Coordination and documentation | Entry 001 |
| Erick Liebisch | Schema and constraints | Pending |
| Roberto Navia Guillen | Generator and ingestion | Pending |
| Anshpreet Singh | Order and stock integrity | Pending |
| Chengpu Li | Cold-chain integrity | Pending |
| Smit Vekariya | Queries and indexes | Pending |
| Chanbopha Rin | Benchmarking | Pending |
| Ian Okach | Interface and demonstration | Pending |

**Target:** Monday, 7 December 2026.

## 4. Template for additional entries

### Entry NNN — Short descriptive title

**Date:**
**Member:**
**AI tool:**
**Task:**

**What AI produced:**

**What was wrong, uncertain or incomplete:**

**What I accepted, corrected or rejected:**

**How I verified the result:**

**Evidence links:**

**Lesson learned:**

---

**Completion rule:** An AI entry is accepted only when it describes an actual interaction and a real verification action. Do not invent mistakes, test results or conversations to fill the log.