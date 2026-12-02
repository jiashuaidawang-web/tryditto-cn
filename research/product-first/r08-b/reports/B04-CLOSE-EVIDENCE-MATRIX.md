# B04-CLOSE Evidence Matrix

Date: 2026-12-02. Development research only. `publishesMatch=false`.

| ID | research question | dataset / sample | method | primary metric | result | limitations | architecture implication |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F01 | Assessment vs eligibility vs recommendation | 120 pairs / 240 dirs | offline rewrite | effective RECOMMEND | 28 effective; 0 publish | synthetic labels / frozen snapshots | mandatory separation of layers |
| C0 | Hard eligibility | 48 users | deterministic | eligible/reject/wait | 784/1262/210 | synthetic cohort | L1 hard filter |
| C1 | Structured discovery | development pool | offline recall | Recall@K | strong; 0 gate violations | REFERENCE_RULE_OVERLAP | default recall lane |
| C2 | Open semantic discovery | L4-B equal info | embedding / open text | incremental recall | no independent gain | not human gold | optional supplement only |
| C3 | Shared/complementary experience | same pool | activity relations | Recall@K | 0.6754/0.8596/1.0000 | rule homology with oracle | default complementary lane |
| C4 | Fusion | C02.1 K=10 | equal RRF | coverage vs displacement | C1+C3 useful; C2 risky at fixed K | precision UNRESOLVED | configurable fusion |
| E0 | Rule reasoning | 24 pairs / 48 dirs | deterministic | strict exact | **27/48** | overlap reference | mandatory cheap baseline |
| E1 Claude | Single bidirectional LLM | 24 pairs | live | strict exact | **32/48** | provider identity unverified | high-capability contrast |
| E2 Claude | Dual independent LLM | 24 pairs | live | strict exact | **31/48** | cost 2× directions | optional |
| E1 Hy4 | Domestic bidirectional | 24 pairs | live | strict exact | **30/48** | family incomplete | default LLM candidate |
| E2 Hy4 | Domestic independent | 24 pairs | live | strict exact | **30/48** | no gain vs E1 | optional |
| E3 | Scenario on frozen E1 | 24 pairs | live+offline | exact / scenarios | exact **30/48**; 66 accepted scenarios historically; offline gate rejects 6 | no product gain; scenario ≠ support | optional post-match / diagnostic |
| E4 | Counterexample review | 24 pairs | live+offline | exact / reviews | exact **30/48**; 106 reviews; 4 live schema fails recovered offline | coercion ≠ schema skill | optional review |
| CLOSE ledger | Budget integrity | two runs | recompute | actual sent | **62** vs cap **49** (overage **13**) | cost UNAVAILABLE | bind budget to experiment family |
| CLOSE offline gate | Revision/scenario evidence | 24 pairs raw | offline only | accept/reject | revisions 14/0; E3 scenarios 61/6; E4 scenarios 60/6 | entailment unverified | strengthen validator before any default E3/E4 |

## Non-claims

- `REFERENCE_RULE_OVERLAP` is not human semantic accuracy.
- Scenario existence ≠ relationship `SUPPORTED`.
- `SUPPORTED_COMPONENTS` ≠ real consent.
- Offline normalization pass rate ≠ original model schema adherence.
- No strategy is a production winner.

`publishesMatch=false`  
`finalRecommendation=false`
