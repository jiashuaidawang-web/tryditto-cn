# B05-03 Match Delivery Report

## B05-02 source consumption

Historical N100 selected decisions are **not** delivery-ready with receipt-id-only. Gate returns fail-closed until a complete synthetic research receipt is attached (explicitly marked non-production auth).

Objective semantics: G2 selection used `actualObjectiveWeight=rawPairUtility` / `objectivePolicy=G2_RAW_PAIR_UTILITY`. `diagnosticFairnessWeight` is not the selection objective unless G3.

## Gate outcomes

{'INELIGIBLE': 1, 'READY_FOR_RESEARCH_DELIVERY': 22, 'STALE_DECISION': 1, 'EXPIRED': 1, 'CAPACITY_UNAVAILABLE': 1, 'REVOKED': 1}

Only `READY_FOR_RESEARCH_DELIVERY` enters the delivery state machine. Hard vetoes beat clarification. Utility cannot override eligibility.

`publishesMatch=false`  
`finalRecommendation=false`
