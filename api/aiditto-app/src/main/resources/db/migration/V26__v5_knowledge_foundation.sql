-- V26: V5 knowledge foundation (draft). Authority lives in PostgreSQL.
-- Consumers are empty in M01. Vectors must never be the sole source of confirmed facts.
-- Unconfirmed claims are not trusted matching input.

CREATE TABLE v5_evidence (
  evidence_id        BIGINT       NOT NULL,
  user_id            BIGINT       NOT NULL,
  source_type        VARCHAR(32)  NOT NULL,
  purpose            VARCHAR(64)  NOT NULL,
  question_id        VARCHAR(64)  NULL,
  content_digest     CHAR(64)     NOT NULL,
  captured_at        TIMESTAMP(3) NOT NULL,
  revoked_at         TIMESTAMP(3) NULL,
  created_at         TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (evidence_id),
  CONSTRAINT ck_v5_evidence_digest CHECK (content_digest ~ '^[0-9a-f]{64}$')
);

CREATE INDEX idx_v5_evidence_user ON v5_evidence (user_id, captured_at DESC);

CREATE TABLE v5_claim (
  claim_id              BIGINT       NOT NULL,
  user_id               BIGINT       NOT NULL,
  dimension             VARCHAR(32)  NOT NULL,
  subject               VARCHAR(128) NOT NULL,
  predicate             VARCHAR(128) NOT NULL,
  object_text           TEXT         NOT NULL,
  polarity              VARCHAR(16)  NOT NULL,
  epistemic_state       VARCHAR(16)  NOT NULL,
  confirmation_state    VARCHAR(16)  NOT NULL,
  lifecycle_state       VARCHAR(16)  NOT NULL,
  evidence_ids          JSONB        NOT NULL,
  revision              INTEGER      NOT NULL,
  policy_version        VARCHAR(32)  NOT NULL,
  valid_from            TIMESTAMP(3) NULL,
  valid_until           TIMESTAMP(3) NULL,
  created_at            TIMESTAMP(3) NOT NULL,
  updated_at            TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (claim_id),
  CONSTRAINT ck_v5_claim_revision CHECK (revision >= 1),
  CONSTRAINT ck_v5_claim_epistemic CHECK (epistemic_state IN ('OBSERVED', 'INFERRED', 'UNKNOWN', 'CONFLICTED')),
  CONSTRAINT ck_v5_claim_confirm CHECK (confirmation_state IN ('UNCONFIRMED', 'USER_CONFIRMED', 'USER_REJECTED')),
  CONSTRAINT ck_v5_claim_lifecycle CHECK (lifecycle_state IN ('ACTIVE', 'SUPERSEDED', 'REVOKED', 'EXPIRED'))
);

CREATE INDEX idx_v5_claim_user_dim ON v5_claim (user_id, dimension, lifecycle_state);

CREATE TABLE v5_knowledge_snapshot (
  snapshot_id        BIGINT       NOT NULL,
  user_id            BIGINT       NOT NULL,
  revision           INTEGER      NOT NULL,
  purpose            VARCHAR(64)  NOT NULL,
  claim_ids          JSONB        NOT NULL,
  consent_version    INTEGER      NOT NULL,
  content_digest     CHAR(64)     NOT NULL,
  created_at         TIMESTAMP(3) NOT NULL,
  superseded_at      TIMESTAMP(3) NULL,
  PRIMARY KEY (snapshot_id),
  CONSTRAINT ck_v5_snapshot_revision CHECK (revision >= 1),
  CONSTRAINT ck_v5_snapshot_consent CHECK (consent_version >= 0),
  CONSTRAINT ck_v5_snapshot_digest CHECK (content_digest ~ '^[0-9a-f]{64}$')
);

CREATE UNIQUE INDEX uq_v5_snapshot_user_revision ON v5_knowledge_snapshot (user_id, revision);
CREATE INDEX idx_v5_snapshot_user_live ON v5_knowledge_snapshot (user_id, created_at DESC)
  WHERE superseded_at IS NULL;
