# R10-M0 Flyway V26 Reconciliation (R09-44)

## Facts

| Side | File | Branch / SHA | SHA-256 | Tables |
| --- | --- | --- | --- | --- |
| Engineering (target) | `V26__v5_knowledge_foundation.sql` | `feature/v5-engineering` @ `5e2f0e2` | `d0309553da6007a75579736e8afa07b88fed487e541142a952cfaf972212eeb2` | `v5_evidence`, `v5_claim`, `v5_knowledge_snapshot` |
| Research | `V26__shadow_match_run.sql` | `research/r08-b-model-validation` @ `98dea7a` | `e20e755faf5aa80cea31bcf7b9c4405dd27c5ea01f38bca25077d4269463c781` | `shadow_run`, `shadow_pair` |

Consumers: eng V26 consumers empty (M01 scaffold). Research shadow tables serve isolated shadow matching research — not production publish.

**Default engineering baseline:** keep eng knowledge V26. Research shadow V26 must **not** auto-merge into engineering.

## Prohibited

- Edit applied migration files
- Tamper Flyway checksums / `repair` to hide collision
- `clean` non-M0 disposable DBs
- Production migration this round
- Add new Flyway file in M0

## Scenarios

### A. New blank isolated DB

Apply engineering migration chain including eng V26 knowledge. Validate history. Shadow tables absent until a **new** later version is designed after history check.

### B. DB already applied eng V26 knowledge

Continue from current history. Do not replace V26 file. Future shadow needs `V27+` (or agreed next free version) with distinct content after verifying `flyway_schema_history`.

### C. DB already applied research V26 shadow

Treat as incompatible with eng V26 filename/version collision. Do **not** checksum-rewrite. Options (require separate design + approval before execute):

1. Dispose isolated research DB and recreate from eng chain (only if disposable/isolated).
2. Keep research DB on research lineage; never point engineering app at it.
3. Greenfield eng DB for engineering work; import only non-conflicting data via explicit scripts (not Flyway repair).

### D. V26 history unknown

Stop. Inspect `flyway_schema_history` (script checksum, description, success). Classify as B or C or mixed. Production history if inaccessible → `NOT_VERIFIED` (cannot infer from blank test success).

## M0 runtime verification

### Local (75f7ff7)

Docker/psql absent; TCP `127.0.0.1:5432` closed → B10 BLOCKED locally (historical).

### CI CLOSE (d45bcbc / run 46838563130)

`ci/v5/flyway_blank_migrate_validate.sh` on GHA `postgres:16` / `aiditto_s01_test`:

- Blank migrate of engineering chain including `V26__v5_knowledge_foundation.sql` → success  
- `flyway validate` → success  
- Tables present: `v5_evidence`, `v5_claim`, `v5_knowledge_snapshot`  
- Research `shadow_run` / `shadow_pair` absent  
- Re-checked by `safety-gates-report` against uploaded artifacts  

This verifies **scenario A** (blank isolated DB) only. Production history remains **NOT_VERIFIED**.
