# B05-02 Fairness and Empty Match Report

## Wait bonus (frozen)

+1 research utility / wait cycle; per-user contribution cap 2.5; per-edge bonus cap 5. Applied only after qualification + direction≥40 + pair≥60. Not written into relationship facts.

## G3 vs G2 raw pair-utility delta

| N | rawUtilityDelta G3−G2 |
| --- | ---: |
| 100 | 0.0 |
| 1000 | -7.2788 |
| 10000 | -1639.1700 |

Fairness objective is a different target; do not read deltas as quality algorithm gains.

## Empty-match reason histograms (G2)

| N | histogram | empty count |
| --- | --- | ---: |
| 100 | {'NO_ELIGIBLE_CANDIDATE': 11, 'WITHDRAWN': 1} | 12 |
| 1000 | {'NO_ELIGIBLE_CANDIDATE': 65, 'GLOBAL_ALLOCATION': 22, 'WITHDRAWN': 19} | 106 |
| 10000 | {'GLOBAL_ALLOCATION': 7809, 'NO_ELIGIBLE_CANDIDATE': 831} | 8640 |

N=10000 empty reasons use a coarse eligible/allocation histogram (full per-user incident scan skipped for resource bounds).

`publishesMatch=false`  
`finalRecommendation=false`
