-- V5 Admin config center + budget policy registry.

CREATE TABLE v5_admin_config_item (
    config_key       VARCHAR(128) PRIMARY KEY,
    value_type       VARCHAR(32)  NOT NULL,
    schema_id        VARCHAR(96)  NULL,
    current_version  INT          NULL,
    description      VARCHAR(255) NULL
);

CREATE TABLE v5_admin_config_version (
    config_key      VARCHAR(128) NOT NULL REFERENCES v5_admin_config_item (config_key),
    version         INT          NOT NULL,
    payload         JSONB        NOT NULL,
    status          VARCHAR(16)  NOT NULL,
    digest          CHAR(64)     NOT NULL,
    change_reason   VARCHAR(512) NULL,
    created_by      BIGINT       NULL,
    created_at      TIMESTAMPTZ  NOT NULL,
    PRIMARY KEY (config_key, version),
    CONSTRAINT ck_v5_admin_config_version_status CHECK (status IN (
        'DRAFT', 'VALIDATED', 'APPROVED', 'PUBLISHED', 'SUPERSEDED'
    ))
);

CREATE TABLE v5_admin_config_release (
    release_id           VARCHAR(64)  PRIMARY KEY,
    config_key           VARCHAR(128) NOT NULL REFERENCES v5_admin_config_item (config_key),
    version              INT          NOT NULL,
    previous_version     INT          NULL,
    expected_version     INT          NULL,
    idempotency_key      VARCHAR(128) NULL,
    published_by         BIGINT       NULL,
    published_at         TIMESTAMPTZ  NOT NULL,
    change_reason        VARCHAR(512) NULL,
    result               VARCHAR(32)  NOT NULL,
    rollback_of_version  INT          NULL,
    CONSTRAINT uq_v5_admin_config_release_key_ver UNIQUE (config_key, version)
);

CREATE TABLE v5_admin_budget_policy (
    policy_id      VARCHAR(64)  NOT NULL,
    version        INT          NOT NULL,
    payload        JSONB        NOT NULL,
    status         VARCHAR(16)  NOT NULL,
    digest         CHAR(64)     NOT NULL,
    change_reason  VARCHAR(512) NULL,
    created_by     BIGINT       NULL,
    created_at     TIMESTAMPTZ  NOT NULL,
    updated_at     TIMESTAMPTZ  NOT NULL,
    PRIMARY KEY (policy_id, version),
    CONSTRAINT ck_v5_admin_budget_policy_status CHECK (status IN (
        'DRAFT', 'VALIDATED', 'APPROVED', 'PUBLISHED', 'SUPERSEDED', 'DISABLED'
    ))
);

CREATE UNIQUE INDEX uq_v5_admin_budget_policy_published
    ON v5_admin_budget_policy (policy_id)
    WHERE status = 'PUBLISHED';

-- Seed config keys (no published current until admin publishes)
INSERT INTO v5_admin_config_item (config_key, value_type, schema_id, current_version, description) VALUES
 ('ditto.message.max_turns', 'INTEGER', 'ditto-runtime-int', NULL, 'Session turn cap'),
 ('ditto.message.max_tool_calls', 'INTEGER', 'ditto-runtime-int', NULL, 'Per-turn tool call cap'),
 ('ditto.message.new_sessions_allowed', 'BOOLEAN', 'ditto-runtime-bool', NULL, 'Whether new ditto sessions may open'),
 ('ditto.message.execution_mode_policy', 'OBJECT', 'ditto-runtime-mode', NULL, 'Allowed execution modes policy');
