#!/usr/bin/env bash
# Explicitly publish ditto.message.new_sessions_allowed=true for isolated CI / local demos.
# RuntimeConfigResolver fails closed when the key is NEVER_CONFIGURED; MessageDittoIT seeds the
# same way. This does not weaken production — it only writes the disposable test database.
set -euo pipefail

: "${TEST_DB_URL:?TEST_DB_URL required}"
: "${TEST_DB_USER:?TEST_DB_USER required}"
: "${TEST_DB_PASSWORD:?TEST_DB_PASSWORD required}"

KEY='ditto.message.new_sessions_allowed'
# Json.canonicalWrite({"value":true}) → {"value":true}
DIGEST='8c5aaab6e1efdec7f7f9f65cc0de77461c36a46e6b7c9ee7a35299dd6e8449ee'
PAYLOAD='{"value":true}'

# jdbc:postgresql://host:port/db?... → host/port/db for psql
HOST_PORT_DB="${TEST_DB_URL#jdbc:postgresql://}"
HOST_PORT_DB="${HOST_PORT_DB%%\?*}"
HOST="${HOST_PORT_DB%%:*}"
REST="${HOST_PORT_DB#*:}"
PORT="${REST%%/*}"
DB="${REST#*/}"

export PGPASSWORD="$TEST_DB_PASSWORD"
psql -v ON_ERROR_STOP=1 -h "$HOST" -p "$PORT" -U "$TEST_DB_USER" -d "$DB" <<SQL
INSERT INTO v5_admin_config_version
  (config_key, version, payload, status, digest, change_reason, created_by, created_at)
VALUES
  ('${KEY}', 1, '${PAYLOAD}'::jsonb, 'PUBLISHED', '${DIGEST}', 'ci explicit allow', NULL, now())
ON CONFLICT (config_key, version) DO NOTHING;

UPDATE v5_admin_config_item
   SET current_version = 1
 WHERE config_key = '${KEY}'
   AND current_version IS NULL;

SELECT config_key, current_version
  FROM v5_admin_config_item
 WHERE config_key = '${KEY}';
SQL

echo "SEED_DITTO_NEW_SESSIONS_ALLOWED_OK"
