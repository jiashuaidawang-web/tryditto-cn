# B04-E3/E4 Stop Receipt

Date: 2026-12-02  
Branch: `research/r08-b-model-validation`  
Final run: `b04-e3-e4-20261202T013213Z`  
Prior incomplete run (preserved): `b04-e3-e4-20261202T011013Z`  
Variant: E1→E3→E4 (`E3-E1-BASED` / `E4-E1-BASED`)  
Model: `hy4-flash` @ TokenHub  

## Final status

Completed. `stopped=null`. No winner. `publishesMatch=false`. `finalRecommendation=false`. `effectiveRecommendation=false`.

## Chat budget

| lane | calls | notes |
| --- | --- | --- |
| probe | 1 | OK |
| E3 | 13 paid + 11 reused | all 24 PARSED |
| E4 | 24 | all 24 PARSED after offline string-list coercion |
| total paid chat | 38 / 49 | reused E3 not paid |

Management `GET /v1/models`: 1.

Tokens (paid only): input 199353, output 58367, reasoning 0. Cost: unavailable.

## Offline reprocess note

Four E4 bodies initially failed `SCHEMA_FAILED:REVIEWS` because `missingEvidence` was a bare string. Structural coercion `string→[string]` (no new model calls, no invented text) recovered all four. Recorded as `offlineReprocess=STRING_LIST_COERCION`.

## Strict exact / 48

| strategy | exact |
| --- | --- |
| E0 | 27 |
| E1 (frozen Hy4 Flash) | 30 |
| E2 (historical contrast) | 30 |
| E1+E3 | 30 |
| E1+E3+E4 | 30 |

Gains/regressions vs completed lanes: E3 over E1 0/0; E4 over E3 0/0.

## Research non-claims

- Not production acceptance.
- Not independent holdout.
- Scenario existence ≠ relationship SUPPORTED.
- SUPPORTED_COMPONENTS ≠ real consent.
- Next control stage: **B04-CLOSE**, not unlimited expansion of relationship-reasoning experiments.
