# R10-M2 Backup & Recovery (R09-43)

Status: engineering decision for isolated knowledge data. **Not** production legal retention approval.  
No real user data. No production DB copy. No unauthorized cloud resources.

## Scope covered by M2

| Asset | Authority | Backup unit |
| --- | --- | --- |
| Onboarding answers | `onboarding_answer` | PostgreSQL logical dump |
| Evidence / claims / proposals / confirmations / revision head / snapshots | `v5_*` knowledge tables (V26+V29+V30 `frozen_body`; V31 drops the non-partial snapshot key) | Same dump |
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

- Exits **2** with `CLEAR_BLOCKED` when the M0 Flyway guard rejects the environment, `TEST_DB_URL` is unset, `DATABASE_URL` disagrees with it, CREATE DATABASE fails, restore fails, or Flyway head ≠ 31. That is not a pass. `DATABASE_URL` alone is not an isolation proof. A production-name blacklist is not the isolation proof.
- Does **not** call `pg_terminate_backend` on the maintenance database. Other sessions there are left alone. If `CREATE DATABASE … TEMPLATE` cannot proceed, the proof is BLOCKED.
- Drops only `m2proof_src_*` / `m2proof_dst_*` names that this run successfully created, after a strict identifier check.
- Clones the migrated maintenance DB via `CREATE DATABASE … TEMPLATE`, seeds synthetic user `910002` + frozen snapshot, plain `pg_dump`, resets `public` on the blank target, restores with `ON_ERROR_STOP`, strips PG17-only `SET transaction_timeout` when client > server.
- Drops only DBs it created (EXIT trap). Restore does not authorize new MATCH consumption.
- CI evidence: run `46934084730` / commit `d5aa57c9b47e5ececbaad5fb05ce345ce9e9461e` — backup step success after ITs.

`postgres-flyway-it` runs this script after the application integration tests, with `DATABASE_URL` set from `TEST_DB_URL` and the CI Postgres superuser. `createdb` is available in that service. If a future runner cannot create databases, the job fails with exit 2 instead of going green.

Passing the script proves isolated dump/restore of the revision head, the snapshot body text, and Flyway history. The seeded row is a synthetic marker (`trusted: false`). It does **not** prove Evidence → Proposal → Confirmation → Claim lineage recovery, and it does **not** prove CURRENT consumption after restore. Both remain required before a production data restore can be accepted. It does **not** flip Production Release to GO.

## Remaining risk

R09-43 stays **PARTIAL** until a signed ops runbook covers production encryption, access, retention, and restore RTO/RPO. M2 only closes the “write knowledge with zero backup decision” gap for isolated engineering.
