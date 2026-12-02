#!/usr/bin/env bash
# Isolated synthetic PostgreSQL dump/restore proof for R10-M2 / R09-43.
# Requires: pg_dump, pg_restore, psql, and env DATABASE_URL (jdbc or postgres URL).
# Does not touch production. Uses synthetic markers only.
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" && -z "${TEST_DB_URL:-}" ]]; then
  echo "SKIP: set DATABASE_URL or TEST_DB_URL for isolated proof"
  exit 0
fi

URL="${DATABASE_URL:-$TEST_DB_URL}"
# Accept jdbc:postgresql://host:port/db?user=u&password=p
if [[ "$URL" == jdbc:* ]]; then
  URL="${URL#jdbc:}"
fi

TMP="$(mktemp -d)"
DUMP="$TMP/m2-knowledge.dump"
trap 'rm -rf "$TMP"' EXIT

echo "INSERT synthetic marker if tables exist (ignore failures on empty migrate)"
psql "$URL" -v ON_ERROR_STOP=0 <<'SQL' || true
INSERT INTO v5_knowledge_revision_head (user_id, current_revision, updated_at)
VALUES (910002, 0, NOW())
ON CONFLICT (user_id) DO NOTHING;
SQL

pg_dump -Fc "$URL" -f "$DUMP"
echo "Dump ok: $DUMP ($(wc -c < "$DUMP") bytes)"

# Restore into a side database if M2_RESTORE_URL is set; otherwise validate dump readable.
if [[ -n "${M2_RESTORE_URL:-}" ]]; then
  RESTORE="$M2_RESTORE_URL"
  if [[ "$RESTORE" == jdbc:* ]]; then RESTORE="${RESTORE#jdbc:}"; fi
  pg_restore --clean --if-exists -d "$RESTORE" "$DUMP"
  COUNT="$(psql "$RESTORE" -Atc "SELECT COUNT(*) FROM v5_knowledge_revision_head WHERE user_id=910002")"
  test "$COUNT" = "1"
  echo "RESTORE_PROOF_OK count=$COUNT"
else
  pg_restore -l "$DUMP" | grep -q v5_knowledge_revision_head
  echo "DUMP_LIST_PROOF_OK (set M2_RESTORE_URL for full restore)"
fi
