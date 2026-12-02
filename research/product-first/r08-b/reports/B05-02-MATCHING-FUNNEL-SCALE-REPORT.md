# B05-02 Matching Funnel Scale Report

Marker: `L4_SYNTHETIC_REASONING_REPLAY`. L4 synthetic features correlate with L2/L3 structured scores → optimistic bias possible. Quotas were not silently raised per scale.

## Stage metrics

| N | config | mode | L0 | L1 eligible | L2 dir | L3 dir | unique pair-purpose | L4 tasks | legal edges | unknown/conflict | below thr | no-cand users |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | Funnel-Base | UNION | 100 | 95 | 2704 | 2480 | 1311 | 484 | 187 | 135 | 162 | 1 |
| 100 | Funnel-Compact | UNION | 100 | 95 | 2704 | 1724 | 941 | 260 | 140 | 72 | 48 | 1 |
| 100 | Funnel-Wide | UNION | 100 | 95 | 2704 | 2704 | 1352 | 926 | 233 | 236 | 457 | 1 |
| 100 | Funnel-Base | MUTUAL | 100 | 95 | 2704 | 2480 | 1169 | 484 | 187 | 135 | 162 | 1 |
| 1000 | Funnel-Base | UNION | 1000 | 917 | 85176 | 27510 | 15347 | 5127 | 3548 | 1379 | 200 | 0 |
| 10000 | Funnel-Base | UNION | 10000 | 9169 | 916900 | 275070 | 241434 | 54943 | 40016 | 14927 | 0 | 0 |

## Optimizer outcomes (main)

- N=100 Base UNION: legal 187 → G2 selected 44, obj 3046.79
- N=100 Compact: legal 140 → selected 43, obj 2980.54 (utility loss vs Base ≈ 66.3)
- N=100 Wide proxy: legal 233 → selected 44, obj 3064.18 (gain vs Base ≈ 17.4)
- N=100 Mutual contrast: unique pair-purpose 1169 vs Union 1311; legal edges coincided at 187 under L4 budgets (not proof Mutual≡Union)
- N=1000: legal 3548 → selected 447
- N=10000: legal 40016 → G2 on top-800 selected 680 (`notCompletePoolOptimum=true`)

Union remains the main research graph construction; Mutual is offline contrast only.

`publishesMatch=false`  
`finalRecommendation=false`
