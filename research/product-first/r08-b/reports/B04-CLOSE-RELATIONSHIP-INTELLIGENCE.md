# B04-CLOSE — Relationship Intelligence 收口

Date: 2026-12-02  
Branch: `research/r08-b-model-validation`  
Baseline commits: E3/E4 audit `5df04ad` → product archive `fad3acb` → this closeout.  
Product design baseline: `research/product-first/conversations/2026-12-02-ditto-v5-matching-learning-flywheel-original-reply.md`  
External model calls this round: **0**.

## Status

| gate | status |
| --- | --- |
| B04 Development Research | `CLOSED_WITH_LIMITATIONS` |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| `publishesMatch` | `false` |
| `finalRecommendation` | `false` |

Next stage: **B05-01 Directional Utility & Personal Matching Policy**. Do not open a new B04 research branch.

## Confirmed product direction (design, not validated algorithms)

1. Ditto V5 core intelligence loop: understand → discover → bidirectional reason → decide → interact → learn.
2. Multi-stage matching funnel L0–L6.
3. Long-term proprietary matching model fed by authorized real outcomes.

Utility formulas, policy weights, candidate counts, and model choices remain **UNVERIFIED research candidates**.

## What B04 established

| stage | question | real experiment | sample | model/params | main result | evidence grade |
| --- | --- | --- | --- | --- | --- | --- |
| B04-F01 | Separate assessment / eligibility / recommendation | Offline projection on frozen directions | 240 directions / 120 pairs | deterministic | effective RECOMMEND 28; publishesMatch=0 | engineering contract |
| C0 | Eligibility reduction | Deterministic gate | 48 users / 2256 pairs | rules | eligible 784; reject 1262; wait 210 | deterministic |
| C1 | Structured recall | Offline retrieval | development pool | C1-A/B/C | strong structural recall; 0 eligibility violations | development |
| C2 | Open semantic recall | Local/offline diagnosis | L4-B equal-info | embeddings / open text | no independent gain over C1 under equal info | development / negative |
| C3 | Shared experience & complementarity | Rule/activity lanes | same pool | deterministic relations | Recall@5/10/20 0.6754/0.8596/1.0000 | development |
| C4 | Fusion | Frozen equal-weight RRF | C02.1 K=10 | offline fusion | C1 already covers known positives; C2 can displace 1; C3 adds positives | development |
| E0 | Deterministic reasoning baseline | Offline rules | 24-pair cohort / 48 dirs | E0 rules | strict exact **27/48** | development baseline |
| E1 Claude | Single-model bidirectional | Live chat | 24 pairs | claude-sonnet-4-6 | exact **32/48** | development contrast |
| E2 Claude | Independent directional | Live chat | 24 pairs | same | exact **31/48** | development contrast |
| E1 Hy4 Flash | Domestic single-model | Live chat | 24 pairs | hy4-flash | exact **30/48** | development candidate |
| E2 Hy4 Flash | Domestic independent | Live chat | 24 pairs | hy4-flash | exact **30/48** | development contrast |
| E3 | Scenario simulation on frozen E1 | Live + offline gate | 24 pairs | hy4-flash, maxTokens 4096, thinking disabled | scenarios useful diagnostically; exact stays **30/48**; gain 0 | development / optional |
| E4 | Counterexample review | Live + offline coercion/gate | 24 pairs | same | reviews produced; exact stays **30/48**; gain 0 | development / optional |

Reference comparison remains `REFERENCE_RULE_OVERLAP`, not independent human gold.

## Limitations retained

- No independent human reference / formal holdout.
- No remaining domestic family completion (D02–D18 backlog).
- No E2 cross-model re-run for E3/E4 chain (this round used E1-based variant).
- No independent product-effectiveness measurement.
- E3/E4 cumulative actual chat **62** vs approved **49** (overage **13**); future budgets bind to experiment family, not new `runId`.
- Offline `STRING_LIST_COERCION` recovered 4 E4 bodies; that is **not** original schema adherence.
- Revision/scenario offline gate found additional uncited-boundary and ownership issues; entailment stays `EVIDENCE_ENTAILMENT_UNVERIFIED`.

## Business value

B04 produced a usable research pipeline for eligibility, multi-lane discovery, and evidence-scoped relationship assessment. It did **not** prove production matching quality. LLM relationship reasoning is a component, not the whole engine.

## Architecture recommendation (candidate)

See `B04-CLOSE-ARCHITECTURE-DECISIONS.md`.

Default candidate path: **C1 + C3 (+ optional C2) → C4 configurable fusion → E0 rules → E1 LLM**. E2/E3/E4 optional. Eligibility Gate and Evidence Validator remain mandatory and independent. Do not default to full E0→E1→E2→E3→E4 serial calling.

## Research backlog (does not block B05 research)

- B03 formal semantic acceptance
- Independent human reference
- Independent holdout
- Remaining domestic models
- E2 cross-model contrast
- Independent E3 scenario value study
- E4 semantic-review gain study
- Real product-effectiveness validation

Production gates unchanged: Semantic Accuracy `UNRESOLVED`; Product Effectiveness `NOT_RUN`; Production Release `NO-GO`.

`publishesMatch=false`  
`finalRecommendation=false`
