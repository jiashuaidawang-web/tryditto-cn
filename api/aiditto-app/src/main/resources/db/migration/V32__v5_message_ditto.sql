-- R10-M3 Message Ditto: sessions, messages, turns, tool audit, and the budget ledger.
-- Does not replace v5_claim / v5_evidence. Does not store prompt text or provider secrets.
-- Dev/test budget rows are inserted by the application under an explicit version and reason.
-- They are not a production price policy.

CREATE TABLE v5_ditto_session (
  session_id           VARCHAR(64)  NOT NULL,
  owner_user_id        BIGINT       NOT NULL,
  purpose              VARCHAR(32)  NOT NULL,
  state                VARCHAR(32)  NOT NULL,
  session_version      INTEGER      NOT NULL,
  created_at           TIMESTAMP(3) NOT NULL,
  updated_at           TIMESTAMP(3) NOT NULL,
  stopped_at           TIMESTAMP(3) NULL,
  expires_at           TIMESTAMP(3) NOT NULL,
  turn_count           INTEGER      NOT NULL,
  max_turns            INTEGER      NOT NULL,
  logical_budget_key   VARCHAR(160) NOT NULL,
  budget_version       INTEGER      NOT NULL,
  current_target       VARCHAR(64)  NULL,
  PRIMARY KEY (session_id),
  CONSTRAINT ck_v5_ditto_session_purpose CHECK (purpose = 'ONBOARDING_EXTEND'),
  CONSTRAINT ck_v5_ditto_session_state CHECK (state IN (
    'OPEN', 'PROCESSING', 'STOPPED', 'COMPLETED', 'BUDGET_EXHAUSTED', 'FAILED_RECOVERABLE')),
  CONSTRAINT ck_v5_ditto_session_version CHECK (session_version >= 1),
  CONSTRAINT ck_v5_ditto_session_turns CHECK (turn_count >= 0 AND max_turns >= 1 AND turn_count <= max_turns + 1)
);

CREATE INDEX idx_v5_ditto_session_owner ON v5_ditto_session (owner_user_id, created_at DESC);

CREATE TABLE v5_ditto_message (
  message_id           BIGINT       NOT NULL,
  session_id           VARCHAR(64)  NOT NULL,
  owner_user_id        BIGINT       NOT NULL,
  role                 VARCHAR(16)  NOT NULL,
  client_message_id    VARCHAR(128) NULL,
  sequence             INTEGER      NOT NULL,
  content              TEXT         NOT NULL,
  content_digest       CHAR(64)     NOT NULL,
  source_type          VARCHAR(32)  NOT NULL,
  occurred_at          TIMESTAMP(3) NOT NULL,
  recorded_at          TIMESTAMP(3) NOT NULL,
  available_at         TIMESTAMP(3) NOT NULL,
  provenance           JSONB        NOT NULL,
  quarantined          BOOLEAN      NOT NULL,
  revoked_at           TIMESTAMP(3) NULL,
  execution_mode       VARCHAR(32)  NULL,
  PRIMARY KEY (message_id),
  CONSTRAINT ck_v5_ditto_message_role CHECK (role IN ('USER', 'ASSISTANT', 'SYSTEM')),
  CONSTRAINT ck_v5_ditto_message_seq CHECK (sequence >= 1),
  CONSTRAINT ck_v5_ditto_message_digest CHECK (content_digest ~ '^[0-9a-f]{64}$'),
  CONSTRAINT fk_v5_ditto_message_session FOREIGN KEY (session_id) REFERENCES v5_ditto_session (session_id)
);

CREATE UNIQUE INDEX uq_v5_ditto_message_seq ON v5_ditto_message (session_id, sequence);
CREATE UNIQUE INDEX uq_v5_ditto_message_client
  ON v5_ditto_message (session_id, client_message_id)
  WHERE client_message_id IS NOT NULL;

CREATE TABLE v5_ditto_turn (
  turn_id              BIGINT       NOT NULL,
  session_id           VARCHAR(64)  NOT NULL,
  owner_user_id        BIGINT       NOT NULL,
  user_message_id      BIGINT       NOT NULL,
  session_version      INTEGER      NOT NULL,
  logical_task_key     CHAR(64)     NOT NULL,
  run_id               VARCHAR(64)  NOT NULL,
  execution_mode       VARCHAR(32)  NOT NULL,
  context_digest       CHAR(64)     NOT NULL,
  context_json         JSONB        NOT NULL,
  prompt_version       VARCHAR(64)  NOT NULL,
  model_version        VARCHAR(64)  NULL,
  state                VARCHAR(32)  NOT NULL,
  started_at           TIMESTAMP(3) NOT NULL,
  completed_at         TIMESTAMP(3) NULL,
  failure_code         VARCHAR(64)  NULL,
  reply_message_id     BIGINT       NULL,
  proposal_ids         JSONB        NOT NULL,
  audit_code           VARCHAR(64)  NULL,
  reservation_id       VARCHAR(64)  NULL,
  tool_calls           JSONB        NOT NULL,
  PRIMARY KEY (turn_id),
  CONSTRAINT ck_v5_ditto_turn_state CHECK (state IN (
    'RUNNING', 'COMMITTED', 'REJECTED_STALE', 'FAILED_RECOVERABLE')),
  CONSTRAINT ck_v5_ditto_turn_mode CHECK (execution_mode IN ('DETERMINISTIC', 'OFFLINE_STUB', 'LIVE')),
  CONSTRAINT ck_v5_ditto_turn_digest CHECK (context_digest ~ '^[0-9a-f]{64}$' AND logical_task_key ~ '^[0-9a-f]{64}$'),
  CONSTRAINT uq_v5_ditto_turn_message UNIQUE (session_id, user_message_id),
  CONSTRAINT fk_v5_ditto_turn_session FOREIGN KEY (session_id) REFERENCES v5_ditto_session (session_id)
);

CREATE TABLE v5_ditto_idempotency (
  user_id              BIGINT       NOT NULL,
  operation            VARCHAR(32)  NOT NULL,
  idempotency_key      VARCHAR(128) NOT NULL,
  request_digest       CHAR(64)     NOT NULL,
  response_json        JSONB        NOT NULL,
  recorded_at          TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (user_id, operation, idempotency_key),
  CONSTRAINT ck_v5_ditto_idem_digest CHECK (request_digest ~ '^[0-9a-f]{64}$')
);

CREATE TABLE v5_ditto_skip (
  user_id              BIGINT       NOT NULL,
  question_id          VARCHAR(64)  NOT NULL,
  reason               VARCHAR(32)  NOT NULL,
  created_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (user_id, question_id)
);

CREATE TABLE v5_ditto_tool_audit (
  audit_id             BIGINT       NOT NULL,
  turn_id              BIGINT       NOT NULL,
  owner_user_id        BIGINT       NOT NULL,
  tool_name            VARCHAR(64)  NOT NULL,
  outcome              VARCHAR(16)  NOT NULL,
  reason_code          VARCHAR(64)  NOT NULL,
  recorded_at          TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (audit_id),
  CONSTRAINT ck_v5_ditto_tool_outcome CHECK (outcome IN ('ALLOWED', 'REJECTED'))
);

CREATE TABLE v5_budget_account (
  budget_key           VARCHAR(160) NOT NULL,
  budget_version       INTEGER      NOT NULL,
  limit_tokens         BIGINT       NOT NULL,
  consumed_tokens      BIGINT       NOT NULL,
  reserved_tokens      BIGINT       NOT NULL,
  unknown_tokens       BIGINT       NOT NULL,
  blocked              BOOLEAN      NOT NULL,
  currency             CHAR(3)      NOT NULL,
  revision_reason      VARCHAR(160) NOT NULL,
  updated_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (budget_key),
  CONSTRAINT ck_v5_budget_account_nonneg CHECK (
    budget_version >= 1 AND limit_tokens >= 0
    AND consumed_tokens >= 0 AND reserved_tokens >= 0 AND unknown_tokens >= 0)
);

CREATE TABLE v5_logical_task_budget (
  logical_task_key     CHAR(64)     NOT NULL,
  parent_budget_key    VARCHAR(160) NOT NULL,
  task_type            VARCHAR(64)  NOT NULL,
  subject_user_id      BIGINT       NOT NULL,
  purpose              VARCHAR(32)  NOT NULL,
  input_digest         CHAR(64)     NOT NULL,
  prompt_version       VARCHAR(64)  NOT NULL,
  routing_policy_version VARCHAR(64) NOT NULL,
  consumed_tokens      BIGINT       NOT NULL,
  created_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (logical_task_key),
  CONSTRAINT ck_v5_logical_task_digest CHECK (logical_task_key ~ '^[0-9a-f]{64}$' AND input_digest ~ '^[0-9a-f]{64}$'),
  CONSTRAINT fk_v5_logical_task_parent FOREIGN KEY (parent_budget_key) REFERENCES v5_budget_account (budget_key)
);

CREATE TABLE v5_budget_reservation (
  reservation_id       VARCHAR(64)  NOT NULL,
  logical_task_key     CHAR(64)     NOT NULL,
  parent_budget_key    VARCHAR(160) NOT NULL,
  budget_version       INTEGER      NOT NULL,
  run_id               VARCHAR(64)  NOT NULL,
  attempt_no           INTEGER      NOT NULL,
  state                VARCHAR(32)  NOT NULL,
  reserved_tokens      BIGINT       NOT NULL,
  actual_input_tokens  BIGINT       NULL,
  actual_output_tokens BIGINT       NULL,
  reasoning_tokens     BIGINT       NULL,
  cached_tokens        BIGINT       NULL,
  cost_micros          BIGINT       NULL,
  currency             CHAR(3)      NOT NULL,
  price_status         VARCHAR(32)  NOT NULL,
  usage_evidence       VARCHAR(32)  NOT NULL,
  provider_id          VARCHAR(64)  NOT NULL,
  model_version        VARCHAR(64)  NOT NULL,
  prompt_version       VARCHAR(64)  NOT NULL,
  route_key            VARCHAR(64)  NOT NULL,
  latency_ms           BIGINT       NULL,
  result_code          VARCHAR(64)  NULL,
  overrun_tokens       BIGINT       NOT NULL,
  recorded_at          TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (reservation_id),
  CONSTRAINT ck_v5_reservation_state CHECK (state IN (
    'RESERVED', 'DISPATCHED', 'SETTLED', 'FAILED', 'UNKNOWN_CHARGE', 'CANCELED_BEFORE_SEND')),
  CONSTRAINT ck_v5_reservation_price CHECK (price_status IN ('UNAVAILABLE', 'KNOWN', 'UNKNOWN_CHARGE')),
  CONSTRAINT ck_v5_reservation_usage CHECK (usage_evidence IN (
    'SYNTHETIC_USAGE', 'PROVIDER_REPORTED', 'UNKNOWN')),
  CONSTRAINT ck_v5_reservation_tokens CHECK (reserved_tokens >= 0 AND overrun_tokens >= 0 AND attempt_no >= 1),
  CONSTRAINT ck_v5_reservation_cost CHECK (cost_micros IS NULL OR cost_micros > 0),
  CONSTRAINT ck_v5_reservation_known CHECK (price_status <> 'KNOWN' OR cost_micros > 0),
  CONSTRAINT fk_v5_reservation_task FOREIGN KEY (logical_task_key) REFERENCES v5_logical_task_budget (logical_task_key)
);

CREATE UNIQUE INDEX uq_v5_budget_open_task
  ON v5_budget_reservation (logical_task_key)
  WHERE state IN ('RESERVED', 'DISPATCHED');

CREATE TABLE v5_model_invocation (
  invocation_id        VARCHAR(64)  NOT NULL,
  reservation_id       VARCHAR(64)  NOT NULL,
  logical_task_key     CHAR(64)     NOT NULL,
  attempt_no           INTEGER      NOT NULL,
  provider_id          VARCHAR(64)  NOT NULL,
  route_key            VARCHAR(64)  NOT NULL,
  synthetic            BOOLEAN      NOT NULL,
  recorded_at          TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (invocation_id),
  CONSTRAINT uq_v5_invocation_attempt UNIQUE (reservation_id, attempt_no)
);

CREATE TABLE v5_cost_ledger (
  ledger_id            VARCHAR(64)  NOT NULL,
  reservation_id       VARCHAR(64)  NOT NULL,
  logical_task_key     CHAR(64)     NOT NULL,
  cost_micros          BIGINT       NULL,
  currency             CHAR(3)      NOT NULL,
  price_status         VARCHAR(32)  NOT NULL,
  usage_evidence       VARCHAR(32)  NOT NULL,
  recorded_at          TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (ledger_id),
  CONSTRAINT uq_v5_cost_reservation UNIQUE (reservation_id),
  CONSTRAINT ck_v5_cost_price CHECK (price_status IN ('UNAVAILABLE', 'KNOWN', 'UNKNOWN_CHARGE')),
  CONSTRAINT ck_v5_cost_not_fake_free CHECK (price_status <> 'KNOWN' OR (cost_micros IS NOT NULL AND cost_micros > 0))
);
