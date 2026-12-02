# B05-02 Input Gate Supplement

## B05-01 audit follow-ups absorbed

1. Evidence digest must bind actual feature/evidence content (`EVIDENCE_DIGEST_NOT_BOUND_TO_CONTENT` rejects historical receipts).
2. FeatureSnapshotId / DirectionalUtilityId use schema `b05-02-*-0.1` binding pair/direction/purpose/revisions/content/policy digests + run identity.
3. Multi-scope same-dimension hypotheses → diagnostic isolation; not selectable decision edges.
4. `snapshotAsOf` is a real timestamp field; revision strings are not times.

Historical B05-01 run artifacts were not modified.

## Source edge reconciliation (layer 1)

Filtered HARMONIC + SYNTHETIC_THRESHOLDS + RESEARCH_ELIGIBLE: **4** (expected 4).

| pairId | recomputed pair utility | consumable historical | consumable complete synthetic receipt | historical reject |
| --- | ---: | --- | --- | --- |
| u01__u02__ROMANTIC_MATCH | 88.99 | False | True | EVIDENCE_DIGEST_NOT_BOUND_TO_CONTENT |
| u40__u41__ROMANTIC_MATCH | 61.82 | False | True | EVIDENCE_DIGEST_NOT_BOUND_TO_CONTENT |
| u50__u51__ROMANTIC_MATCH | 70.00 | False | True | EVIDENCE_DIGEST_NOT_BOUND_TO_CONTENT |
| u60__u61__ROMANTIC_MATCH | 76.03 | False | True | EVIDENCE_DIGEST_NOT_BOUND_TO_CONTENT |

- Consumable via historical receipts: **0**
- Consumable via complete synthetic research receipts: **4**
- Synthetic receipts validate research contracts only; not production authorization.

`publishesMatch=false`  
`finalRecommendation=false`
