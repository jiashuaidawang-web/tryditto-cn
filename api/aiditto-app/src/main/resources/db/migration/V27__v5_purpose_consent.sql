-- V27: purpose-specific consent (R10-M1).
-- MATCH authority stays in matching_consent (V13). This migration does not dual-write MATCH.
-- PERSONAL_LEARNING / GLOBAL_MODEL_TRAINING / MODEL_PROCESSING use current projection + append-only receipts.
-- DEV/TEST policies are explicitly marked; not formal legal compliance.

CREATE TABLE v5_consent_policy (
  purpose            VARCHAR(32)  NOT NULL,
  policy_version     VARCHAR(64)  NOT NULL,
  statement_text     TEXT         NOT NULL,
  statement_digest   CHAR(64)     NOT NULL,
  allowed_scopes     JSONB        NOT NULL,
  marked_dev         BOOLEAN      NOT NULL DEFAULT TRUE,
  active             BOOLEAN      NOT NULL DEFAULT TRUE,
  recorded_at        TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (purpose, policy_version),
  CONSTRAINT ck_v5_consent_policy_purpose CHECK (purpose IN (
    'PERSONAL_LEARNING', 'GLOBAL_MODEL_TRAINING', 'MODEL_PROCESSING'))
);

CREATE TABLE v5_purpose_consent (
  user_id            BIGINT       NOT NULL,
  purpose            VARCHAR(32)  NOT NULL,
  status             VARCHAR(16)  NOT NULL,
  consent_version    INTEGER      NOT NULL,
  policy_version     VARCHAR(64)  NULL,
  statement_digest   CHAR(64)     NULL,
  allowed_scopes     JSONB        NOT NULL DEFAULT CAST('[]' AS JSONB),
  current_receipt_id VARCHAR(64)  NULL,
  receipt_digest     CHAR(64)     NULL,
  granted_at         TIMESTAMP(3) NULL,
  revoked_at         TIMESTAMP(3) NULL,
  expires_at         TIMESTAMP(3) NULL,
  updated_at         TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (user_id, purpose),
  CONSTRAINT ck_v5_purpose_consent_purpose CHECK (purpose IN (
    'PERSONAL_LEARNING', 'GLOBAL_MODEL_TRAINING', 'MODEL_PROCESSING')),
  CONSTRAINT ck_v5_purpose_consent_status CHECK (status IN ('UNKNOWN', 'GRANTED', 'REVOKED')),
  CONSTRAINT ck_v5_purpose_consent_version CHECK (consent_version >= 0)
);

CREATE INDEX idx_v5_purpose_consent_purpose_status
  ON v5_purpose_consent (purpose, status);

-- Append-only history. Rows are never updated after insert (except no such path exists).
CREATE TABLE v5_consent_receipt (
  receipt_id         VARCHAR(64)  NOT NULL,
  user_id            BIGINT       NOT NULL,
  purpose            VARCHAR(32)  NOT NULL,
  status             VARCHAR(16)  NOT NULL,
  consent_version    INTEGER      NOT NULL,
  policy_version     VARCHAR(64)  NOT NULL,
  statement_digest   CHAR(64)     NOT NULL,
  allowed_scopes     JSONB        NOT NULL,
  "source"           VARCHAR(32)  NOT NULL,
  issued_at          TIMESTAMP(3) NOT NULL,
  effective_at       TIMESTAMP(3) NOT NULL,
  expires_at         TIMESTAMP(3) NULL,
  revoked_at         TIMESTAMP(3) NULL,
  recorded_at        TIMESTAMP(3) NOT NULL,
  receipt_digest     CHAR(64)     NOT NULL,
  idempotency_key    VARCHAR(128) NULL,
  PRIMARY KEY (receipt_id),
  CONSTRAINT ck_v5_consent_receipt_purpose CHECK (purpose IN (
    'PERSONAL_LEARNING', 'GLOBAL_MODEL_TRAINING', 'MODEL_PROCESSING')),
  CONSTRAINT ck_v5_consent_receipt_status CHECK (status IN ('GRANTED', 'REVOKED', 'EXPIRED')),
  CONSTRAINT ck_v5_consent_receipt_version CHECK (consent_version >= 1),
  CONSTRAINT ck_v5_consent_receipt_source CHECK ("source" IN (
    'USER', 'ACCOUNT_ERASURE', 'SYSTEM'))
);

CREATE INDEX idx_v5_consent_receipt_user_purpose
  ON v5_consent_receipt (user_id, purpose, consent_version DESC);

CREATE UNIQUE INDEX uq_v5_consent_receipt_digest
  ON v5_consent_receipt (receipt_digest);

-- Idempotency scoped by subject + purpose + key (R09-14).
CREATE TABLE v5_consent_idempotency (
  user_id            BIGINT       NOT NULL,
  purpose            VARCHAR(32)  NOT NULL,
  idempotency_key    VARCHAR(128) NOT NULL,
  request_digest     CHAR(64)     NOT NULL,
  receipt_id         VARCHAR(64)  NOT NULL,
  recorded_at        TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (user_id, purpose, idempotency_key),
  CONSTRAINT ck_v5_consent_idem_purpose CHECK (purpose IN (
    'PERSONAL_LEARNING', 'GLOBAL_MODEL_TRAINING', 'MODEL_PROCESSING')),
  CONSTRAINT fk_v5_consent_idem_receipt FOREIGN KEY (receipt_id)
    REFERENCES v5_consent_receipt (receipt_id)
);

-- DEV/TEST policies (explicitly marked). Statement digests are SHA-256 hex of UTF-8 statement_text.
INSERT INTO v5_consent_policy
  (purpose, policy_version, statement_text, statement_digest, allowed_scopes, marked_dev, active, recorded_at)
VALUES
(
  'PERSONAL_LEARNING',
  'v5-personal-learning-dev-v1',
  'DEV/TEST ONLY. I allow Ditto to use my own profile features, my own feedback, and my own learning events to improve recommendations for me personally. This is not global model training and is not matching permission. Marked for engineering isolation; not a formal legal compliance certification.',
  '099329c8e3467e7fb2192567aa3207438c154c9b4755b38145194b7b83ad4a9c',
  CAST('["own_profile_features","own_feedback","own_learning_events"]' AS JSONB),
  TRUE, TRUE, TIMESTAMP '2026-03-02 00:00:00'
),
(
  'GLOBAL_MODEL_TRAINING',
  'v5-global-model-training-dev-v1',
  'DEV/TEST ONLY. I allow my own decision features, own exposure records, and own feedback to be considered for future global model training datasets under separate rebuild rules. Matching permission and personal learning are separate. Marked for engineering isolation; not a formal legal compliance certification. Formal training remains disabled.',
  '0f0fa40e0e42b57e987874e3c5a1c4342b231be50d64c85f01863e6f7cc9aba6',
  CAST('["own_decision_features","own_exposure","own_feedback"]' AS JSONB),
  TRUE, TRUE, TIMESTAMP '2026-03-02 00:00:00'
),
(
  'MODEL_PROCESSING',
  'v5-model-processing-dev-v1',
  'DEV/TEST ONLY. I allow processing of my own profile text and questionnaire answers by model pipelines for product features. This does not grant matching, personal learning, global training, or external model-export of prompts. Marked for engineering isolation; not a formal legal compliance certification.',
  '20fc9f6c59bf0432e72ae34722bf2a2150328d1202db4836535dae4415900907',
  CAST('["own_profile_text","own_questionnaire"]' AS JSONB),
  TRUE, TRUE, TIMESTAMP '2026-03-02 00:00:00'
);
