# B05-02 → B05-03 Handoff

## Match Delivery Input Contract (research)

Selected research matching decisions provide:

- both users + purpose
- eligibility / authorization receipts (synthetic research binding)
- decision validity window
- evidence needed for explanation
- current unknowns / limits
- matching decision version + candidate source + funnelConfigId
- directional utilities + raw bidirectional utility + fairness bonus + optimize weight
- re-check conditions before any real delivery

Selected ≠ invited ≠ mutually accepted ≠ date commitment. No production publish authority.

Artifact pointer: run `b05-02-20261202T060000Z` `matching-decision-records.jsonl.gz` where `selected=true`.

## Provisional research recommendations (not production winners)

| item | suggestion | caveat |
| --- | --- | --- |
| optimizer | G2 NetworkX max-weight (`maxcardinality=False`) on graphs that fit compute | N=10000 needs truncation or alternate solver; full-sparse G1 remains coverage baseline |
| funnel | Funnel-Base (100/30/10) | Wide as offline contrast; Compact trades ~2% N=100 obj for fewer L4 tasks |
| graph mode | Union + bidirectional utility/gates | Mutual contrast only |
| empty match | required | quality over fill-rate |
| fairness | bounded wait bonus optional arm | separate objective from raw quality |
| capacity>1 | UNSUPPORTED by vanilla blossom | needs explicit b-matching later |

Next: B05-03 delivery/event state machine.

Semantic Accuracy: UNRESOLVED  
Product Effectiveness: NOT_RUN  
Production Release: NO-GO

`publishesMatch=false`  
`finalRecommendation=false`
