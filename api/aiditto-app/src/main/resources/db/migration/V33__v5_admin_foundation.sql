-- V5 Admin control plane: identity, RBAC, sessions, audit, idempotency.
-- Does not alter V1–V32 tables.

CREATE TABLE v5_admin_principal (
    admin_id       BIGSERIAL PRIMARY KEY,
    username       VARCHAR(64)  NOT NULL,
    display_name   VARCHAR(128) NOT NULL,
    status         VARCHAR(16)  NOT NULL,
    created_at     TIMESTAMPTZ  NOT NULL,
    updated_at     TIMESTAMPTZ  NOT NULL,
    disabled_at    TIMESTAMPTZ  NULL,
    CONSTRAINT uq_v5_admin_principal_username UNIQUE (username),
    CONSTRAINT ck_v5_admin_principal_status CHECK (status IN ('ACTIVE', 'DISABLED'))
);

CREATE TABLE v5_admin_credential (
    admin_id             BIGINT       PRIMARY KEY REFERENCES v5_admin_principal (admin_id),
    password_hash        VARCHAR(255) NOT NULL,
    algorithm            VARCHAR(16)  NOT NULL DEFAULT 'BCRYPT',
    failed_attempts      INT          NOT NULL DEFAULT 0,
    locked_until         TIMESTAMPTZ  NULL,
    password_updated_at  TIMESTAMPTZ  NOT NULL,
    CONSTRAINT ck_v5_admin_credential_algo CHECK (algorithm = 'BCRYPT')
);

CREATE TABLE v5_admin_session (
    session_id     BIGSERIAL PRIMARY KEY,
    admin_id       BIGINT       NOT NULL REFERENCES v5_admin_principal (admin_id),
    token_hash     CHAR(64)     NOT NULL,
    expires_at     TIMESTAMPTZ  NOT NULL,
    revoked_at     TIMESTAMPTZ  NULL,
    created_at     TIMESTAMPTZ  NOT NULL,
    last_seen_at   TIMESTAMPTZ  NOT NULL,
    CONSTRAINT uq_v5_admin_session_token UNIQUE (token_hash)
);

CREATE INDEX idx_v5_admin_session_admin ON v5_admin_session (admin_id);

CREATE TABLE v5_admin_login_attempt (
    id           BIGSERIAL PRIMARY KEY,
    username     VARCHAR(64)  NOT NULL,
    success      BOOLEAN      NOT NULL,
    reason       VARCHAR(64)  NULL,
    ip_hint      VARCHAR(64)  NULL,
    recorded_at  TIMESTAMPTZ  NOT NULL
);

CREATE INDEX idx_v5_admin_login_attempt_user ON v5_admin_login_attempt (username, recorded_at DESC);

CREATE TABLE v5_admin_role (
    role_code     VARCHAR(64)  PRIMARY KEY,
    display_name  VARCHAR(128) NOT NULL,
    catalog_only  BOOLEAN      NOT NULL DEFAULT FALSE
);

CREATE TABLE v5_admin_permission (
    perm_code    VARCHAR(96)  PRIMARY KEY,
    description  VARCHAR(255) NOT NULL
);

CREATE TABLE v5_admin_role_permission (
    role_code  VARCHAR(64) NOT NULL REFERENCES v5_admin_role (role_code),
    perm_code  VARCHAR(96) NOT NULL REFERENCES v5_admin_permission (perm_code),
    PRIMARY KEY (role_code, perm_code)
);

CREATE TABLE v5_admin_principal_role (
    admin_id   BIGINT      NOT NULL REFERENCES v5_admin_principal (admin_id),
    role_code  VARCHAR(64) NOT NULL REFERENCES v5_admin_role (role_code),
    PRIMARY KEY (admin_id, role_code)
);

CREATE TABLE v5_admin_audit_event (
    event_id           BIGSERIAL PRIMARY KEY,
    admin_id           BIGINT       NULL,
    action             VARCHAR(96)  NOT NULL,
    resource_type      VARCHAR(64)  NOT NULL,
    resource_id        VARCHAR(128) NULL,
    request_id         VARCHAR(64)  NULL,
    idempotency_key    VARCHAR(128) NULL,
    previous_version   INT          NULL,
    new_version        INT          NULL,
    change_reason      VARCHAR(512) NULL,
    result             VARCHAR(32)  NOT NULL,
    recorded_at        TIMESTAMPTZ  NOT NULL,
    diff_json          JSONB        NULL
);

CREATE INDEX idx_v5_admin_audit_recorded ON v5_admin_audit_event (recorded_at DESC);
CREATE INDEX idx_v5_admin_audit_actor ON v5_admin_audit_event (admin_id, recorded_at DESC);

CREATE TABLE v5_admin_idempotency (
    admin_id         BIGINT       NOT NULL,
    scope            VARCHAR(96)  NOT NULL,
    idempotency_key  VARCHAR(128) NOT NULL,
    request_digest   CHAR(64)     NOT NULL,
    response_json    TEXT         NOT NULL,
    recorded_at      TIMESTAMPTZ  NOT NULL,
    PRIMARY KEY (admin_id, scope, idempotency_key)
);

-- Permissions
INSERT INTO v5_admin_permission (perm_code, description) VALUES
 ('auth.me', 'Read self'),
 ('iam.admins.read', 'List administrators'),
 ('iam.admins.write', 'Create/disable/assign admin roles'),
 ('iam.roles.read', 'Read role catalog'),
 ('overview.read', 'Overview counters'),
 ('safety.gates.read', 'Safety gates board'),
 ('audit.read', 'Audit events'),
 ('users.read', 'Masked user list'),
 ('model.providers.read', 'Provider registry read'),
 ('model.providers.write', 'Provider registry write'),
 ('model.models.read', 'Model registry read'),
 ('model.models.write', 'Model registry write'),
 ('model.routes.read', 'Model routes read'),
 ('model.routes.write', 'Model routes write'),
 ('model.prompts.read', 'Prompt metadata read'),
 ('model.schemas.read', 'Output schemas read'),
 ('budget.policies.read', 'Budget policies read'),
 ('budget.policies.write', 'Budget policies write'),
 ('budget.accounts.read', 'Budget accounts read'),
 ('budget.accounts.revise_limit', 'Revise budget limit'),
 ('budget.reservations.read', 'Budget reservations read'),
 ('budget.invocations.read', 'Model invocations read'),
 ('budget.cost.read', 'Cost ledger read'),
 ('config.read', 'Config keys and effective view'),
 ('config.write', 'Config drafts and validate'),
 ('config.releases.read', 'Config release history'),
 ('config.releases.write', 'Publish and rollback configs'),
 ('tasks.ditto.read', 'Ditto session/turn/tool summaries');

-- Roles
INSERT INTO v5_admin_role (role_code, display_name, catalog_only) VALUES
 ('SUPER_ADMIN', '超级管理员', FALSE),
 ('AI_CONFIG_ADMIN', 'AI 配置管理员', FALSE),
 ('BUDGET_ADMIN', '预算管理员', FALSE),
 ('READ_ONLY', '只读', FALSE),
 ('SECURITY_AUDITOR', '安全审计', FALSE),
 ('ENGINE_OPERATOR', '引擎值班', TRUE),
 ('USER_OPERATOR', '用户运营', TRUE),
 ('MATCH_OPERATOR', '匹配运营', TRUE),
 ('LEARNING_OPERATOR', '学习运营', TRUE);

-- SUPER_ADMIN: all permissions
INSERT INTO v5_admin_role_permission (role_code, perm_code)
SELECT 'SUPER_ADMIN', perm_code FROM v5_admin_permission;

-- AI_CONFIG_ADMIN
INSERT INTO v5_admin_role_permission (role_code, perm_code) VALUES
 ('AI_CONFIG_ADMIN', 'auth.me'),
 ('AI_CONFIG_ADMIN', 'overview.read'),
 ('AI_CONFIG_ADMIN', 'safety.gates.read'),
 ('AI_CONFIG_ADMIN', 'audit.read'),
 ('AI_CONFIG_ADMIN', 'model.providers.read'),
 ('AI_CONFIG_ADMIN', 'model.providers.write'),
 ('AI_CONFIG_ADMIN', 'model.models.read'),
 ('AI_CONFIG_ADMIN', 'model.models.write'),
 ('AI_CONFIG_ADMIN', 'model.routes.read'),
 ('AI_CONFIG_ADMIN', 'model.routes.write'),
 ('AI_CONFIG_ADMIN', 'model.prompts.read'),
 ('AI_CONFIG_ADMIN', 'model.schemas.read'),
 ('AI_CONFIG_ADMIN', 'budget.policies.read'),
 ('AI_CONFIG_ADMIN', 'budget.accounts.read'),
 ('AI_CONFIG_ADMIN', 'budget.reservations.read'),
 ('AI_CONFIG_ADMIN', 'budget.invocations.read'),
 ('AI_CONFIG_ADMIN', 'budget.cost.read'),
 ('AI_CONFIG_ADMIN', 'config.read'),
 ('AI_CONFIG_ADMIN', 'config.write'),
 ('AI_CONFIG_ADMIN', 'config.releases.read'),
 ('AI_CONFIG_ADMIN', 'config.releases.write'),
 ('AI_CONFIG_ADMIN', 'tasks.ditto.read'),
 ('AI_CONFIG_ADMIN', 'users.read');

-- BUDGET_ADMIN
INSERT INTO v5_admin_role_permission (role_code, perm_code) VALUES
 ('BUDGET_ADMIN', 'auth.me'),
 ('BUDGET_ADMIN', 'overview.read'),
 ('BUDGET_ADMIN', 'safety.gates.read'),
 ('BUDGET_ADMIN', 'audit.read'),
 ('BUDGET_ADMIN', 'model.providers.read'),
 ('BUDGET_ADMIN', 'model.models.read'),
 ('BUDGET_ADMIN', 'model.routes.read'),
 ('BUDGET_ADMIN', 'model.prompts.read'),
 ('BUDGET_ADMIN', 'model.schemas.read'),
 ('BUDGET_ADMIN', 'budget.policies.read'),
 ('BUDGET_ADMIN', 'budget.policies.write'),
 ('BUDGET_ADMIN', 'budget.accounts.read'),
 ('BUDGET_ADMIN', 'budget.accounts.revise_limit'),
 ('BUDGET_ADMIN', 'budget.reservations.read'),
 ('BUDGET_ADMIN', 'budget.invocations.read'),
 ('BUDGET_ADMIN', 'budget.cost.read'),
 ('BUDGET_ADMIN', 'config.read'),
 ('BUDGET_ADMIN', 'config.releases.read'),
 ('BUDGET_ADMIN', 'tasks.ditto.read'),
 ('BUDGET_ADMIN', 'users.read');

-- SECURITY_AUDITOR
INSERT INTO v5_admin_role_permission (role_code, perm_code) VALUES
 ('SECURITY_AUDITOR', 'auth.me'),
 ('SECURITY_AUDITOR', 'iam.roles.read'),
 ('SECURITY_AUDITOR', 'overview.read'),
 ('SECURITY_AUDITOR', 'safety.gates.read'),
 ('SECURITY_AUDITOR', 'audit.read'),
 ('SECURITY_AUDITOR', 'model.providers.read'),
 ('SECURITY_AUDITOR', 'model.models.read'),
 ('SECURITY_AUDITOR', 'model.routes.read'),
 ('SECURITY_AUDITOR', 'model.prompts.read'),
 ('SECURITY_AUDITOR', 'model.schemas.read'),
 ('SECURITY_AUDITOR', 'budget.policies.read'),
 ('SECURITY_AUDITOR', 'budget.accounts.read'),
 ('SECURITY_AUDITOR', 'budget.reservations.read'),
 ('SECURITY_AUDITOR', 'budget.invocations.read'),
 ('SECURITY_AUDITOR', 'budget.cost.read'),
 ('SECURITY_AUDITOR', 'config.read'),
 ('SECURITY_AUDITOR', 'config.releases.read'),
 ('SECURITY_AUDITOR', 'tasks.ditto.read'),
 ('SECURITY_AUDITOR', 'users.read');

-- READ_ONLY
INSERT INTO v5_admin_role_permission (role_code, perm_code) VALUES
 ('READ_ONLY', 'auth.me'),
 ('READ_ONLY', 'overview.read'),
 ('READ_ONLY', 'safety.gates.read'),
 ('READ_ONLY', 'audit.read'),
 ('READ_ONLY', 'model.providers.read'),
 ('READ_ONLY', 'model.models.read'),
 ('READ_ONLY', 'model.routes.read'),
 ('READ_ONLY', 'model.prompts.read'),
 ('READ_ONLY', 'model.schemas.read'),
 ('READ_ONLY', 'budget.policies.read'),
 ('READ_ONLY', 'budget.accounts.read'),
 ('READ_ONLY', 'budget.reservations.read'),
 ('READ_ONLY', 'budget.invocations.read'),
 ('READ_ONLY', 'budget.cost.read'),
 ('READ_ONLY', 'config.read'),
 ('READ_ONLY', 'config.releases.read'),
 ('READ_ONLY', 'tasks.ditto.read'),
 ('READ_ONLY', 'users.read');
