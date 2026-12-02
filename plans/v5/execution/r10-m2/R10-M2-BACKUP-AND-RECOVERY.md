# R10-M2 Backup & Recovery (R09-43)

Status: engineering decision for isolated knowledge data. **Not** production legal retention approval.  
No real user data. No production DB copy. No unauthorized cloud resources.

## Scope covered by M2

| Asset | Authority | Backup unit |
| --- | --- | --- |
| Onboarding answers | `onboarding_answer` | PostgreSQL logical dump |
| Evidence / claims / proposals / confirmations / revision head / snapshots | `v5_*` knowledge tables (V26+V29) | Same dump |
| MATCH consent | `matching_consent` (V13) | Same dump |
| V5 purpose consents | `v5_purpose_consent*` (V27/V28) | Same dump |

## Decision (M2 minimum)

1. **Before** first durable knowledge write in an environment, operators must be able to take a PostgreSQL logical backup of the isolated database (`pg_dump -Fc` or equivalent).
2. Restore is verified by: recreate empty DB → `pg_restore` → Flyway validate → re-read knowledge revision head + one proposal digest + MATCH consent version.
3. Test / CI databases may use disposable volumes; backup proof uses **synthetic** rows only.
4. After restore, CURRENT consent must be re-checked before any new MATCH snapshot consumption — historical snapshot rows do not grant new consumption.
5. Delete / revoke of live rows does **not** rewrite historical backup blobs; restored environments must re-apply erasure/revoke procedures before any user-facing use.

## Explicitly deferred (production blockers remain)

- Formal legal retention periods
- Encrypted offsite backup with access control attestation for real PII
- Production restore drills
- Point-in-time recovery SLOs

## Verification artifact

See `scripts/m2-backup-restore-proof.sh` (synthetic isolated PG). Passing the script proves dump/restore mechanics; it does **not** flip Production Release to GO.

## Remaining risk

R09-43 stays **PARTIAL** until a signed ops runbook covers production encryption, access, retention, and restore RTO/RPO. M2 only closes the “write knowledge with zero backup decision” gap for isolated engineering.
