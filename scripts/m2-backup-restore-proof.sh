#!/usr/bin/env bash
# Isolated synthetic PostgreSQL dump/restore proof for R10-M2 / R09-43.
# Proves dump/restore of revision head, frozen snapshot body, and Flyway history
# on databases this run creates. It does not prove Evidence→Proposal→Confirmation→Claim
# lineage recovery or CURRENT consumption. That remains a production-restore gate.
# Exit 0 only after a real restore check. Missing isolation is exit 2 (CLEAR_BLOCKED).
# Never terminates sessions on the maintenance database.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GUARD="$ROOT/ci/v5/m2_backup_guard.py"

announce_blocked() {
  echo "CLEAR_BLOCKED: $*"
  echo "::error title=m2-backup-restore::CLEAR_BLOCKED: $*"
}

if [[ ! -f "$GUARD" ]]; then
  announce_blocked "m2 backup guard is missing at $GUARD"
  exit 2
fi

GUARD_ENV="$(mktemp)"
if ! python3 "$GUARD" check >"$GUARD_ENV"; then
  announce_blocked "isolated PostgreSQL guard rejected this environment. DATABASE_URL is not proof."
  rm -f "$GUARD_ENV"
  exit 2
fi
# shellcheck disable=SC1090
source "$GUARD_ENV"
rm -f "$GUARD_ENV"

PGHOST="$host"
PGPORT="$port"
PGDATABASE="$database"
PGUSER="${TEST_DB_USER:-${PGUSER:-}}"
if [[ -z "$PGUSER" ]]; then
  announce_blocked "TEST_DB_USER is unset. Refusing to guess a database role from DATABASE_URL."
  exit 2
fi
export PGHOST PGPORT PGDATABASE PGUSER
if [[ -n "${TEST_DB_PASSWORD:-}" ]]; then
  export PGPASSWORD="$TEST_DB_PASSWORD"
fi
echo "guarded maintenance host=$PGHOST port=$PGPORT db=$PGDATABASE user=$PGUSER mode=${mode:-}"

SUFFIX="${GITHUB_RUN_ID:-local}_$$_${RANDOM}"
SOURCE_DB="${M2_PROOF_SOURCE_DB:-m2proof_src_${SUFFIX}}"
RESTORE_DB="${M2_PROOF_RESTORE_DB:-m2proof_dst_${SUFFIX}}"

if ! python3 "$GUARD" check-name source "$SOURCE_DB" >/dev/null; then
  announce_blocked "source database name is not an ephemeral proof identifier ($SOURCE_DB)"
  exit 2
fi
if ! python3 "$GUARD" check-name restore "$RESTORE_DB" >/dev/null; then
  announce_blocked "restore database name is not an ephemeral proof identifier ($RESTORE_DB)"
  exit 2
fi
if [[ "$SOURCE_DB" == "$RESTORE_DB" ]]; then
  announce_blocked "source and restore databases must differ (both are $SOURCE_DB)"
  exit 2
fi
if [[ "$SOURCE_DB" == "$PGDATABASE" || "$RESTORE_DB" == "$PGDATABASE" ]]; then
  announce_blocked "proof databases must not be the connected database ($PGDATABASE)"
  exit 2
fi

if ! command -v psql >/dev/null 2>&1; then
  announce_blocked "psql is not installed on this runner"
  exit 2
fi
if ! command -v pg_dump >/dev/null 2>&1 || ! command -v pg_restore >/dev/null 2>&1; then
  announce_blocked "pg_dump/pg_restore are not installed on this runner"
  exit 2
fi

CREATED_SOURCE=0
CREATED_RESTORE=0
drop_ephemeral() {
  # FORCE applies only to a proof database this run created. Never the maintenance DB.
  if [[ "$CREATED_SOURCE" == 1 ]] && python3 "$GUARD" check-name source "$SOURCE_DB" >/dev/null; then
    psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 \
      -c "DROP DATABASE IF EXISTS \"${SOURCE_DB}\" WITH (FORCE)" >/dev/null 2>&1 || true
  fi
  if [[ "$CREATED_RESTORE" == 1 ]] && python3 "$GUARD" check-name restore "$RESTORE_DB" >/dev/null; then
    psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 \
      -c "DROP DATABASE IF EXISTS \"${RESTORE_DB}\" WITH (FORCE)" >/dev/null 2>&1 || true
  fi
}
TMP="$(mktemp -d)"
LOG="${CI_META_DIR:-.}/m2-backup-restore-proof.log"
mkdir -p "$(dirname "$LOG")"
cleanup() {
  drop_ephemeral
  rm -rf "$TMP"
}
trap cleanup EXIT

exec > >(tee -a "$LOG") 2>&1

echo "m2-backup-restore-proof start maintenance=$PGDATABASE source=$SOURCE_DB restore=$RESTORE_DB"
echo "Not terminating sessions on maintenance database $PGDATABASE"

# The connected database must be the guarded maintenance DB, not a name we merely blacklisted.
CONNECTED="$(psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -Atc "SELECT current_database();" | tr -d '[:space:]')"
if [[ "$CONNECTED" != "aiditto_s01_test" || "$CONNECTED" != "$PGDATABASE" ]]; then
  announce_blocked "connected database '$CONNECTED' is not the guarded isolated database"
  exit 2
fi

create_db_from_template() {
  local name="$1"
  if ! psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 \
      -c "CREATE DATABASE \"${name}\" TEMPLATE \"${PGDATABASE}\""; then
    announce_blocked "CREATE DATABASE TEMPLATE failed for $name (template=$PGDATABASE user=$PGUSER host=$PGHOST)"
    exit 2
  fi
}

create_empty_db() {
  local name="$1"
  if ! psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 \
      -c "CREATE DATABASE \"${name}\""; then
    announce_blocked "CREATE DATABASE failed for $name (maintenance=$PGDATABASE user=$PGUSER host=$PGHOST)"
    exit 2
  fi
}

echo "Cloning migrated schema into source via TEMPLATE $PGDATABASE -> $SOURCE_DB"
create_db_from_template "$SOURCE_DB"
CREATED_SOURCE=1
echo "Creating blank restore target $RESTORE_DB"
create_empty_db "$RESTORE_DB"
CREATED_RESTORE=1

MARKER=910002
SNAP=91000201
FROZEN='{"claims":[],"synthetic":true,"trusted":false}'
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$SOURCE_DB" -v ON_ERROR_STOP=1 <<SQL
INSERT INTO v5_knowledge_revision_head (user_id, current_revision, updated_at)
VALUES (${MARKER}, 3, NOW());
INSERT INTO v5_knowledge_snapshot (
  snapshot_id, user_id, revision, purpose, claim_ids, consent_version, content_digest,
  created_at, schema_version, dictionary_version, mapping_version, digest_version,
  claim_revision_refs, evidence_refs, confirmation_refs, as_of, available_at, knowledge_revision,
  frozen_body, frozen_body_digest, knowledge_head_at_create)
VALUES (
  ${SNAP}, ${MARKER}, 3, 'MATCH', '[]'::jsonb, 1, repeat('ab', 32),
  NOW(), 'v5-knowledge-1', 'v5-dict-1', 'onboarding-map-1', 'v5-snapshot-digest-2',
  '[]'::jsonb, '[]'::jsonb, '[]'::jsonb, NOW(), NOW(), 3,
  '${FROZEN}', repeat('cd', 32), 3);
SQL

HEAD_VER="$(psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$SOURCE_DB" -Atc \
  "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
  | tr -d '[:space:]')"
# M2 knowledge tables arrive at V29–V31; Message Ditto at V32; Admin control plane at V33–V36.
# Keep the proof on the current engineering head without freezing forever at V32.
EXPECTED_HEAD="${M2_BACKUP_EXPECTED_HEAD:-36}"
if [[ "$HEAD_VER" != "$EXPECTED_HEAD" ]]; then
  announce_blocked "source schema head is '${HEAD_VER}', expected ${EXPECTED_HEAD}. Run Flyway through V${EXPECTED_HEAD} before this proof."
  exit 2
fi
V32_OK="$(psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$SOURCE_DB" -Atc \
  "SELECT COUNT(*) FROM flyway_schema_history WHERE success AND version = '32';" | tr -d '[:space:]')"
if [[ "$V32_OK" != "1" ]]; then
  announce_blocked "Flyway history must still include exactly one successful V32 (Message Ditto) row."
  exit 2
fi

DUMP="$TMP/m2-knowledge.sql"
# Plain SQL restore into a blank DB. Reset public schema first — a fresh Postgres
# database already has public, and CREATE SCHEMA public from the dump would fail.
pg_dump -Fp --no-owner --no-acl -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$SOURCE_DB" -f "$DUMP"
# Ubuntu postgresql-client may be newer than the postgres:16 service and emit
# SET transaction_timeout which PG16 rejects under ON_ERROR_STOP.
FILTERED="$TMP/m2-knowledge.filtered.sql"
grep -v -E '^SET[[:space:]]+transaction_timeout[[:space:]]*=' "$DUMP" > "$FILTERED" || cp "$DUMP" "$FILTERED"
DUMP="$FILTERED"
echo "Dump ok: $DUMP ($(wc -c < "$DUMP") bytes)"

psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$RESTORE_DB" -v ON_ERROR_STOP=1 <<'SQL'
DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;
GRANT ALL ON SCHEMA public TO public;
GRANT ALL ON SCHEMA public TO CURRENT_USER;
SQL

RESTORE_LOG="$TMP/pg-restore.log"
if ! psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$RESTORE_DB" -v ON_ERROR_STOP=1 \
    -f "$DUMP" >"$RESTORE_LOG" 2>&1; then
  tail -n 40 "$RESTORE_LOG" | while IFS= read -r line; do
    cleaned=$(printf '%s' "$line" | tr '\r' ' ' | cut -c1-240)
    [ -n "$cleaned" ] && echo "::error title=m2-backup-restore::$cleaned"
  done
  announce_blocked "logical restore into $RESTORE_DB failed (see annotations)"
  exit 2
fi
echo "Logical restore ok into $RESTORE_DB"

count_of() {
  psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$1" -Atc "$2" | tr -d '[:space:]'
}

SRC_HEAD="$(count_of "$SOURCE_DB" "SELECT COUNT(*) FROM v5_knowledge_revision_head WHERE user_id=${MARKER}")"
DST_HEAD="$(count_of "$RESTORE_DB" "SELECT COUNT(*) FROM v5_knowledge_revision_head WHERE user_id=${MARKER}")"
SRC_SNAP="$(count_of "$SOURCE_DB" "SELECT COUNT(*) FROM v5_knowledge_snapshot WHERE snapshot_id=${SNAP}")"
DST_SNAP="$(count_of "$RESTORE_DB" "SELECT COUNT(*) FROM v5_knowledge_snapshot WHERE snapshot_id=${SNAP}")"
SRC_FROZEN="$(count_of "$SOURCE_DB" "SELECT frozen_body FROM v5_knowledge_snapshot WHERE snapshot_id=${SNAP}")"
DST_FROZEN="$(count_of "$RESTORE_DB" "SELECT frozen_body FROM v5_knowledge_snapshot WHERE snapshot_id=${SNAP}")"
DST_COL="$(count_of "$RESTORE_DB" "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='v5_knowledge_snapshot' AND column_name='frozen_body'")"
DST_HEAD_VER="$(count_of "$RESTORE_DB" "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1")"

test "$SRC_HEAD" = "1"
test "$DST_HEAD" = "1"
test "$SRC_SNAP" = "1"
test "$DST_SNAP" = "1"
test "$SRC_FROZEN" = "$FROZEN"
test "$DST_FROZEN" = "$FROZEN"
test "$DST_COL" = "frozen_body"
test "$DST_HEAD_VER" = "$EXPECTED_HEAD"

echo "RESTORE_PROOF_OK source=$SOURCE_DB restore=$RESTORE_DB revision_rows=$DST_HEAD snapshots=$DST_SNAP flyway_head=$DST_HEAD_VER"
echo "LIMITATION: synthetic marker user ${MARKER} is not an Evidence-Proposal-Confirmation-Claim lineage."
echo "LIMITATION: CURRENT consumption after restore was not executed. Required before production data restore."
echo "Restore does not grant new MATCH consumption. Callers must re-check CURRENT consent and snapshot validity."
