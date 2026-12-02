# Ditto V5 Master Plan

**Product:** AI Relationship Intelligence Engine / AI 关系智能引擎  
**Architecture:** V1.0 locked — see [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md)  
**Status:** R10-M0 in progress on `feature/v5-r10-m0-rebaseline`  
**Strategy:** Product First + Research Driven + Engineering Parallel  
**Production:** NO-GO until Production Release Acceptance

This file is the durable control-plane copy of the approved Master Plan. Detailed evidence lives in `research/` (research branches) and locked R09 docs. Do not treat development eval scores as production accuracy.

## Closed loop

Register → Onboarding → Trusted knowledge → Message Ditto → Eligible discovery → Bidirectional assessment → Constrained match decision → Mutual confirmation → Date plan → Real feedback → Knowledge update → Next discovery

## Locked recommendations (V1.0)

1. Modular monolith: Java 17 + Spring Boot + React H5 + PostgreSQL; Qdrant derived only.
2. No multi-Agent runtime by default. Logical User Agent = persistent knowledge + workflows.
3. Four engines + six knowledge dims + five relationship dims + L0–L6 + constrained global match; empty match OK; hard boundaries.
4. Reuse V3 shell; V4 research-only patterns; new V5 knowledge tables via new Flyway versions (do not rewrite history).
5. Never edit frozen `WeekRunner`, `Scorer`, `MatchingSolver`, `BlossomMatcher`.
6. Unified Model Gateway; paid calls kill-switched; research/synth data not training corpus.

## Work lines

| Line | Role |
| --- | --- |
| Product implementation | R10-M0…M13 vertical slices on engineering branches |
| Research backlog | Domestic D02–D18, E3/E4, holdout, B03 formal — non-blocking except listed gates |
| Production release gates | Consent, erasure, fail-closed, compliance — block open users |

## Milestone map (R10)

| M | Goal | Notes |
| --- | --- | --- |
| M00 | Research freeze + plans + rules + branch policy | Delivered (control plane) |
| M01 | Foundation scaffold | Delivered scaffold ≠ product loops |
| **R10-M0** | Architecture sync & safety rebaseline | **Current** |
| R10-M1 | Identity, eligibility, purpose-specific consent | Next candidate after M0 audit |
| R10-M2 | User Intelligence (maps old M02) | Not default next; learning data starts |
| R10-M3 | Message Ditto + proposals | |
| R10-M4 | Discovery / relationship evidence | |
| R10-M5 | Assessment / personal strategy features | |
| R10-M6 | MatchingRun / global solve | |
| R10-M7 | Invitation / mutual accept-reject | |
| R10-M8 | Date plan + real interaction feedback | |
| R10-M9 | Personal learning flywheel | |
| R10-M10 | Global training data governance | Not first collection |
| R10-M11+ | Eval / pilot prep / ops | See research roadmap |

Legacy labels M02–M09 in older plans map into R10-M2+; **do not blind-continue old M02**.

## Learning data through milestones

| Milestone | Must accrue |
| --- | --- |
| M2 | Knowledge, evidence, confirmation, revision, snapshots |
| M3 | Message source, incremental knowledge, proposals, confirmation |
| M4 | Candidate set, recall source, keep/drop, bidirectional relationship evidence |
| M5 | Decision-time features, personal strategy, direction utility, versions |
| M6 | Full necessary candidate graph, MatchingRun, objective, selected/unselected reasons |
| M7 | Exposure, invite, independent accept/reject |
| M8 | Date plan versions, real interaction, feedback |
| M9 | Personal learning events, preference hypotheses, user confirm, knowledge/strategy evolution |
| M10 | Auth check, temporal governance, multi-task labels, dataset mgmt, evaluation |

Forbidden: start collecting only at M10; forge historical features; store only successes; treat unexposed as negatives; use match consent as training consent.

## Evidence boundary

- Claude E1/E2 / Hy4 Flash scores are development evidence only
- Reference is `REFERENCE_RULE_OVERLAP`, not human gold
- `publishesMatch=false`

See also: [PROJECT-STATUS.md](PROJECT-STATUS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md), [MODEL-STRATEGY.md](MODEL-STRATEGY.md), [RESEARCH-BACKLOG.md](RESEARCH-BACKLOG.md), [RISK-REGISTER.md](RISK-REGISTER.md), [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md), [TASK-DEPENDENCIES.md](TASK-DEPENDENCIES.md).
