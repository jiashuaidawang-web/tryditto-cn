#!/usr/bin/env bash
# Isolated blank-DB Flyway migrate + validate for V5 CI (R10-M0 B10).
# Destructive DROP SCHEMA CASCADE is allowed only after flyway_guard.py accepts
# GitHub Actions V5 CI identity (or an explicit disposable-DB override) and only
# against aiditto_s01_test. psql and Flyway must share the same host/port/database.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
META="${CI_META_DIR:-$ROOT/ci-meta}"
MIG_DIR="$ROOT/api/aiditto-app/src/main/resources/db/migration"
TOOL_DIR="$ROOT/ci/v5/flyway-tool"
GUARD="$ROOT/ci/v5/flyway_guard.py"

mkdir -p "$META"

: "${TEST_DB_URL:?TEST_DB_URL is required}"
: "${TEST_DB_USER:?TEST_DB_USER is required}"
: "${TEST_DB_PASSWORD:?TEST_DB_PASSWORD is required}"

dump_meta() {
  echo "---- flyway meta (redacted) ----" >&2
  for f in "$META"/*; do
    [ -f "$f" ] || continue
    case "$f" in
      *password*|*secret*) continue ;;
    esac
    echo "===== $(basename "$f") =====" >&2
    # strip obvious secrets
    sed -E 's/(password|PASSWORD|Bearer)[=:].*/\1=***/g' "$f" | tail -n 80 >&2 || true
  done
  if [ -f "$META/flyway-migrate.log" ]; then
    # Surface into GitHub Actions annotations (readable without admin log download).
    # Prefer SQL/Migration failure lines; still redact credentials. Use grep (rg may be absent).
    if grep -E -n "ERROR|Exception|Migration .+ failed|SQL State|ERROR:" "$META/flyway-migrate.log" \
      | tail -n 40 \
      | while IFS= read -r line; do
          cleaned=$(printf '%s' "$line" | tr '\r' ' ' | sed -E 's/(password|PASSWORD|Bearer)[=:][^ ]*/\1=***/g; s#jdbc:postgresql://[^ ]+#jdbc:postgresql://***/#g' | cut -c1-240)
          [ -n "$cleaned" ] && echo "::error title=flyway-migrate::$cleaned"
        done
    then
      :
    else
      tail -n 40 "$META/flyway-migrate.log" | while IFS= read -r line; do
        cleaned=$(printf '%s' "$line" | tr '\r' ' ' | sed -E 's/(password|PASSWORD|Bearer)[=:][^ ]*/\1=***/g; s#jdbc:postgresql://[^ ]+#jdbc:postgresql://***/#g' | cut -c1-240)
        case "$cleaned" in
          *password=***|*PASSWORD=***|*Bearer=***) continue ;;
        esac
        [ -n "$cleaned" ] && echo "::error title=flyway-migrate::$cleaned"
      done
    fi
  fi
  if [ -f "$META/flyway-v26-table-names.txt" ]; then
    echo "::error title=flyway-tables::$(tr '\n' ',' <"$META/flyway-v26-table-names.txt" | cut -c1-200)"
  fi
}
trap 'ec=$?; if [ "$ec" -ne 0 ]; then dump_meta; fi; exit "$ec"' EXIT

python3 "$GUARD" require-ci | tee "$META/flyway-guard-ci.txt"

# Write a sourced env file so host/port/db stay consistent for psql + Flyway.
python3 "$GUARD" parse-url "$TEST_DB_URL" > "$META/flyway-parse-url.txt"
python3 - <<PY > "$META/flyway-parsed-target.env"
from pathlib import Path
vals = {}
for line in Path(r"""$META/flyway-parse-url.txt""").read_text().splitlines():
    line = line.strip()
    if not line or "=" not in line:
        continue
    k, v = line.split("=", 1)
    vals[k] = v
required = ("host", "psql_host", "port", "database")
missing = [k for k in required if k not in vals]
if missing:
    raise SystemExit(f"parse-url missing fields: {missing}")
print(f"export JDBC_HOST={vals['host']}")
print(f"export PGHOST={vals['psql_host']}")
print(f"export PGPORT={vals['port']}")
print(f"export PGDATABASE={vals['database']}")
PY
cat "$META/flyway-parsed-target.env"
# shellcheck disable=SC1091
source "$META/flyway-parsed-target.env"
export PGUSER="$TEST_DB_USER"
export PGPASSWORD="$TEST_DB_PASSWORD"
export TEST_DB_URL

python3 - <<PY
import importlib.util, os, pathlib
guard_path = pathlib.Path(r"""$GUARD""").resolve()
spec = importlib.util.spec_from_file_location("flyway_guard", guard_path)
mod = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)
target = mod.parse_jdbc_url(os.environ["TEST_DB_URL"])
mod.assert_psql_matches_jdbc(target, os.environ["PGHOST"], int(os.environ["PGPORT"]), os.environ["PGDATABASE"])
print(f"connection_context_ok jdbc_host={target.host} psql_host={os.environ['PGHOST']} port={target.port} db={target.database}")
PY

{
  echo "jdbc_url_redacted=jdbc:postgresql://${JDBC_HOST}:${PGPORT}/${PGDATABASE}"
  echo "psql_host=${PGHOST}"
  echo "psql_port=${PGPORT}"
  echo "psql_db=${PGDATABASE}"
  echo "psql_user=${PGUSER}"
} | tee "$META/flyway-connection-context.txt"

psql -v ON_ERROR_STOP=1 -c "SELECT current_database() AS db, COALESCE(host(inet_server_addr())::text, 'null') AS addr, inet_server_port() AS port, version();" \
  | tee "$META/flyway-postgres-version.txt"

LIVE_DB="$(psql -v ON_ERROR_STOP=1 -Atc "SELECT current_database();" | tr -d '[:space:]')"
echo "$LIVE_DB" | tee "$META/flyway-live-db.txt"
if [ "$LIVE_DB" != "aiditto_s01_test" ]; then
  echo "Refusing DROP SCHEMA: live database is '$LIVE_DB'" >&2
  exit 1
fi

# Disposable CI DB only — guarded above.
psql -v ON_ERROR_STOP=1 <<'SQL'
DROP SCHEMA IF EXISTS public CASCADE;
DROP SCHEMA IF EXISTS sim CASCADE;
CREATE SCHEMA public AUTHORIZATION CURRENT_USER;
CREATE SCHEMA sim AUTHORIZATION CURRENT_USER;
GRANT ALL ON SCHEMA public TO PUBLIC;
GRANT ALL ON SCHEMA sim TO PUBLIC;
SQL

# Prove the session still reaches the disposable DB after reset.
psql -v ON_ERROR_STOP=1 -Atc "SELECT current_database();" | tee "$META/flyway-live-db-after-reset.txt"
AFTER="$(tr -d '[:space:]' < "$META/flyway-live-db-after-reset.txt")"
if [ "$AFTER" != "aiditto_s01_test" ]; then
  echo "Refusing migrate: database after reset is '$AFTER'" >&2
  exit 1
fi

flyway_cmd() {
  local goal="$1"
  shift
  local attempt=1
  local max_attempts=4
  local status=0
  # Maven Central transfer flakes should not fail an otherwise green migrate.
  while [ "$attempt" -le "$max_attempts" ]; do
    set +e
    (cd "$TOOL_DIR" && mvn -B "org.flywaydb:flyway-maven-plugin:12.4.0:${goal}" \
      -Dflyway.url="$TEST_DB_URL" \
      -Dflyway.user="$TEST_DB_USER" \
      -Dflyway.password="$TEST_DB_PASSWORD" \
      -Dflyway.locations="filesystem:$MIG_DIR" \
      -Dflyway.schemas=public,sim \
      -Dflyway.createSchemas=true \
      -Dflyway.validateOnMigrate=true \
      -Dflyway.baselineOnMigrate=false \
      "$@")
    status=$?
    set -e
    if [ "$status" -eq 0 ]; then
      return 0
    fi
    if [ "$attempt" -eq "$max_attempts" ]; then
      return "$status"
    fi
    echo "flyway_cmd ${goal} attempt ${attempt} failed with ${status}; retrying" >&2
    sleep $((attempt * 5))
    attempt=$((attempt + 1))
  done
  return "$status"
}

echo "=== flyway migrate (blank) ===" | tee "$META/flyway-migrate.log"
set +e
flyway_cmd migrate >>"$META/flyway-migrate.log" 2>&1
MIG_EXIT=$?
set -e
echo "flyway_migrate_exit=$MIG_EXIT" | tee "$META/flyway-migrate-status.txt"
if [ "$MIG_EXIT" != 0 ]; then
  tail -n 120 "$META/flyway-migrate.log" >&2
  exit "$MIG_EXIT"
fi

psql -v ON_ERROR_STOP=1 -c \
  "SELECT installed_rank, version, description, type, script, checksum, success
   FROM flyway_schema_history
   ORDER BY installed_rank;" \
  | tee "$META/flyway-schema-history.txt"

psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT version || '|' || description || '|' || script || '|' || COALESCE(checksum::text,'') || '|' || success
   FROM flyway_schema_history ORDER BY installed_rank;" \
  > "$META/flyway-schema-history.tsv"

python3 - <<'PY' "$META"
import pathlib, sys
meta = pathlib.Path(sys.argv[1])
rows = [line.strip().split("|") for line in (meta / "flyway-schema-history.tsv").read_text().splitlines() if line.strip()]
versions = [r[0] for r in rows if r[0]]
scripts = [r[2] for r in rows]
print(f"history_rows={len(rows)} versions={versions}")
if "26" not in versions:
    raise SystemExit("V26 missing from flyway_schema_history")
if "27" not in versions:
    print(f"::error title=flyway-history::V27 missing; versions={versions}")
    raise SystemExit("V27 missing from flyway_schema_history")
if "28" not in versions:
    print(f"::error title=flyway-history::V28 missing; versions={versions}")
    raise SystemExit("V28 missing from flyway_schema_history")
if "29" not in versions:
    print(f"::error title=flyway-history::V29 missing; versions={versions}")
    raise SystemExit("V29 missing from flyway_schema_history")
if "30" not in versions:
    print(f"::error title=flyway-history::V30 missing; versions={versions}")
    raise SystemExit("V30 missing from flyway_schema_history")
if "31" not in versions:
    print(f"::error title=flyway-history::V31 missing; versions={versions}")
    raise SystemExit("V31 missing from flyway_schema_history")
v26 = [r for r in rows if r[0] == "26"]
v27 = [r for r in rows if r[0] == "27"]
v28 = [r for r in rows if r[0] == "28"]
v29 = [r for r in rows if r[0] == "29"]
v30 = [r for r in rows if r[0] == "30"]
v31 = [r for r in rows if r[0] == "31"]
if len(v26) != 1:
    print(f"::error title=flyway-history::expected one V26 row, got {v26}")
    raise SystemExit(f"expected one V26 row, got {v26}")
if len(v27) != 1:
    print(f"::error title=flyway-history::expected one V27 row, got {v27}")
    raise SystemExit(f"expected one V27 row, got {v27}")
if len(v28) != 1:
    print(f"::error title=flyway-history::expected one V28 row, got {v28}")
    raise SystemExit(f"expected one V28 row, got {v28}")
if len(v29) != 1:
    print(f"::error title=flyway-history::expected one V29 row, got {v29}")
    raise SystemExit(f"expected one V29 row, got {v29}")
if len(v30) != 1:
    print(f"::error title=flyway-history::expected one V30 row, got {v30}")
    raise SystemExit(f"expected one V30 row, got {v30}")
if "v5_knowledge_foundation" not in v26[0][2]:
    raise SystemExit(f"V26 script is not knowledge foundation: {v26[0][2]}")
if "v5_purpose_consent" not in v27[0][2]:
    print(f"::error title=flyway-history::V27 script unexpected: {v27[0]}")
    raise SystemExit(f"V27 script is not purpose consent: {v27[0][2]}")
if "v5_purpose_consent_hardening" not in v28[0][2]:
    print(f"::error title=flyway-history::V28 script unexpected: {v28[0]}")
    raise SystemExit(f"V28 script is not purpose consent hardening: {v28[0][2]}")
if "v5_trusted_user_knowledge" not in v29[0][2]:
    print(f"::error title=flyway-history::V29 script unexpected: {v29[0]}")
    raise SystemExit(f"V29 script is not trusted user knowledge: {v29[0][2]}")
if "knowledge_authority_hardening" not in v30[0][2]:
    print(f"::error title=flyway-history::V30 script unexpected: {v30[0]}")
    raise SystemExit(f"V30 script is not knowledge authority hardening: {v30[0][2]}")
if len(v31) != 1:
    print(f"::error title=flyway-history::expected one V31 row, got {v31}")
    raise SystemExit(f"expected one V31 row, got {v31}")
if "snapshot_supersede_key" not in v31[0][2]:
    print(f"::error title=flyway-history::V31 script unexpected: {v31[0]}")
    raise SystemExit(f"V31 script is not snapshot supersede key: {v31[0][2]}")
if any("shadow_match" in s for s in scripts):
    raise SystemExit("research shadow V26 must not be present on engineering chain")
if not all(r[4] in {"t", "true", "True"} for r in rows):
    bad = [r for r in rows if r[4] not in {"t", "true", "True"}]
    print(f"::error title=flyway-history::unsuccessful migrations: {bad}")
    raise SystemExit(f"unsuccessful migrations: {bad}")
print("v26_script_ok", v26[0][2], "checksum", v26[0][3])
print("v27_script_ok", v27[0][2], "checksum", v27[0][3])
print("v28_script_ok", v28[0][2], "checksum", v28[0][3])
print("v29_script_ok", v29[0][2], "checksum", v29[0][3])
print("v30_script_ok", v30[0][2], "checksum", v30[0][3])
print("v31_script_ok", v31[0][2], "checksum", v31[0][3])
if "32" not in versions:
    print(f"::error title=flyway-history::V32 missing; versions={versions}")
    raise SystemExit("V32 missing from flyway_schema_history")
v32 = [r for r in rows if r[0] == "32"]
if len(v32) != 1:
    print(f"::error title=flyway-history::expected one V32 row, got {v32}")
    raise SystemExit(f"expected one V32 row, got {v32}")
if "v5_message_ditto" not in v32[0][2]:
    print(f"::error title=flyway-history::V32 script unexpected: {v32[0]}")
    raise SystemExit(f"V32 script is not message ditto: {v32[0][2]}")
print("v32_script_ok", v32[0][2], "checksum", v32[0][3])
for ver, needle in (("33", "v5_admin_foundation"), ("34", "v5_admin_model_center"),
                    ("35", "v5_admin_config_budget_policy"), ("36", "v5_admin_control_plane_hardening")):
    if ver not in versions:
        print(f"::error title=flyway-history::V{ver} missing; versions={versions}")
        raise SystemExit(f"V{ver} missing from flyway_schema_history")
    rows_v = [r for r in rows if r[0] == ver]
    if len(rows_v) != 1:
        print(f"::error title=flyway-history::expected one V{ver} row, got {rows_v}")
        raise SystemExit(f"expected one V{ver} row, got {rows_v}")
    if needle not in rows_v[0][2]:
        print(f"::error title=flyway-history::V{ver} script unexpected: {rows_v[0]}")
        raise SystemExit(f"V{ver} script unexpected: {rows_v[0][2]}")
    print(f"v{ver}_script_ok", rows_v[0][2], "checksum", rows_v[0][3])
PY

psql -v ON_ERROR_STOP=1 -c "\dt public.v5_*" | tee "$META/flyway-v26-tables.txt"
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename IN
   ('v5_evidence','v5_claim','v5_knowledge_snapshot','v5_purpose_consent','v5_consent_receipt','v5_consent_policy','v5_consent_idempotency','v5_knowledge_proposal','v5_knowledge_confirmation','v5_knowledge_revision_head','v5_knowledge_idempotency','shadow_run','shadow_pair')
   ORDER BY 1;" | tee "$META/flyway-v26-table-names.txt"

python3 - <<'PY' "$META"
import pathlib, sys
meta = pathlib.Path(sys.argv[1])
names = [l.strip() for l in (meta / "flyway-v26-table-names.txt").read_text().splitlines() if l.strip()]
need = {
    "v5_evidence", "v5_claim", "v5_knowledge_snapshot",
    "v5_purpose_consent", "v5_consent_receipt", "v5_consent_policy", "v5_consent_idempotency",
    "v5_knowledge_proposal", "v5_knowledge_confirmation", "v5_knowledge_revision_head",
    "v5_knowledge_idempotency",
}
forbid = {"shadow_run", "shadow_pair"}
missing = sorted(need - set(names))
extra = sorted(set(names) & forbid)
if missing:
    print(f"::error title=flyway-tables::missing={missing}; present={names}")
    raise SystemExit(f"missing V26/V27/V29 v5 tables: {missing}")
if extra:
    print(f"::error title=flyway-tables::research shadow tables present: {extra}")
    raise SystemExit(f"research shadow tables present: {extra}")
print("v26_v27_v29_tables_ok", ",".join(sorted(need)))
(meta / "flyway-v27-table-names.txt").write_text("\n".join(sorted(n for n in names if n.startswith("v5_consent") or n == "v5_purpose_consent")) + "\n")
PY

psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename IN
   ('v5_ditto_session','v5_ditto_message','v5_ditto_turn','v5_ditto_idempotency','v5_budget_account','v5_logical_task_budget','v5_budget_reservation','v5_model_invocation','v5_cost_ledger')
   ORDER BY 1;" | tee "$META/flyway-v32-table-names.txt"
python3 - <<'PY' "$META"
import pathlib, sys
meta = pathlib.Path(sys.argv[1])
names = [l.strip() for l in (meta / "flyway-v32-table-names.txt").read_text().splitlines() if l.strip()]
need = {
    "v5_ditto_session", "v5_ditto_message", "v5_ditto_turn", "v5_ditto_idempotency",
    "v5_budget_account", "v5_logical_task_budget", "v5_budget_reservation",
    "v5_model_invocation", "v5_cost_ledger",
}
missing = sorted(need - set(names))
if missing:
    print(f"::error title=flyway-tables::missing V32 tables={missing}; present={names}")
    raise SystemExit(f"missing V32 message ditto tables: {missing}")
print("v32_tables_ok", ",".join(sorted(need)))
PY

psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename IN
   ('v5_admin_principal','v5_admin_credential','v5_admin_session','v5_admin_role','v5_admin_permission',
    'v5_admin_provider','v5_admin_model','v5_admin_model_route','v5_admin_prompt_version','v5_admin_output_schema',
    'v5_admin_config_item','v5_admin_config_version','v5_admin_config_release','v5_admin_budget_policy','v5_admin_audit_event',
    'v5_admin_data_scope','v5_admin_data_scope_subject','v5_admin_provider_revision','v5_admin_model_revision',
    'v5_admin_route_task_lock')
   ORDER BY 1;" | tee "$META/flyway-v33-table-names.txt"
python3 - <<'PY' "$META"
import pathlib, sys
meta = pathlib.Path(sys.argv[1])
names = [l.strip() for l in (meta / "flyway-v33-table-names.txt").read_text().splitlines() if l.strip()]
need = {
    "v5_admin_principal", "v5_admin_credential", "v5_admin_session", "v5_admin_role", "v5_admin_permission",
    "v5_admin_provider", "v5_admin_model", "v5_admin_model_route", "v5_admin_prompt_version", "v5_admin_output_schema",
    "v5_admin_config_item", "v5_admin_config_version", "v5_admin_config_release", "v5_admin_budget_policy",
    "v5_admin_audit_event",
    "v5_admin_data_scope", "v5_admin_data_scope_subject", "v5_admin_provider_revision", "v5_admin_model_revision",
    "v5_admin_route_task_lock",
}
missing = sorted(need - set(names))
if missing:
    print(f"::error title=flyway-tables::missing V33+ admin tables={missing}; present={names}")
    raise SystemExit(f"missing V33+ admin tables: {missing}")
print("v33_admin_tables_ok", ",".join(sorted(need)))
PY

# V28 hardening column must exist on current projection.
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT column_name FROM information_schema.columns
   WHERE table_schema='public' AND table_name='v5_purpose_consent' AND column_name='effective_at';" \
  | tee "$META/flyway-v28-effective-at.txt"
test "$(tr -d '[:space:]' <"$META/flyway-v28-effective-at.txt")" = "effective_at"

psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT column_name FROM information_schema.columns
   WHERE table_schema='public' AND table_name='v5_knowledge_snapshot' AND column_name='frozen_body';" \
  | tee "$META/flyway-v30-frozen-body.txt"
test "$(tr -d '[:space:]' <"$META/flyway-v30-frozen-body.txt")" = "frozen_body"

echo "=== flyway validate ===" | tee "$META/flyway-validate.log"
set +e
flyway_cmd validate >>"$META/flyway-validate.log" 2>&1
VAL_EXIT=$?
set -e
echo "flyway_validate_exit=$VAL_EXIT" | tee "$META/flyway-validate-status.txt"
if [ "$VAL_EXIT" != 0 ]; then
  tail -n 120 "$META/flyway-validate.log" >&2
  exit "$VAL_EXIT"
fi

echo "=== flyway migrate (idempotent) ===" | tee -a "$META/flyway-migrate.log"
set +e
flyway_cmd migrate >>"$META/flyway-migrate.log" 2>&1
MIG2=$?
set -e
echo "flyway_migrate_idempotent_exit=$MIG2" | tee -a "$META/flyway-migrate-status.txt"
test "$MIG2" = 0

# V27 → V28 → V29 → V30 upgrade path on a fresh disposable schema reset.
echo "=== flyway V27-then-V28-then-V29-then-V30 upgrade ===" | tee "$META/flyway-v27-to-v28.log"
psql -v ON_ERROR_STOP=1 <<'SQL'
DROP SCHEMA IF EXISTS public CASCADE;
DROP SCHEMA IF EXISTS sim CASCADE;
CREATE SCHEMA public AUTHORIZATION CURRENT_USER;
CREATE SCHEMA sim AUTHORIZATION CURRENT_USER;
GRANT ALL ON SCHEMA public TO PUBLIC;
GRANT ALL ON SCHEMA sim TO PUBLIC;
SQL
set +e
flyway_cmd migrate -Dflyway.target=27 >>"$META/flyway-v27-to-v28.log" 2>&1
T27=$?
set -e
echo "flyway_target27_exit=$T27" | tee -a "$META/flyway-v27-to-v28-status.txt"
test "$T27" = 0
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
  | tee "$META/flyway-after-target27.txt"
test "$(tr -d '[:space:]' <"$META/flyway-after-target27.txt")" = "27"
set +e
flyway_cmd migrate -Dflyway.target=28 >>"$META/flyway-v27-to-v28.log" 2>&1
T28=$?
set -e
echo "flyway_upgrade_to_v28_exit=$T28" | tee -a "$META/flyway-v27-to-v28-status.txt"
test "$T28" = 0
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
  | tee "$META/flyway-after-upgrade28.txt"
test "$(tr -d '[:space:]' <"$META/flyway-after-upgrade28.txt")" = "28"
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT column_name FROM information_schema.columns
   WHERE table_schema='public' AND table_name='v5_purpose_consent' AND column_name='effective_at';" \
  | tee -a "$META/flyway-v28-effective-at.txt"
set +e
flyway_cmd migrate -Dflyway.target=29 >>"$META/flyway-v27-to-v28.log" 2>&1
T29=$?
set -e
echo "flyway_upgrade_to_v29_exit=$T29" | tee -a "$META/flyway-v27-to-v28-status.txt"
test "$T29" = 0
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
  | tee "$META/flyway-after-upgrade29.txt"
test "$(tr -d '[:space:]' <"$META/flyway-after-upgrade29.txt")" = "29"
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename='v5_knowledge_proposal';" \
  | tee "$META/flyway-v29-proposal-table.txt"
test "$(tr -d '[:space:]' <"$META/flyway-v29-proposal-table.txt")" = "v5_knowledge_proposal"
set +e
flyway_cmd migrate -Dflyway.target=30 >>"$META/flyway-v27-to-v28.log" 2>&1
T30=$?
set -e
echo "flyway_upgrade_to_v30_exit=$T30" | tee -a "$META/flyway-v27-to-v28-status.txt"
test "$T30" = 0
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
  | tee "$META/flyway-after-upgrade30.txt"
test "$(tr -d '[:space:]' <"$META/flyway-after-upgrade30.txt")" = "30"
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT column_name FROM information_schema.columns
   WHERE table_schema='public' AND table_name='v5_knowledge_snapshot' AND column_name='frozen_body';" \
  | tee "$META/flyway-v30-frozen-body-after-upgrade.txt"
test "$(tr -d '[:space:]' <"$META/flyway-v30-frozen-body-after-upgrade.txt")" = "frozen_body"
set +e
flyway_cmd migrate -Dflyway.target=31 >>"$META/flyway-v27-to-v28.log" 2>&1
T31=$?
set -e
echo "flyway_upgrade_to_v31_exit=$T31" | tee -a "$META/flyway-v27-to-v28-status.txt"
test "$T31" = 0
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
  | tee "$META/flyway-after-upgrade31.txt"
test "$(tr -d '[:space:]' <"$META/flyway-after-upgrade31.txt")" = "31"
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT indexname FROM pg_indexes WHERE schemaname='public' AND indexname='uq_v5_snapshot_user_purpose_kr_consent';" \
  | tee "$META/flyway-v31-dropped-index.txt"
test ! -s "$META/flyway-v31-dropped-index.txt"
set +e
flyway_cmd migrate -Dflyway.target=32 >>"$META/flyway-v27-to-v28.log" 2>&1
T32=$?
set -e
echo "flyway_upgrade_to_v32_exit=$T32" | tee -a "$META/flyway-v27-to-v28-status.txt"
test "$T32" = 0
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
  | tee "$META/flyway-after-upgrade32.txt"
test "$(tr -d '[:space:]' <"$META/flyway-after-upgrade32.txt")" = "32"
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename='v5_ditto_session';" \
  | tee "$META/flyway-v32-session-table-after-upgrade.txt"
test "$(tr -d '[:space:]' <"$META/flyway-v32-session-table-after-upgrade.txt")" = "v5_ditto_session"

unset PGPASSWORD
trap - EXIT
echo "FLYWAY_BLANK_MIGRATE_VALIDATE_OK"
