# B05-02 Cost and Performance Report

Actual external model calls this round: **0**.

## Runtime / memory (main arms)

| N | funnel s | optimize s | total s | peak MB | status |
| --- | ---: | ---: | ---: | ---: | --- |
| 100 | 1.06 | 0.27 | 2.64 | 5.5 | OK |
| 1000 | 28.79 | 41.78 | 72.18 | 29.9 | OK |
| 10000 | 46.63 | 6.77 | 139.44 | 459.2 | OK |

Platform: macOS / Python 3.14.5 / NetworkX 3.4.2. Full pipeline wall ≈ 225s.

## Hypothetical future L4 task volumes

Token assumptions reference Hy4 Flash E1 cohort magnitudes only as scenario parameters; E3/E4 tokens are not used as E1 cost. Money: UNAVAILABLE.

| arm | gross directional | unique pair-purpose tasks | est. LLM req @0% | @75% cache | cost |
| --- | ---: | ---: | ---: | ---: | --- |
| N100_Funnel-Base | 2480 | 484 | 484 @0% cache | 121 @75% cache | UNAVAILABLE |
| N100_Funnel-Compact | 1724 | 260 | 260 @0% cache | 65 @75% cache | UNAVAILABLE |
| N100_Funnel-Wide | 2704 | 926 | 926 @0% cache | 232 @75% cache | UNAVAILABLE |
| N1000_Funnel-Base | 27510 | 5127 | 5127 @0% cache | 1282 @75% cache | UNAVAILABLE |
| N10000_Funnel-Base | 275070 | 54943 | 54943 @0% cache | 13736 @75% cache | UNAVAILABLE |

Per selected research relation (N=100 Base): ≈ 11.0 L4 tasks / selected pair before cache.

`publishesMatch=false`  
`finalRecommendation=false`
