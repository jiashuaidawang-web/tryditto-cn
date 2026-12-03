-- V5 admin control plane hardening.
-- Alters v5_admin_idempotency (created in V33) and adds data scope.
-- Does not rewrite V1–V35.

ALTER TABLE v5_admin_idempotency
    ADD COLUMN status VARCHAR(16) NOT NULL DEFAULT 'COMPLETED';

ALTER TABLE v5_admin_idempotency
    ALTER COLUMN status DROP DEFAULT;

ALTER TABLE v5_admin_idempotency
    ALTER COLUMN response_json DROP NOT NULL;

ALTER TABLE v5_admin_idempotency
    ADD CONSTRAINT ck_v5_admin_idempotency_status
        CHECK (status IN ('IN_PROGRESS', 'COMPLETED', 'FAILED'));

-- Admin data scope. A functional permission such as users.read does not grant global reads.
-- Missing row is treated as NONE by the session resolver.

CREATE TABLE v5_admin_data_scope (
    admin_id    BIGINT      PRIMARY KEY REFERENCES v5_admin_principal (admin_id),
    scope_type  VARCHAR(32) NOT NULL,
    CONSTRAINT ck_v5_admin_data_scope_type CHECK (scope_type IN ('GLOBAL_READ', 'SUBJECT_SET', 'NONE'))
);

CREATE TABLE v5_admin_data_scope_subject (
    admin_id         BIGINT NOT NULL REFERENCES v5_admin_principal (admin_id),
    subject_user_id  BIGINT NOT NULL,
    PRIMARY KEY (admin_id, subject_user_id)
);

-- V33 already copied the then-current catalog onto SUPER_ADMIN. Grant the new code explicitly.
INSERT INTO v5_admin_permission (perm_code, description) VALUES
 ('users.scope.manage', 'Assign admin data scope');

INSERT INTO v5_admin_role_permission (role_code, perm_code) VALUES
 ('SUPER_ADMIN', 'users.scope.manage');

-- Prompt writes. V33 copied the catalog onto SUPER_ADMIN before this code existed.
INSERT INTO v5_admin_permission (perm_code, description) VALUES
 ('model.prompts.write', 'Prompt draft, validate, approve, publish, rollback');

INSERT INTO v5_admin_role_permission (role_code, perm_code) VALUES
 ('SUPER_ADMIN', 'model.prompts.write'),
 ('AI_CONFIG_ADMIN', 'model.prompts.write');

-- One published prompt body per key. Drafts stay out of this index and out of runtime.
CREATE UNIQUE INDEX uq_v5_admin_prompt_published
    ON v5_admin_prompt_version (prompt_key)
    WHERE status = 'PUBLISHED';

-- Policy id@version recorded when a new budget account is opened from a published policy.
-- Existing accounts are not rewritten. This is not a monetary balance.
ALTER TABLE v5_budget_account
    ADD COLUMN policy_ref VARCHAR(160) NULL;

-- P1-01: freeze the execution config on the turn that used it.
-- Historical rows stay valid; null means "no frozen config" and must not be re-resolved.
ALTER TABLE v5_ditto_turn
    ADD COLUMN IF NOT EXISTS execution_config_json JSONB NULL;
ALTER TABLE v5_ditto_turn
    ADD COLUMN IF NOT EXISTS config_digest CHAR(64) NULL;
ALTER TABLE v5_ditto_turn
    DROP CONSTRAINT IF EXISTS ck_v5_ditto_turn_config_digest;
ALTER TABLE v5_ditto_turn
    ADD CONSTRAINT ck_v5_ditto_turn_config_digest
        CHECK (config_digest IS NULL OR config_digest ~ '^[0-9a-f]{64}$');

-- Optional session snapshot. Turns remain the authority for retry.
ALTER TABLE v5_ditto_session
    ADD COLUMN IF NOT EXISTS execution_config_json JSONB NULL;
ALTER TABLE v5_ditto_session
    ADD COLUMN IF NOT EXISTS config_digest CHAR(64) NULL;
ALTER TABLE v5_ditto_session
    DROP CONSTRAINT IF EXISTS ck_v5_ditto_session_config_digest;
ALTER TABLE v5_ditto_session
    ADD CONSTRAINT ck_v5_ditto_session_config_digest
        CHECK (config_digest IS NULL OR config_digest ~ '^[0-9a-f]{64}$');

-- P1-02: immutable provider and model revisions. Identity rows point at current_revision.
ALTER TABLE v5_admin_provider
    ADD COLUMN IF NOT EXISTS current_revision INT NOT NULL DEFAULT 1;
ALTER TABLE v5_admin_model
    ADD COLUMN IF NOT EXISTS current_revision INT NOT NULL DEFAULT 1;

CREATE TABLE IF NOT EXISTS v5_admin_provider_revision (
    provider_id            VARCHAR(64)  NOT NULL REFERENCES v5_admin_provider (provider_id),
    revision               INT          NOT NULL,
    provider_name          VARCHAR(128) NOT NULL,
    protocol_types         JSONB        NOT NULL,
    base_url               TEXT         NOT NULL,
    credential_ref         VARCHAR(128) NOT NULL,
    timeout_ms             INT          NOT NULL,
    enabled                BOOLEAN      NOT NULL,
    region_note            VARCHAR(255) NULL,
    data_processing_note   VARCHAR(512) NULL,
    status                 VARCHAR(16)  NOT NULL,
    digest                 CHAR(64)     NOT NULL,
    created_at             TIMESTAMPTZ  NOT NULL,
    PRIMARY KEY (provider_id, revision),
    CONSTRAINT ck_v5_admin_provider_revision_status CHECK (status IN ('DRAFT', 'PUBLISHED', 'SUPERSEDED'))
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_admin_provider_revision_published
    ON v5_admin_provider_revision (provider_id)
    WHERE status = 'PUBLISHED';

CREATE TABLE IF NOT EXISTS v5_admin_model_revision (
    model_id                   VARCHAR(96) NOT NULL REFERENCES v5_admin_model (model_id),
    revision                   INT         NOT NULL,
    provider_id                VARCHAR(64) NOT NULL,
    model_version              VARCHAR(96) NOT NULL,
    protocol_binding           VARCHAR(64) NOT NULL,
    capability_set             JSONB       NOT NULL,
    context_window             INT         NULL,
    max_output_tokens          INT         NULL,
    reasoning_policy           VARCHAR(64) NULL,
    structured_output_support  BOOLEAN     NOT NULL,
    tool_calling_support       BOOLEAN     NOT NULL,
    stream_support             BOOLEAN     NOT NULL,
    embedding_support          BOOLEAN     NOT NULL,
    price_version_ref          VARCHAR(64) NULL,
    enabled                    BOOLEAN     NOT NULL,
    status                     VARCHAR(16) NOT NULL,
    digest                     CHAR(64)    NOT NULL,
    created_at                 TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (model_id, revision),
    CONSTRAINT ck_v5_admin_model_revision_status CHECK (status IN ('DRAFT', 'PUBLISHED', 'SUPERSEDED'))
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_admin_model_revision_published
    ON v5_admin_model_revision (model_id)
    WHERE status = 'PUBLISHED';

-- Backfill revision 1 from identity rows. Digest is replaced with sha256 when Java next writes the revision.
INSERT INTO v5_admin_provider_revision (
    provider_id, revision, provider_name, protocol_types, base_url, credential_ref, timeout_ms,
    enabled, region_note, data_processing_note, status, digest, created_at)
SELECT p.provider_id, 1, p.provider_name, p.protocol_types, p.base_url, p.credential_ref, p.timeout_ms,
       p.enabled, p.region_note, p.data_processing_note,
       CASE WHEN p.status = 'PUBLISHED' THEN 'PUBLISHED' ELSE 'DRAFT' END,
       md5(p.provider_id || '|rev1|' || p.provider_name || '|' || p.base_url)
           || md5(p.credential_ref || '|' || p.timeout_ms::text || '|' || p.status),
       p.created_at
  FROM v5_admin_provider p
 WHERE NOT EXISTS (
       SELECT 1 FROM v5_admin_provider_revision r
        WHERE r.provider_id = p.provider_id AND r.revision = 1);

INSERT INTO v5_admin_model_revision (
    model_id, revision, provider_id, model_version, protocol_binding, capability_set,
    context_window, max_output_tokens, reasoning_policy,
    structured_output_support, tool_calling_support, stream_support, embedding_support,
    price_version_ref, enabled, status, digest, created_at)
SELECT m.model_id, 1, m.provider_id, m.model_version, m.protocol_binding, m.capability_set,
       m.context_window, m.max_output_tokens, m.reasoning_policy,
       m.structured_output_support, m.tool_calling_support, m.stream_support, m.embedding_support,
       m.price_version_ref, m.enabled,
       CASE WHEN m.status = 'PUBLISHED' THEN 'PUBLISHED' ELSE 'DRAFT' END,
       md5(m.model_id || '|rev1|' || m.model_version || '|' || m.protocol_binding)
           || md5(m.provider_id || '|' || m.status),
       m.created_at
  FROM v5_admin_model m
 WHERE NOT EXISTS (
       SELECT 1 FROM v5_admin_model_revision r
        WHERE r.model_id = m.model_id AND r.revision = 1);

-- Published route content is immutable. SUPERSEDED keeps history without holding the one-published slot.
ALTER TABLE v5_admin_model_route DROP CONSTRAINT IF EXISTS ck_v5_admin_route_status;
ALTER TABLE v5_admin_model_route
    ADD CONSTRAINT ck_v5_admin_route_status
        CHECK (status IN ('DRAFT', 'PUBLISHED', 'DISABLED', 'SUPERSEDED'));

-- Serializes publish/rollback per task_type. The partial unique index remains the published-slot guard.
CREATE TABLE IF NOT EXISTS v5_admin_route_task_lock (
    task_type VARCHAR(64) PRIMARY KEY
);

INSERT INTO v5_admin_route_task_lock (task_type)
SELECT DISTINCT task_type FROM v5_admin_model_route
ON CONFLICT DO NOTHING;
