# B05-02 Global Matching Report

## Archive 4-user counterexample

No quality threshold: G1 **135.0** (expect 135); G2/Oracle **184.0** (expect 184).  
Fixed quality threshold (exclude 40-edge): G1 **95.0**; G2 **184.0**.

H1 holds on small graphs: G2 ≥ G0/G1 under the same legal edge set and objective. Empty match allowed (H2): below-threshold-only graphs select 0 edges.

## Algorithms

| id | method |
| --- | --- |
| G0 | Sequential greedy (frozen user order) |
| G1 | Global edge greedy |
| G2 | NetworkX `max_weight_matching` (`maxcardinality=False`) |
| G3 | Same matcher on fairness-adjusted weights (report separately) |

Production MatchingSolver/Blossom untouched.

## Small-graph oracle

| graph | G1 | G2 | Oracle | G2=Oracle | G2≥greedy |
| --- | ---: | ---: | ---: | --- | --- |
| archive-no-threshold | 135.0 | 184.0 | 184.0 | True | None |
| archive-with-threshold | 95.0 | 184.0 | 184.0 | True | None |
| odd-cycle | 70.0 | 70.0 | 70.0 | True | True |
| isolated-user | 80.0 | 80.0 | 80.0 | True | True |
| multi-compete | 88.0 | 88.0 | 88.0 | True | True |
| hard-boundary | 0 | 0 | 0 | True | True |
| unknown-utility | 0 | 0 | 0 | True | True |
| withdrawn | 0 | 0 | 0 | True | True |
| equal-weights | 140.0 | 140.0 | 140.0 | True | True |
| all-below | 0 | 0 | 0 | True | True |

## Scale main arms (Funnel-Base UNION)

| N | legal edges | G0 obj / sel | G1 obj / sel | G2 obj / sel | G2≥same-graph greedy | truncation |
| --- | ---: | --- | --- | --- | --- | --- |
| 100 | 187 | 2794.0/40 | 2510.0/35 | 3046.8/44 | True | none |
| 1000 | 3548 | 33249.4/424 | 33248.5/419 | 35338.8/447 | True | none |
| 10000 | 40016 | 333400.0/4180 | 335291.0/4161 | 57693.2/680 | True | TOP800 |

N=10000 G2 is **not** complete sparse-graph optimum. Full-sparse G1 objective (335291.0, 4161 pairs) remains the coverage baseline; truncated-subgraph G2 (57693.2) is quality-first inside top-800 edges only (same-graph G1=57442.8).

N=100 Funnel-Wide proxy reference objective 3064.18 vs Base 3046.79 (gap 17.39); still not absolute complete-pool optimum.

Constraint verifier: all scale G2 arms `verify=true`. Capacity>1 marked research `UNSUPPORTED_CONSTRAINT` in small-graph probe.

`publishesMatch=false`  
`finalRecommendation=false`
