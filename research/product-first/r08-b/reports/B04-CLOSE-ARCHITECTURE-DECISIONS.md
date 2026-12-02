# B04-CLOSE Architecture Decisions

Date: 2026-12-02  
Status: research candidate architecture for B05/B06. Not R09 production freeze.  
Product baseline: `conversations/2026-12-02-ditto-v5-matching-learning-flywheel-original-reply.md` (`fad3acb`).

## Decision summary

| component | decision | rationale | status |
| --- | --- | --- | --- |
| C1 structured recall | **default** | strongest reliable discovery lane in B04 | candidate |
| C3 shared/complementary experience | **default** | complementary coverage beyond pure similarity | candidate |
| C2 open semantic | **optional supplement** | equal-info studies did not show independent gain | optional |
| C4 fusion | **configurable** | needed to combine lanes; weights UNVERIFIED | candidate |
| E0 deterministic rules | **mandatory baseline** | cheap, reproducible, 27/48 strict exact | required |
| E1 single-model bidirectional | **default LLM architecture candidate** | Hy4 Flash 30/48; Claude 32/48; better cost profile than E2 | candidate |
| E2 independent dual reasoning | **optional** | no consistent gain over E1 on Hy4; higher cost | optional |
| E3 scenario simulation | **optional**; prefer post-match interaction advice | exact gain 0 on development sample; useful diagnostic scenarios | optional |
| E4 counterexample review | **optional** | exact gain 0; schema fragility; offline coercion needed | optional |
| Eligibility Gate | **mandatory independent** | never replaced by LLM judgment | required |
| Evidence Validator | **mandatory independent** | revisions/scenarios must pass evidence gates | required |
| Full E0→E1→E2→E3→E4 serial default | **reject** | cost without proven exact gain | rejected as default |

## Relationship Intelligence placement in V5 funnel

```text
L1 Eligibility Gate (deterministic)
L2 C1 + C3 (+ optional C2) → C4 fusion
L3 low-cost ranking / utility preview (B05)
L4 E0 + E1 (+ optional E2/E3/E4)
L5 global matching (B05)
L6 delivery / date suggestions (E3-like content may help here)
```

## Safety invariants

- Eligibility Gate ≠ Evidence Validator ≠ Recommendation publisher.
- Model hypotheses remain `MODEL_INFERENCE_NOT_USER_EVIDENCE`.
- Hard boundaries cannot be outweighed by similarity or utility scores.
- Cache reuse must re-check realtime auth/eligibility.
- `publishesMatch=false` until Decision Intelligence + realtime gates say otherwise.

## Explicit non-decisions

- Production model winner: **not chosen**.
- Utility aggregation formula: **UNVERIFIED** (B05-01).
- Funnel candidate counts: **UNVERIFIED config**.
- Training framework / feature store physical schema: deferred to R09 after learning contracts.

`publishesMatch=false`  
`finalRecommendation=false`
