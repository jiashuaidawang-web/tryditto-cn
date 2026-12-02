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

python3 "$GUARD" require-ci | tee "$META/flyway-guard-ci.txt"
eval "$(python3 "$GUARD" parse-url "$TEST_DB_URL" | sed -n 's/^host=/JDBC_HOST=/p;s/^psql_host=/PGHOST=/p;s/^port=/PGPORT=/p;s/^database=/PGDATABASE=/p')"
: "${PGHOST:?}"
: "${PGPORT:?}"
: "${PGDATABASE:?}"
export TEST_DB_URL PGHOST PGPORT PGDATABASE

python3 - <<PY
import importlib.util, os, pathlib
guard_path = pathlib.Path(r"""$GUARD""").resolve()
spec = importlib.util.spec_from_file_location("flyway_guard", guard_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
target = mod.parse_jdbc_url(os.environ["TEST_DB_URL"])
mod.assert_psql_matches_jdbc(target, os.environ["PGHOST"], int(os.environ["PGPORT"]), os.environ["PGDATABASE"])
print(f"connection_context_ok jdbc_host={target.host} psql_host={os.environ['PGHOST']} port={target.port} db={target.database}")
PY

export PGUSER="$TEST_DB_USER"
export PGPASSWORD="$TEST_DB_PASSWORD"
# Force every psql invocation onto the guarded context (ignore caller PG* overrides after this).
export PGHOST PGPORT PGDATABASE

{
  echo "jdbc_url_redacted=jdbc:postgresql://${JDBC_HOST}:${PGPORT}/${PGDATABASE}"
  echo "psql_host=${PGHOST}"
  echo "psql_port=${PGPORT}"
  echo "psql_db=${PGDATABASE}"
  echo "psql_user=${PGUSER}"
} | tee "$META/flyway-connection-context.txt"

psql -v ON_ERROR_STOP=1 -c "SELECT current_database() AS db, inet_server_addr() AS addr, inet_server_port() AS port, version();" \
  | tee "$META/flyway-postgres-version.txt"

# Confirm live session identity matches guard before any DROP.
psql -v ON_ERROR_STOP=1 -Atc "SELECT current_database();" | tee "$META/flyway-live-db.txt"
LIVE_DB="$(tr -d '[:space:]' < "$META/flyway-live-db.txt")"
if [ "$LIVE_DB" != "aiditto_s01_test" ]; then
  echo "Refusing DROP SCHEMA: live database is '$LIVE_DB'" >&2
  exit 1
fi

# Disposable CI DB only — guarded above.
psql -v ON_ERROR_STOP=1 <<'SQL'
DROP SCHEMA IF EXISTS public CASCADE;
DROP SCHEMA IF EXISTS sim CASCADE;
CREATE SCHEMA public;
CREATE SCHEMA sim;
GRANT ALL ON SCHEMA public TO PUBLIC;
SQL

flyway_cmd() {
  local goal="$1"
  (cd "$TOOL_DIR" && mvn -B -q "org.flywaydb:flyway-maven-plugin:12.4.0:${goal}" \
    -Dflyway.url="$TEST_DB_URL" \
    -Dflyway.user="$TEST_DB_USER" \
    -Dflyway.password="$TEST_DB_PASSWORD" \
    -Dflyway.locations="filesystem:$MIG_DIR" \
    -Dflyway.schemas=public,sim \
    -Dflyway.createSchemas=true \
    -Dflyway.validateOnMigrate=true \
    -Dflyway.baselineOnMigrate=false)
}

echo "=== flyway migrate (blank) ===" | tee "$META/flyway-migrate.log"
set +e
flyway_cmd migrate >>"$META/flyway-migrate.log" 2>&1
MIG_EXIT=$?
set -e
echo "flyway_migrate_exit=$MIG_EXIT" | tee "$META/flyway-migrate-status.txt"
if [ "$MIG_EXIT" != 0 ]; then
  tail -n 80 "$META/flyway-migrate.log"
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
v26 = [r for r in rows if r[0] == "26"]
if len(v26) != 1:
    raise SystemExit(f"expected one V26 row, got {v26}")
if "v5_knowledge_foundation" not in v26[0][2]:
    raise SystemExit(f"V26 script is not knowledge foundation: {v26[0][2]}")
if any("shadow_match" in s for s in scripts):
    raise SystemExit("research shadow V26 must not be present on engineering chain")
if not all(r[4] in {"t", "true", "True"} for r in rows):
    bad = [r for r in rows if r[4] not in {"t", "true", "True"}]
    raise SystemExit(f"unsuccessful migrations: {bad}")
print("v26_script_ok", v26[0][2], "checksum", v26[0][3])
PY

psql -v ON_ERROR_STOP=1 -c "\dt public.v5_*" | tee "$META/flyway-v26-tables.txt"
psql -v ON_ERROR_STOP=1 -Atc \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename IN
   ('v5_evidence','v5_claim','v5_knowledge_snapshot','shadow_run','shadow_pair')
   ORDER BY 1;" | tee "$META/flyway-v26-table-names.txt"

python3 - <<'PY' "$META"
import pathlib, sys
meta = pathlib.Path(sys.argv[1])
names = [l.strip() for l in (meta / "flyway-v26-table-names.txt").read_text().splitlines() if l.strip()]
need = {"v5_evidence", "v5_claim", "v5_knowledge_snapshot"}
forbid = {"shadow_run", "shadow_pair"}
missing = sorted(need - set(names))
extra = sorted(set(names) & forbid)
if missing:
    raise SystemExit(f"missing V26 knowledge tables: {missing}")
if extra:
    raise SystemExit(f"research shadow tables present: {extra}")
print("v26_tables_ok", ",".join(sorted(need)))
PY

echo "=== flyway validate ===" | tee "$META/flyway-validate.log"
set +e
flyway_cmd validate >>"$META/flyway-validate.log" 2>&1
VAL_EXIT=$?
set -e
echo "flyway_validate_exit=$VAL_EXIT" | tee "$META/flyway-validate-status.txt"
if [ "$VAL_EXIT" != 0 ]; then
  tail -n 80 "$META/flyway-validate.log"
  exit "$VAL_EXIT"
fi

echo "=== flyway migrate (idempotent) ===" | tee -a "$META/flyway-migrate.log"
set +e
flyway_cmd migrate >>"$META/flyway-migrate.log" 2>&1
MIG2=$?
set -e
echo "flyway_migrate_idempotent_exit=$MIG2" | tee -a "$META/flyway-migrate-status.txt"
test "$MIG2" = 0

unset PGPASSWORD
echo "FLYWAY_BLANK_MIGRATE_VALIDATE_OK"
