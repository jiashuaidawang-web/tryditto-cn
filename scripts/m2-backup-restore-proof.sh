#!/usr/bin/env bash
# Isolated synthetic PostgreSQL dump/restore proof for R10-M2 / R09-43.
# Creates two ephemeral databases, seeds synthetic rows, dumps, restores, compares counts.
# Exit 0 only after a real restore check. Missing connection or create failure is exit 2
# (CLEAR_BLOCKED), never a silent PASS. Does not touch production.
set -euo pipefail

announce_blocked() {
  echo "CLEAR_BLOCKED: $*"
  echo "::error title=m2-backup-restore::CLEAR_BLOCKED: $*"
}

if [[ -z "${DATABASE_URL:-}" && -z "${TEST_DB_URL:-}" ]]; then
  announce_blocked "DATABASE_URL or TEST_DB_URL is unset. Refusing a silent PASS."
  exit 2
fi

ENV_FILE="$(mktemp)"
export M2_PROOF_ENV_FILE="$ENV_FILE"
python3 - <<'PY'
import os, sys
from urllib.parse import urlparse, parse_qs, unquote

raw = os.environ.get("DATABASE_URL") or os.environ.get("TEST_DB_URL") or ""
if raw.startswith("jdbc:"):
    raw = raw[len("jdbc:"):]
user = os.environ.get("TEST_DB_USER") or os.environ.get("PGUSER") or ""
password = os.environ.get("TEST_DB_PASSWORD") or os.environ.get("PGPASSWORD") or ""
if raw.startswith("postgresql://") or raw.startswith("postgres://"):
    parsed = urlparse(raw)
    host = parsed.hostname or "127.0.0.1"
    port = str(parsed.port or 5432)
    database = (parsed.path or "/").lstrip("/")
    user = unquote(parsed.username or "") or user
    password = unquote(parsed.password or "") or password
else:
    body = raw.split("://", 1)[1] if "://" in raw else raw
    main, _, query = body.partition("?")
    if "/" not in main:
        print("CLEAR_BLOCKED: database URL has no database name", file=sys.stderr)
        sys.exit(2)
    hostport, database = main.split("/", 1)
    if ":" in hostport:
        host, port = hostport.rsplit(":", 1)
    else:
        host, port = hostport, "5432"
    host = host or "127.0.0.1"
    qs = parse_qs(query)
    user = unquote((qs.get("user") or qs.get("username") or [""])[0]) or user
    password = unquote((qs.get("password") or [""])[0]) or password
if not database or not user:
    print("CLEAR_BLOCKED: could not resolve database name and user from URL/env", file=sys.stderr)
    sys.exit(2)
# Quote values for shell sourcing.
def q(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"

with open(os.environ["M2_PROOF_ENV_FILE"], "w", encoding="utf-8") as fh:
    fh.write(f"PGHOST={q(host)}\n")
    fh.write(f"PGPORT={q(port)}\n")
    fh.write(f"PGUSER={q(user)}\n")
    fh.write(f"PGPASSWORD={q(password)}\n")
    fh.write(f"PGDATABASE={q(database)}\n")
print(f"parsed host={host} port={port} maintenance_db={database} user={user}")
PY

# shellcheck disable=SC1090
set -a
# shellcheck disable=SC1091
source "$ENV_FILE"
set +a
rm -f "$ENV_FILE"
unset M2_PROOF_ENV_FILE

forbidden_name() {
  # Exact / token matches only. Do not use *prod* — it false-positives on "m2proof".
  local n
  n="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
  case "$n" in
    postgres|template0|template1|production|prod|main|live|primary) return 0 ;;
  esac
  case "$n" in
    production-*|prod-*|*-prod|*-prod-*|*-production|*-production-*|main-*|*-main|live-*|*-live) return 0 ;;
  esac
  return 1
}

SUFFIX="${GITHUB_RUN_ID:-local}_$$_${RANDOM}"
SOURCE_DB="${M2_PROOF_SOURCE_DB:-m2proof_src_${SUFFIX}}"
RESTORE_DB="${M2_PROOF_RESTORE_DB:-m2proof_dst_${SUFFIX}}"

if forbidden_name "$SOURCE_DB" || forbidden_name "$RESTORE_DB"; then
  announce_blocked "refusing database name that looks like production (source=$SOURCE_DB restore=$RESTORE_DB)"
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
  if [[ "$CREATED_SOURCE" == 1 ]]; then
    psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 \
      -c "DROP DATABASE IF EXISTS \"${SOURCE_DB}\" WITH (FORCE)" >/dev/null 2>&1 || true
  fi
  if [[ "$CREATED_RESTORE" == 1 ]]; then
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

# TEMPLATE clone needs no other sessions on the maintenance DB.
echo "Terminating other sessions on maintenance database $PGDATABASE"
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 <<SQL >/dev/null
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = current_database()
  AND pid <> pg_backend_pid();
SQL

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
if [[ "$HEAD_VER" != "30" ]]; then
  announce_blocked "source schema head is '${HEAD_VER}', expected 30. Run Flyway through V30 before this proof."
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
test "$DST_HEAD_VER" = "30"

echo "RESTORE_PROOF_OK source=$SOURCE_DB restore=$RESTORE_DB revision_rows=$DST_HEAD snapshots=$DST_SNAP flyway_head=$DST_HEAD_VER"
echo "Restore does not grant new MATCH consumption. Callers must re-check CURRENT consent and snapshot validity."
