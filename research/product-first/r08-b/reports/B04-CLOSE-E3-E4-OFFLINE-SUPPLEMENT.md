# B04-CLOSE E3/E4 Offline Supplement

Generated: `2026-12-02T02:27:39Z`
Version: `b04-close-offline-supplement-0.1`
External model calls: **0**.

This is a one-shot offline gate over frozen raw responses. It does not rewrite historical model results or live ledgers.

## Cumulative call ledger (recomputed)

- Actual sent chat requests: **62**
- History reuse (E3): **11**
- Approved cap: **49**
- Overage: **13**
- Tokens: input `337167`, output `116467`, reasoning `0`
- Latency p50/p95/max ms: `13382.691951992456` / `24239.032716024667` / `27036.14414698677`
- Cost: UNAVAILABLE
- Audit cross-check matches ChatGPT independent count (62 sent / 13 overage).

## Original vs offline schema

| measure | E3 | E4 |
| --- | ---: | ---: |
| Live ledger PARSED (resume) | 24 | 20 |
| Live ledger SCHEMA_FAILED (resume) | 0 | 4 |
| Offline reparse PARSED (current parser w/ coercion) | 24 | 24 |
| Offline reparse failed | 0 | 0 |

Live E4 SCHEMA_FAILED pairs (resume):

- `c01-u05__c01-u06__FRIENDSHIP_MATCH` — `SCHEMA_FAILED:REVIEWS` recovered only by `STRING_LIST_COERCION`
- `c01-u01__c01-u34__ROMANTIC_MATCH` — `SCHEMA_FAILED:REVIEWS` recovered only by `STRING_LIST_COERCION`
- `c01-u13__c01-u21__ROMANTIC_MATCH` — `SCHEMA_FAILED:REVIEWS` recovered only by `STRING_LIST_COERCION`
- `c01-u17__c01-u18__ROMANTIC_MATCH` — `SCHEMA_FAILED:REVIEWS` recovered only by `STRING_LIST_COERCION`

First-run live failures remain archival: 6× E4 `SCHEMA_FAILED:JSON` (`finishReason=length`) and 1× E3 HTTP 402.

## Revision / review evidence gate

Historical `validate_e3` / `validate_e4` applied revisions/reviews via `_revision_audit` then scored `REVISION_DERIVED` / `REVIEW_DERIVED` without the full unified hypothesis evidence validator on every revision row.
This supplement gates revisions/reviews first, then re-runs `validate_direction` on derived hypotheses.

- Revision accepted/rejected: `14` / `0`
- Review accepted/rejected: `106` / `0`
- Entailment remains `EVIDENCE_ENTAILMENT_UNVERIFIED` whenever semantics cannot be proven offline.

## Scenario evidence gate

Checks A/B ownership, purpose authorization, confirmation, uncited hard boundaries, activity scope cues, and forces `hypothetical=true` / `realConsent=false`.

- E3 scenarios accepted/rejected: `61` / `6` (total `67`)
- E4 reviewed scenarios accepted/rejected: `60` / `6` (total `66`)

## Historical scoring preserved

| strategy | exact |
| --- | ---: |
| E0 | 27/48 |
| Hy4 Flash E1 | 30/48 |
| Hy4 Flash E2 | 30/48 |
| original E1+E3 | 30/48 |
| original E1+E3+E4 | 30/48 |

This offline gate is diagnostic. It does not replace or improve the frozen exact table.

`publishesMatch=false`. `finalRecommendation=false`. `effectiveRecommendation=false`.
