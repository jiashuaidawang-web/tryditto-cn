# B05-02 Experiment Protocol

Run `b05-02-20261202T060000Z`. External model calls: **0**.

## Frozen research config

- Aggregation: HARMONIC
- Direction utility min: 40
- Pair utility min: 60
- Capacity: 1 / user / round
- Empty match: allowed
- Personal policies: P1–P4 illustrative-0.1 (no retuning)
- Funnel: Base (100/30/10), Compact (60/20/5), Wide (150/50/20)
- Seeds: N100/1000/10000 → 20261202 (population generator `b05-02-population-0.1`)
- G2/G3 at N=10000: top-800 weight truncation + 45s blossom time limit
- NetworkX 3.4.2 research-local; production MatchingSolver/WeekRunner/Scorer/Blossom untouched

## Layers executed

1. B05-01 HARMONIC+threshold edge reconciliation + input-gate supplement
2. Small-graph oracle (incl. archive 95/94/90/40)
3. Scale funnel + G0/G1/G2/G3 for N=100/1000/10000
4. Matching decision records + replay validation
5. Hypothetical L4 cost scenarios (actual LLM calls = 0)

Not executed: B05-03, B06, training, production solvers, real users, embeddings refresh.

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
