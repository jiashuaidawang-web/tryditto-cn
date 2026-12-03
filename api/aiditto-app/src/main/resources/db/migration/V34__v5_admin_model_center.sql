-- V5 Admin model center: providers, models, routes, prompts, output schemas.

CREATE TABLE v5_admin_provider (
    provider_id            VARCHAR(64)  PRIMARY KEY,
    provider_name          VARCHAR(128) NOT NULL,
    protocol_types         JSONB        NOT NULL DEFAULT '[]'::jsonb,
    base_url               TEXT         NOT NULL,
    credential_ref         VARCHAR(128) NOT NULL,
    timeout_ms             INT          NOT NULL DEFAULT 30000,
    enabled                BOOLEAN      NOT NULL DEFAULT FALSE,
    config_version         INT          NOT NULL DEFAULT 1,
    region_note            VARCHAR(255) NULL,
    data_processing_note   VARCHAR(512) NULL,
    status                 VARCHAR(16)  NOT NULL DEFAULT 'DRAFT',
    created_at             TIMESTAMPTZ  NOT NULL,
    updated_at             TIMESTAMPTZ  NOT NULL,
    CONSTRAINT ck_v5_admin_provider_status CHECK (status IN ('DRAFT', 'PUBLISHED', 'DISABLED')),
    CONSTRAINT ck_v5_admin_provider_cred CHECK (
        credential_ref LIKE 'DITTO_%'
        AND credential_ref IN ('DITTO_LONGCAT_API_KEY')
    )
);

CREATE TABLE v5_admin_model (
    model_id                   VARCHAR(96)  PRIMARY KEY,
    provider_id                VARCHAR(64)  NOT NULL REFERENCES v5_admin_provider (provider_id),
    model_version              VARCHAR(96)  NOT NULL,
    protocol_binding           VARCHAR(64)  NOT NULL,
    capability_set             JSONB        NOT NULL DEFAULT '{}'::jsonb,
    context_window             INT          NULL,
    max_output_tokens          INT          NULL,
    reasoning_policy           VARCHAR(64)  NULL,
    structured_output_support  BOOLEAN      NOT NULL DEFAULT FALSE,
    tool_calling_support       BOOLEAN      NOT NULL DEFAULT FALSE,
    stream_support             BOOLEAN      NOT NULL DEFAULT FALSE,
    embedding_support          BOOLEAN      NOT NULL DEFAULT FALSE,
    price_version_ref          VARCHAR(64)  NULL,
    enabled                    BOOLEAN      NOT NULL DEFAULT FALSE,
    config_version             INT          NOT NULL DEFAULT 1,
    status                     VARCHAR(16)  NOT NULL DEFAULT 'DRAFT',
    created_at                 TIMESTAMPTZ  NOT NULL,
    updated_at                 TIMESTAMPTZ  NOT NULL,
    CONSTRAINT ck_v5_admin_model_status CHECK (status IN ('DRAFT', 'PUBLISHED', 'DISABLED'))
);

CREATE TABLE v5_admin_model_capability (
    model_id    VARCHAR(96)  NOT NULL REFERENCES v5_admin_model (model_id),
    protocol    VARCHAR(64)  NOT NULL,
    capability  VARCHAR(64)  NOT NULL,
    status      VARCHAR(32)  NOT NULL,
    note        VARCHAR(512) NULL,
    PRIMARY KEY (model_id, protocol, capability),
    CONSTRAINT ck_v5_admin_model_cap_status CHECK (status IN (
        'PROVIDER_DECLARED', 'TEST_VERIFIED_SYNTHETIC', 'LIVE_VERIFIED', 'NOT_VERIFIED', 'NOT_SUPPORTED', 'NOT_IMPLEMENTED'
    ))
);

CREATE TABLE v5_admin_model_route (
    route_id                 VARCHAR(96)  PRIMARY KEY,
    task_type                VARCHAR(64)  NOT NULL,
    provider_version         VARCHAR(64)  NULL,
    model_version            VARCHAR(96)  NULL,
    protocol                 VARCHAR(64)  NULL,
    prompt_version           VARCHAR(96)  NULL,
    output_schema_version    VARCHAR(96)  NULL,
    budget_policy_version    VARCHAR(64)  NULL,
    allowed_execution_modes  JSONB        NOT NULL DEFAULT '["DETERMINISTIC","OFFLINE_STUB"]'::jsonb,
    timeout_ms               INT          NOT NULL DEFAULT 30000,
    retry_policy             JSONB        NOT NULL DEFAULT '{}'::jsonb,
    version                  INT          NOT NULL DEFAULT 1,
    status                   VARCHAR(16)  NOT NULL DEFAULT 'DRAFT',
    created_at               TIMESTAMPTZ  NOT NULL,
    updated_at               TIMESTAMPTZ  NOT NULL,
    CONSTRAINT ck_v5_admin_route_status CHECK (status IN ('DRAFT', 'PUBLISHED', 'DISABLED'))
);

-- At most one PUBLISHED current row per task_type
CREATE UNIQUE INDEX uq_v5_admin_route_published_task
    ON v5_admin_model_route (task_type)
    WHERE status = 'PUBLISHED';

CREATE TABLE v5_admin_prompt_version (
    prompt_key     VARCHAR(96)  NOT NULL,
    version        VARCHAR(96)  NOT NULL,
    task_type      VARCHAR(64)  NOT NULL,
    schema_id      VARCHAR(96)  NULL,
    body_digest    CHAR(64)     NOT NULL,
    body_text      TEXT         NULL,
    status         VARCHAR(16)  NOT NULL DEFAULT 'DRAFT',
    created_at     TIMESTAMPTZ  NOT NULL,
    updated_at     TIMESTAMPTZ  NOT NULL,
    PRIMARY KEY (prompt_key, version),
    CONSTRAINT ck_v5_admin_prompt_status CHECK (status IN (
        'DRAFT', 'VALIDATED', 'APPROVED', 'PUBLISHED', 'SUPERSEDED'
    ))
);

CREATE TABLE v5_admin_output_schema (
    schema_id           VARCHAR(96)  NOT NULL,
    version             VARCHAR(96)  NOT NULL,
    digest              CHAR(64)     NOT NULL,
    summary             VARCHAR(512) NOT NULL,
    task_binding        VARCHAR(64)  NULL,
    semantic_accuracy   VARCHAR(32)  NOT NULL DEFAULT 'UNRESOLVED',
    created_at          TIMESTAMPTZ  NOT NULL,
    PRIMARY KEY (schema_id, version),
    CONSTRAINT ck_v5_admin_schema_accuracy CHECK (semantic_accuracy = 'UNRESOLVED')
);

CREATE TABLE v5_admin_connect_test (
    test_id        BIGSERIAL PRIMARY KEY,
    provider_id    VARCHAR(64)  NOT NULL REFERENCES v5_admin_provider (provider_id),
    result_code    VARCHAR(64)  NOT NULL,
    transport      VARCHAR(64)  NOT NULL,
    detail_json    JSONB        NULL,
    recorded_at    TIMESTAMPTZ  NOT NULL,
    recorded_by    BIGINT       NULL
);

-- Seed LongCat provider as DRAFT (not live)
INSERT INTO v5_admin_provider (
    provider_id, provider_name, protocol_types, base_url, credential_ref, timeout_ms,
    enabled, config_version, region_note, data_processing_note, status, created_at, updated_at)
VALUES (
    'longcat',
    'LongCat',
    '["OPENAI_CHAT_COMPLETIONS"]'::jsonb,
    'https://api.longcat.chat/openai/v1',
    'DITTO_LONGCAT_API_KEY',
    30000,
    FALSE,
    1,
    'CN-compatible endpoint metadata only',
    'Credential ref only; raw key never stored',
    'DRAFT',
    NOW(),
    NOW()
);

INSERT INTO v5_admin_model (
    model_id, provider_id, model_version, protocol_binding, capability_set,
    context_window, max_output_tokens, reasoning_policy,
    structured_output_support, tool_calling_support, stream_support, embedding_support,
    price_version_ref, enabled, config_version, status, created_at, updated_at)
VALUES (
    'longcat-2.5',
    'longcat',
    'LongCat-2.5',
    'OPENAI_CHAT_COMPLETIONS',
    '{"chat":"PROVIDER_DECLARED","structured_output":"NOT_VERIFIED","tool_calling":"NOT_VERIFIED"}'::jsonb,
    NULL,
    NULL,
    NULL,
    FALSE,
    FALSE,
    FALSE,
    FALSE,
    NULL,
    FALSE,
    1,
    'DRAFT',
    NOW(),
    NOW()
);

INSERT INTO v5_admin_model_capability (model_id, protocol, capability, status, note) VALUES
 ('longcat-2.5', 'OPENAI_CHAT_COMPLETIONS', 'chat', 'PROVIDER_DECLARED', 'Vendor declared; not live-verified'),
 ('longcat-2.5', 'OPENAI_CHAT_COMPLETIONS', 'structured_output', 'NOT_VERIFIED', NULL),
 ('longcat-2.5', 'OPENAI_CHAT_COMPLETIONS', 'tool_calling', 'NOT_VERIFIED', NULL),
 ('longcat-2.5', 'OPENAI_RESPONSES', 'chat', 'NOT_IMPLEMENTED', 'Protocol not implemented in ADMIN-01'),
 ('longcat-2.5', 'ANTHROPIC_MESSAGES', 'chat', 'NOT_IMPLEMENTED', 'Protocol not implemented in ADMIN-01');

INSERT INTO v5_admin_model_route (
    route_id, task_type, provider_version, model_version, protocol, prompt_version,
    output_schema_version, budget_policy_version, allowed_execution_modes, timeout_ms,
    retry_policy, version, status, created_at, updated_at)
VALUES (
    'route_ditto_chat_draft',
    'ditto.chat',
    'longcat',
    'LongCat-2.5',
    'OPENAI_CHAT_COMPLETIONS',
    'ditto-chat-prompt-1',
    'ditto-output-1',
    NULL,
    '["DETERMINISTIC","OFFLINE_STUB"]'::jsonb,
    30000,
    '{}'::jsonb,
    1,
    'DRAFT',
    NOW(),
    NOW()
);

INSERT INTO v5_admin_prompt_version (
    prompt_key, version, task_type, schema_id, body_digest, body_text, status, created_at, updated_at)
VALUES (
    'ditto.chat',
    'ditto-chat-prompt-1',
    'ditto.chat',
    'ditto-output-1',
    '0000000000000000000000000000000000000000000000000000000000000000',
    NULL,
    'PUBLISHED',
    NOW(),
    NOW()
);

INSERT INTO v5_admin_output_schema (
    schema_id, version, digest, summary, task_binding, semantic_accuracy, created_at)
VALUES (
    'ditto-output-1',
    'ditto-output-1',
    '0000000000000000000000000000000000000000000000000000000000000001',
    'Structural DittoOutputContract mirror; semantic accuracy UNRESOLVED',
    'ditto.chat',
    'UNRESOLVED',
    NOW()
);
