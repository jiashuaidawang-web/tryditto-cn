# R10-M1 Independent Acceptance

**Status:** `R10-M1_ACCEPTED_WITH_RECORDED_LIMITATIONS`  
Scope: M1 engineering identity / purpose-consent authority only.  
Not formal legal policy text. Not M2–M13 downstream consumers. Not production release.

## Independent audit

ChatGPT audited M1-FINAL sources, V27/V28 migrations, and GitHub Actions.  
Core business retained; two final gate defects required before eng integrate:

1. Legacy `checkReceiptForNewConsumption` could return empty (looks like consumption allow) without full CURRENT gate.  
2. CURRENT binding needed complete Current Consent + Authoritative Receipt + Authoritative Policy consistency.

## Fixes (tested commit)

| Item | Resolution |
| --- | --- |
| Unified CURRENT gate | Only `authorize`/`authorizeCurrentConsumption` may allow new data use |
| Legacy receipt helper | Probe only; never empty allow — `NOT_CONSUMPTION_GATE` when intact |
| Status helpers | `checkConsumable` / `statusAllows` / deprecated `allows` — status only |
| Three-way bind | Projection ↔ receipt ↔ catalog policy (version, statementDigest, scopes, active, DEV) |
| Counter-examples A–J | `PurposeConsentAuthorityIT.threeWayBindingAndLegacyGateCounterExamples` |

## CI (acceptance)

| Field | Value |
| --- | --- |
| runId | `46872083876` |
| testedCommit | `ad08c93e391676db9e2b01d49f97ccfa980a3749` |
| URL | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/46872083876 |
| Jobs | domain / postgres-flyway-it / frontend-build / consents-browser-e2e / safety-gates — **success** |
| Prior FINAL green | `46866589144` @ `0ac37b8` |

## Recorded limitations (remain OPEN)

- Formal legal consent text / counsel certification  
- M4 full bidirectional matching eligibility + vector lab  
- M10 historical bilateral training dataset gates  
- Semantic Accuracy = UNRESOLVED; Product Effectiveness = NOT_RUN; Production Release = NO-GO  
- `publishesMatch=false`; no real models / embeddings / training / prod migrate / V5 match publish  

## Engineering integration

- Target: `feature/v5-engineering` (was `26f3a2f`)  
- Method: fast-forward only; no force-push; no research merge; architecture tag untouched  
- See PROJECT-STATUS for post-merge eng SHA + eng CI  

## Next

Await ChatGPT R10-M2 research/dev prompt. Do not start M2 in this acceptance step beyond documenting the consumer contract.
