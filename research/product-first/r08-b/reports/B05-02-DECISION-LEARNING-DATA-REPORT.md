# B05-02 Decision Learning Data Report

## Emitted synthetic records

MatchingRun / MatchingDecision (selected + unselected legal edges for N≤1000; N=10000 stores selected + 200 unselected sample). Storage: `matching-decision-records.jsonl.gz` (+ JSON pointer).

| matchingRunId | n | legal | selected | objective |
| --- | ---: | ---: | ---: | ---: |
| b05-02-20261202T060000Z__N100__Funnel-Base__UNION | 100 | 187 | 44 | 3046.79 |
| b05-02-20261202T060000Z__N100__Funnel-Compact__UNION | 100 | 140 | 43 | 2980.54 |
| b05-02-20261202T060000Z__N100__Funnel-Wide__UNION | 100 | 233 | 44 | 3064.18 |
| b05-02-20261202T060000Z__N100__Funnel-Base__MUTUAL | 100 | 187 | 44 | 3046.79 |
| b05-02-20261202T060000Z__N1000__Funnel-Base__UNION | 1000 | 3548 | 447 | 35338.82 |
| b05-02-20261202T060000Z__N10000__Funnel-Base__UNION | 10000 | 40016 | 680 | 57693.16 |

All rows: `synthetic=true`, `usableAsTrainingData=false`, `publishesMatch=false`, `finalRecommendation=false`.

No MatchExposureEvent / InvitationEvent / DateEvent / FeedbackEvent / LearningSample fabricated. Selection probability left null where undefined. Unselected ≠ negative label.

## Replay

- Archive no-threshold G1=135 / G2=184: `True`
- N=100 regenerate same digest/objective/selectedCount: `{'samePopulationDigest': True, 'sameObjective': True, 'sameSelectedCount': True}`

Historical runs immutable; policy/snapshot changes mint new run IDs.

`publishesMatch=false`  
`finalRecommendation=false`
