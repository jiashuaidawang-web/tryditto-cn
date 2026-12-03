#!/usr/bin/env bash
# Publish ditto.message.new_sessions_allowed=true on the disposable CI DB.
#
# RuntimeConfigResolver fails closed when the key is NEVER_CONFIGURED.
# MessageDittoIT seeds the same switch. This does not weaken production.
#
# Must run after the app has started: flyway_blank_migrate_validate.sh leaves the
# disposable DB on an upgrade-path tip below head; app Flyway advances to V35+.
set -euo pipefail

API_BASE="${1:-http://127.0.0.1:8080}"
ADMIN_USER="${ADMIN_BOOTSTRAP_USERNAME:-admin01_ci}"
ADMIN_PASS="${ADMIN_BOOTSTRAP_PASSWORD:-Admin01-Ci-Bootstrap!}"
KEY='ditto.message.new_sessions_allowed'

curl -sS -X POST "$API_BASE/api/v5/admin/auth/bootstrap" \
  -H 'content-type: application/json' \
  -d '{"force":true}' >/tmp/admin-bootstrap.json || true

LOGIN=$(curl -sS -X POST "$API_BASE/api/v5/admin/auth/login" \
  -H 'content-type: application/json' \
  -d "{\"username\":\"$ADMIN_USER\",\"password\":\"$ADMIN_PASS\"}")
TOKEN=$(printf '%s' "$LOGIN" | python3 -c 'import json,sys; print(json.load(sys.stdin)["token"])')
test -n "$TOKEN"

DRAFT=$(curl -sS -X POST "$API_BASE/api/v5/admin/configs/$KEY/drafts" \
  -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' \
  -H "Idempotency-Key: ci-seed-new-sessions-draft" \
  -d '{"payload":{"value":true},"changeReason":"ci explicit allow"}')
DRAFT_VERSION=$(printf '%s' "$DRAFT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')
test -n "$DRAFT_VERSION"

EFFECTIVE=$(curl -sS -X GET "$API_BASE/api/v5/admin/configs/$KEY/effective" \
  -H "authorization: Bearer $TOKEN" || echo '{}')
EXPECTED=$(EFFECTIVE_JSON="$EFFECTIVE" python3 - <<'PY'
import json, os
body = json.loads(os.environ.get("EFFECTIVE_JSON") or "{}")
ver = body.get("version")
# NEVER_CONFIGURED / absent current → expectedVersion 0 (same as AdminControlPlaneIT).
print(0 if ver is None else int(ver))
PY
)

PUB=$(curl -sS -X POST "$API_BASE/api/v5/admin/configs/$KEY/publish" \
  -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' \
  -H "Idempotency-Key: ci-seed-new-sessions-publish" \
  -d "{\"expectedVersion\":$EXPECTED,\"draftVersion\":$DRAFT_VERSION,\"changeReason\":\"ci explicit allow\"}")
printf '%s' "$PUB" | python3 -c 'import json,sys; b=json.load(sys.stdin); assert "version" in b, b; print("SEED_DITTO_NEW_SESSIONS_ALLOWED_OK version=%s" % b["version"])'
