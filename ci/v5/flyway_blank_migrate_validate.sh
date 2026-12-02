#!/usr/bin/env bash
# Isolated blank-DB Flyway migrate + validate for V5 CI (R10-M0 B10).
# Requires TEST_DB_URL / TEST_DB_USER / TEST_DB_PASSWORD.
# Refuses any database name other than aiditto_s01_test (TestDatabaseGuard contract).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
META="${CI_META_DIR:-$ROOT/ci-meta}"
MIG_DIR="$ROOT/api/aiditto-app/src/main/resources/db/migration"
TOOL_DIR="$ROOT/ci/v5/flyway-tool"

mkdir -p "$META"

: "${TEST_DB_URL:?TEST_DB_URL is required}"
: "${TEST_DB_USER:?TEST_DB_USER is required}"
: "${TEST_DB_PASSWORD:?TEST_DB_PASSWORD is required}"

python3 - <<'PY' "$TEST_DB_URL"
import sys
url = sys.argv[1].strip()
prefix = "jdbc:postgresql://"
if not url.startswith(prefix):
    raise SystemExit("TEST_DB_URL must be a PostgreSQL JDBC URL")
if "@" in url[len(prefix):]:
    raise SystemExit("TEST_DB_URL must not embed credentials")
rest = url[len(prefix):]
hostport, _, path = rest.partition("/")
host = hostport.split(":")[0].lower()
db = path.split("?", 1)[0]
if host not in {"localhost", "127.0.0.1", "::1", "postgres"}:
    raise SystemExit(f"host {host!r} is not an allowed test host")
if db != "aiditto_s01_test":
    raise SystemExit(f"Refusing database {db!r}; expected aiditto_s01_test")
print(f"guard_ok host={host} database={db}")
PY

export PGPASSWORD="$TEST_DB_PASSWORD"
psql -h 127.0.0.1 -U "$TEST_DB_USER" -d aiditto_s01_test -v ON_ERROR_STOP=1 -c "SELECT version();" \
  | tee "$META/flyway-postgres-version.txt"
# Ensure blank public/sim for this verification (disposable CI DB only).
psql -h 127.0.0.1 -U "$TEST_DB_USER" -d aiditto_s01_test -v ON_ERROR_STOP=1 <<'SQL'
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

psql -h 127.0.0.1 -U "$TEST_DB_USER" -d aiditto_s01_test -v ON_ERROR_STOP=1 -c \
  "SELECT installed_rank, version, description, type, script, checksum, success
   FROM flyway_schema_history
   ORDER BY installed_rank;" \
  | tee "$META/flyway-schema-history.txt"

psql -h 127.0.0.1 -U "$TEST_DB_USER" -d aiditto_s01_test -v ON_ERROR_STOP=1 -Atc \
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
if not all(r[4] == "t" or r[4] == "true" or r[4] == "True" for r in rows):
    # psql -At success is t/f for boolean
    bad = [r for r in rows if r[4] not in {"t", "true", "True"}]
    raise SystemExit(f"unsuccessful migrations: {bad}")
print("v26_script_ok", v26[0][2], "checksum", v26[0][3])
PY

psql -h 127.0.0.1 -U "$TEST_DB_USER" -d aiditto_s01_test -v ON_ERROR_STOP=1 -c "\dt public.v5_*" \
  | tee "$META/flyway-v26-tables.txt"
psql -h 127.0.0.1 -U "$TEST_DB_USER" -d aiditto_s01_test -v ON_ERROR_STOP=1 -Atc \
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

# Re-migrate must be a no-op (already applied).
echo "=== flyway migrate (idempotent) ===" | tee -a "$META/flyway-migrate.log"
set +e
flyway_cmd migrate >>"$META/flyway-migrate.log" 2>&1
MIG2=$?
set -e
echo "flyway_migrate_idempotent_exit=$MIG2" | tee -a "$META/flyway-migrate-status.txt"
test "$MIG2" = 0

unset PGPASSWORD
echo "FLYWAY_BLANK_MIGRATE_VALIDATE_OK"
