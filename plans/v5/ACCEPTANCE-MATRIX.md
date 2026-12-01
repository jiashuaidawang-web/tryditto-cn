# V5 Acceptance Matrix

Never conflate these gates.

| Gate | What it proves | What it does not prove |
| --- | --- | --- |
| Engineering Acceptance | Unit/domain/IT/e2e/state/privacy tests green | Model quality or user outcomes |
| Model Intelligence Acceptance | Prompt regression + eval vs declared reference | Product effectiveness; production safety alone |
| Product Effectiveness Acceptance | Authorized pilot metrics | Legal compliance completeness |
| Production Release Acceptance | Consent, erasure, cost, rollback, ops, fail-closed | That research scores are human gold |

## Current status

| Gate | Status |
| --- | --- |
| Engineering (M00/M01 scaffold) | In progress |
| Model Intelligence | PARTIAL — development evidence only |
| Product Effectiveness | NOT_RUN |
| Production Release | NO-GO |

## Forbidden claims

- Exact-match vs `REFERENCE_RULE_OVERLAP` is not relationship-understanding accuracy.
- Synthetic smoke 56/56 is not end-to-end product acceptance.
- `publishesMatch=false` research runs are not production matches.
