# R10-M2 Backup & Recovery (R09-43)

Status: engineering decision for isolated knowledge data. **Not** production legal retention approval.  
No real user data. No production DB copy. No unauthorized cloud resources.

## Scope covered by M2

| Asset | Authority | Backup unit |
| --- | --- | --- |
| Onboarding answers | `onboarding_answer` | PostgreSQL logical dump |
| Evidence / claims / proposals / confirmations / revision head / snapshots | `v5_*` knowledge tables (V26+V29+V30 `frozen_body`) | Same dump |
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

`scripts/m2-backup-restore-proof.sh`:

- Exits **2** with `CLEAR_BLOCKED` when `DATABASE_URL` and `TEST_DB_URL` are both unset, when `createdb` fails, or when the connected schema is not Flyway head 30. That is not a pass.
- Requires source and restore names to differ. Names containing `prod`, `production`, `main`, or `live` are refused. The script does not treat the substring `test` as permission to destroy an existing database.
- Default names are `m2proof_src_*` and `m2proof_dst_*`, or `M2_PROOF_SOURCE_DB` / `M2_PROOF_RESTORE_DB` when both are set. Neither may be the connected database.
- Copies schema (and `flyway_schema_history` rows) into the source database, inserts synthetic user `910002` plus one frozen snapshot, `pg_dump -Fc`, restores into the other empty database, and checks revision-head count, snapshot count, `frozen_body`, and Flyway head 30.
- Drops only the databases it created, in an EXIT trap.
- A successful restore still does not authorize new MATCH consumption. Callers re-check CURRENT consent and snapshot validity.

`postgres-flyway-it` runs this script after the application integration tests, with `DATABASE_URL` set from `TEST_DB_URL` and the CI Postgres superuser. `createdb` is available in that service. If a future runner cannot create databases, the job fails with exit 2 instead of going green.

Passing the script proves isolated dump/restore mechanics. It does **not** flip Production Release to GO.

## Remaining risk

R09-43 stays **PARTIAL** until a signed ops runbook covers production encryption, access, retention, and restore RTO/RPO. M2 only closes the “write knowledge with zero backup decision” gap for isolated engineering.
