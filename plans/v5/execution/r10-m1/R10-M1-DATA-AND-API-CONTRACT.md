# R10-M1 Data & API Contract (accepted with recorded limitations)

## Migrations

- **V27** (retained): purpose-consent tables + DEV policies
- **V28** (retained): `effective_at`, unique version, FK, GRANTED requires receipt

MATCH remains in `matching_consent` (V13).

## Sole formal consumption gate

```text
PurposeConsentService.authorizeCurrentConsumption(...)
PurposeConsentService.authorize(request with mode=CURRENT)
```

| API | Role |
| --- | --- |
| `authorize` / `authorizeCurrentConsumption` | **Only** CURRENT path may allow new data use |
| `checkConsumable` / `statusAllows` / deprecated `allows` | Status projection only — never scoped consumption |
| `checkReceiptForNewConsumption` | Staleness/integrity probe; **never** returns empty as consumption allow (`NOT_CONSUMPTION_GATE` when otherwise intact) |
| HISTORICAL / RECEIPT_INTEGRITY modes | Evaluation / proof only — not CURRENT allow |

### Three-way authority (CURRENT)

1. **Current consent projection** — status, version, times, scopes, receipt pointer  
2. **Authoritative receipt** — subject/purpose/version/digest/scopes/policy/statement/times  
3. **Authoritative policy** — exists, active, stored=computed digest, statementDigest matches receipt, scopes constrain request; DEV forbidden in production runtime  

Required scopes must be ⊆ projection ∩ receipt ∩ policy. Empty scopes fail-closed for V5 purposes.

## M2+ consumer rules (binding)

1. Always call formal **CURRENT** authorization before real data use.  
2. Pass the **actual required data scopes**.  
3. Do **not** use HISTORICAL allow / receipt integrity / status helpers as current consumption permission.  
4. Re-check authorization before durable writes / task commit according to txn boundaries.  
5. Do **not** trust caller boolean success flags.  
6. MATCH consent is only one necessary condition for matching eligibility (M4 expands bidirectional gates).  
7. M4 vector tests and M10 bilateral training gates remain deferred.

## HTTP write/read APIs

Unchanged paths: `GET/PUT /api/v5/me/consents…`, `GET /api/v5/me/consent-policies/{purpose}`, legacy MATCH `/api/me/matching-consent`.
