# B05-02 Stop Receipt

Run `b05-02-20261202T060000Z`. External model calls: **0**.

Baseline commit: `0c3bcdd1712a975dcef0522465913e466366e545`  
Branch: `research/r08-b-model-validation`

## Final receipt (A–P condensed)

- A. Start `0c3bcdd`; final commit after push of this round
- B. 4 B05-01 edges revalidated: historical consumable 0; complete synthetic receipt consumable 4
- C. Input gate + versioned IDs + multi-scope isolation shipped
- D. Small-graph oracle agrees with G2; archive G1=135 / G2=184
- E. G2 ≥ greedy on same graphs; N=100 G2 3046.8 > G1 2510.0; N=1000 G2 35338.8 > G1 33248.5
- F. N=100/1000/10000 legal 187 / 3548 / 40016; G2 selected 44 / 447 / 680 (N=10000 truncated)
- G. Funnel stage counts recorded in `funnel-stage-metrics.json`
- H. N=100 Base→Wide gap +17.4 obj; N=10000 truncation ≠ complete-pool optimum; full-sparse G1 obj 335291.0 vs truncated G2 57693.2
- I. Empty-match histograms differentiated; fairness raw deltas reported separately
- J. Constraint verifier pass on all scale G2 arms; capacity>1 unsupported probe present
- K. Wall ~225s; N=10000 funnel 46.6s / optimize 6.8s / peak ~459MB RSS-derived
- L. Hypothetical L4 tasks N=10000 Base 54943 unique pair-purpose; cost UNAVAILABLE; actual LLM 0
- M. MatchingRun/Decision records + replay OK; usableAsTrainingData=false
- N. B05-03 delivery contract in handoff
- O. Frozen B05-01 + b05-inputs untouched; B05-02 run dir independent
- P. Semantic Accuracy UNRESOLVED; Product Effectiveness NOT_RUN; Production Release NO-GO

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
