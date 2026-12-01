# Ditto V5 Master Plan

**Product:** AI Relationship Intelligence Engine / AI 关系智能引擎  
**Status:** Approved for M00/M01 execution on `feature/v5-engineering`  
**Strategy:** Product First + Research Driven + Engineering Parallel  
**Production:** NO-GO until Production Release Acceptance

This file is the durable control-plane copy of the approved Master Plan. Detailed evidence lives in `research/` (research branches) and `docs/v4/`. Do not treat development eval scores as production accuracy.

## Closed loop

Register → Onboarding → Trusted knowledge → Message Ditto → Eligible discovery → Bidirectional assessment → Constrained match decision → Mutual confirmation → Date plan → Real feedback → Knowledge update → Next discovery

## Locked recommendations

1. Modular monolith: Java 17 + Spring Boot + React H5 + PostgreSQL 16; Qdrant derived only.
2. No multi-Agent runtime by default. Logical User Agent = persistent knowledge + workflows.
3. MVP path: fail-closed eligibility → C1/C3 (C2 off by default) → E0 + E1-style LLM → server validation → strategy gates → global match → human confirm → learning proposals.
4. Reuse V3 shell; V4 is research-only patterns; new V5 knowledge tables via new Flyway versions.
5. Never edit frozen `WeekRunner`, `Scorer`, `MatchingSolver`, `BlossomMatcher`.

## Work lines

| Line | Role |
| --- | --- |
| Product implementation | Vertical slices M01–M07 on engineering branches |
| Research backlog | Domestic D02–D18, E3/E4, holdout, B03 formal — non-blocking except listed gates |
| Production release gates | Consent, erasure, fail-closed, compliance — block open users |

## Milestone map

| M | Goal |
| --- | --- |
| M00 | Research freeze + plans + rules + branch policy |
| M01 | Foundation: packages, Model Gateway facade, consent UX, knowledge Flyway draft |
| M02 | User Intelligence vertical slice |
| M03 | Relationship Intelligence vertical slice |
| M04 | Decision Intelligence + match offer |
| M05 | Dating flow |
| M06 | Learning feedback loop |
| M07 | Full MVP integration + ops |
| M08 | Controlled users + hardening |
| M09 | P1/P2 enhancements |

## Evidence boundary (research branch assets)

- Claude E1/E2 exact 32/31 of 48; Hy4 Flash 30/30 of 48; E0 27/48
- Reference is `REFERENCE_RULE_OVERLAP`, not human gold
- `publishesMatch=false`
- Stop receipt: research branch `B04-E1-E2-DOMESTIC-STOP-RECEIPT.md`

See also: [PROJECT-STATUS.md](PROJECT-STATUS.md), [PRODUCT-SCOPE.md](PRODUCT-SCOPE.md), [ARCHITECTURE.md](ARCHITECTURE.md), [REUSE-MATRIX.md](REUSE-MATRIX.md), [MODEL-STRATEGY.md](MODEL-STRATEGY.md), [RESEARCH-BACKLOG.md](RESEARCH-BACKLOG.md), [DECISION-LOG.md](DECISION-LOG.md), [RISK-REGISTER.md](RISK-REGISTER.md), [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md), [TASK-DEPENDENCIES.md](TASK-DEPENDENCIES.md), [GIT-BRANCH-POLICY.md](GIT-BRANCH-POLICY.md).
