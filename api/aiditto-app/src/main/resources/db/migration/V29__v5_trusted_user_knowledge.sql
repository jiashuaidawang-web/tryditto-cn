-- V29: R10-M2 Trusted User Knowledge
-- Extends V26 foundation. Does not alter V1–V28 files. No research shadow tables.
-- Keep statements Flyway-friendly: no dollar-quote DO blocks.

-- ---------- Evidence ----------
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS source_ref VARCHAR(128);
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS source_revision INTEGER;
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS questionnaire_version VARCHAR(32);
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS occurred_at TIMESTAMP(3);
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS recorded_at TIMESTAMP(3);
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS available_at TIMESTAMP(3);
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS digest_version VARCHAR(32);
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS content_ref TEXT;
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS sensitivity VARCHAR(32);
ALTER TABLE v5_evidence ADD COLUMN IF NOT EXISTS owner_bound BOOLEAN NOT NULL DEFAULT TRUE;

UPDATE v5_evidence
  SET source_ref = COALESCE(source_ref, COALESCE(question_id, 'legacy:' || evidence_id::text)),
      source_revision = COALESCE(source_revision, 1),
      questionnaire_version = COALESCE(questionnaire_version, 'legacy-unknown'),
      occurred_at = COALESCE(occurred_at, captured_at),
      recorded_at = COALESCE(recorded_at, created_at),
      available_at = COALESCE(available_at, created_at),
      digest_version = COALESCE(digest_version, 'v5-evidence-digest-1'),
      sensitivity = COALESCE(sensitivity, 'STANDARD');

ALTER TABLE v5_evidence ALTER COLUMN source_ref SET NOT NULL;
ALTER TABLE v5_evidence ALTER COLUMN source_revision SET NOT NULL;
ALTER TABLE v5_evidence ALTER COLUMN questionnaire_version SET NOT NULL;
ALTER TABLE v5_evidence ALTER COLUMN occurred_at SET NOT NULL;
ALTER TABLE v5_evidence ALTER COLUMN recorded_at SET NOT NULL;
ALTER TABLE v5_evidence ALTER COLUMN available_at SET NOT NULL;
ALTER TABLE v5_evidence ALTER COLUMN digest_version SET NOT NULL;
ALTER TABLE v5_evidence ALTER COLUMN sensitivity SET NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_evidence_natural
  ON v5_evidence (user_id, source_type, source_ref, source_revision);

ALTER TABLE v5_evidence DROP CONSTRAINT IF EXISTS ck_v5_evidence_source_revision;
ALTER TABLE v5_evidence ADD CONSTRAINT ck_v5_evidence_source_revision CHECK (source_revision >= 1);

-- ---------- Claim ----------
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS value_status VARCHAR(32);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS mapping_version VARCHAR(32);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS canonical_predicate VARCHAR(128);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS owner_scope VARCHAR(32);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS target_scope VARCHAR(32);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS value_type VARCHAR(32);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS supersedes_claim_id BIGINT;
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS proposal_id BIGINT;
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS digest_version VARCHAR(32);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS content_digest CHAR(64);
ALTER TABLE v5_claim ADD COLUMN IF NOT EXISTS question_id VARCHAR(64);

UPDATE v5_claim
  SET value_status = COALESCE(value_status, 'KNOWN'),
      mapping_version = COALESCE(mapping_version, 'legacy-unknown'),
      canonical_predicate = COALESCE(canonical_predicate, predicate),
      owner_scope = COALESCE(owner_scope, 'SELF'),
      target_scope = COALESCE(target_scope, 'SELF'),
      value_type = COALESCE(value_type, 'TEXT'),
      digest_version = COALESCE(digest_version, 'v5-claim-digest-1');

ALTER TABLE v5_claim ALTER COLUMN value_status SET NOT NULL;
ALTER TABLE v5_claim ALTER COLUMN mapping_version SET NOT NULL;
ALTER TABLE v5_claim ALTER COLUMN canonical_predicate SET NOT NULL;
ALTER TABLE v5_claim ALTER COLUMN owner_scope SET NOT NULL;
ALTER TABLE v5_claim ALTER COLUMN target_scope SET NOT NULL;
ALTER TABLE v5_claim ALTER COLUMN value_type SET NOT NULL;
ALTER TABLE v5_claim ALTER COLUMN digest_version SET NOT NULL;

ALTER TABLE v5_claim DROP CONSTRAINT IF EXISTS ck_v5_claim_value_status;
ALTER TABLE v5_claim ADD CONSTRAINT ck_v5_claim_value_status CHECK (value_status IN (
  'KNOWN', 'UNKNOWN', 'UNDETERMINED', 'NO_PREFERENCE', 'WITHHELD', 'NOT_APPLICABLE'
));

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_claim_user_predicate_rev
  ON v5_claim (user_id, dimension, canonical_predicate, revision);

CREATE INDEX IF NOT EXISTS idx_v5_claim_user_active
  ON v5_claim (user_id, lifecycle_state, confirmation_state)
  WHERE lifecycle_state = 'ACTIVE';

-- ---------- Snapshot ----------
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS schema_version VARCHAR(32);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS dictionary_version VARCHAR(32);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS mapping_version VARCHAR(32);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS policy_version VARCHAR(64);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS digest_version VARCHAR(32);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS consent_receipt_ref VARCHAR(128);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS claim_revision_refs JSONB;
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS evidence_refs JSONB;
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS confirmation_refs JSONB;
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS as_of TIMESTAMP(3);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS available_at TIMESTAMP(3);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS expires_at TIMESTAMP(3);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS stale_reason VARCHAR(64);
ALTER TABLE v5_knowledge_snapshot ADD COLUMN IF NOT EXISTS knowledge_revision INTEGER;

UPDATE v5_knowledge_snapshot
  SET schema_version = COALESCE(schema_version, 'v5-knowledge-1'),
      dictionary_version = COALESCE(dictionary_version, 'v5-dict-1'),
      mapping_version = COALESCE(mapping_version, 'onboarding-map-1'),
      digest_version = COALESCE(digest_version, 'v5-snapshot-digest-1'),
      claim_revision_refs = COALESCE(claim_revision_refs, '[]'::jsonb),
      evidence_refs = COALESCE(evidence_refs, '[]'::jsonb),
      confirmation_refs = COALESCE(confirmation_refs, '[]'::jsonb),
      as_of = COALESCE(as_of, created_at),
      available_at = COALESCE(available_at, created_at),
      knowledge_revision = COALESCE(knowledge_revision, revision);

ALTER TABLE v5_knowledge_snapshot ALTER COLUMN schema_version SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN dictionary_version SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN mapping_version SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN digest_version SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN claim_revision_refs SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN evidence_refs SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN confirmation_refs SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN as_of SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN available_at SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN knowledge_revision SET NOT NULL;

DROP INDEX IF EXISTS uq_v5_snapshot_user_revision;
DROP INDEX IF EXISTS uq_v5_snapshot_user_purpose_kr;
-- Include consent_version so MATCH revoke/re-grant can mint a new snapshot at the same knowledge_revision.
CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_snapshot_user_purpose_kr_consent
  ON v5_knowledge_snapshot (user_id, purpose, knowledge_revision, consent_version);

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_snapshot_user_purpose_live
  ON v5_knowledge_snapshot (user_id, purpose)
  WHERE superseded_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_v5_snapshot_user_purpose_live
  ON v5_knowledge_snapshot (user_id, purpose, created_at DESC)
  WHERE superseded_at IS NULL;

-- ---------- Revision head / proposal / confirmation / idempotency ----------
CREATE TABLE IF NOT EXISTS v5_knowledge_revision_head (
  user_id              BIGINT       NOT NULL,
  current_revision     INTEGER      NOT NULL,
  updated_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (user_id),
  CONSTRAINT ck_v5_kr_head_revision CHECK (current_revision >= 0)
);

CREATE TABLE IF NOT EXISTS v5_knowledge_proposal (
  proposal_id          BIGINT       NOT NULL,
  user_id              BIGINT       NOT NULL,
  base_revision        INTEGER      NOT NULL,
  target_claim_key     VARCHAR(160) NOT NULL,
  dimension            VARCHAR(32)  NOT NULL,
  canonical_predicate  VARCHAR(128) NOT NULL,
  -- TEXT (not JSONB): proposal digest hashes this exact UTF-8; JSONB::text reorders keys.
  candidate_json       TEXT         NOT NULL,
  evidence_ids         JSONB        NOT NULL,
  evidence_digests     JSONB        NOT NULL,
  mapping_version      VARCHAR(32)  NOT NULL,
  proposal_digest      CHAR(64)     NOT NULL,
  digest_version       VARCHAR(32)  NOT NULL,
  proposal_state       VARCHAR(32)  NOT NULL,
  source               VARCHAR(64)  NOT NULL,
  question_id          VARCHAR(64)  NULL,
  created_at           TIMESTAMP(3) NOT NULL,
  expires_at           TIMESTAMP(3) NULL,
  decided_at           TIMESTAMP(3) NULL,
  PRIMARY KEY (proposal_id),
  CONSTRAINT ck_v5_proposal_digest CHECK (proposal_digest ~ '^[0-9a-f]{64}$'),
  CONSTRAINT ck_v5_proposal_base CHECK (base_revision >= 0),
  CONSTRAINT ck_v5_proposal_state CHECK (proposal_state IN (
    'PENDING', 'CONFIRMED', 'REJECTED', 'EXPIRED', 'SUPERSEDED', 'STALE'
  ))
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_proposal_digest_immutable
  ON v5_knowledge_proposal (proposal_id, proposal_digest);

CREATE INDEX IF NOT EXISTS idx_v5_proposal_user_state
  ON v5_knowledge_proposal (user_id, proposal_state, created_at DESC);

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_proposal_pending_key
  ON v5_knowledge_proposal (user_id, target_claim_key)
  WHERE proposal_state = 'PENDING';

CREATE TABLE IF NOT EXISTS v5_knowledge_confirmation (
  confirmation_id      BIGINT       NOT NULL,
  user_id              BIGINT       NOT NULL,
  proposal_id          BIGINT       NOT NULL,
  action               VARCHAR(16)  NOT NULL,
  base_revision        INTEGER      NOT NULL,
  result_revision      INTEGER      NULL,
  proposal_digest      CHAR(64)     NOT NULL,
  claim_id             BIGINT       NULL,
  created_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (confirmation_id),
  CONSTRAINT ck_v5_confirm_action CHECK (action IN ('CONFIRM', 'REJECT')),
  CONSTRAINT fk_v5_confirm_proposal FOREIGN KEY (proposal_id) REFERENCES v5_knowledge_proposal (proposal_id)
);

CREATE INDEX IF NOT EXISTS idx_v5_confirm_user
  ON v5_knowledge_confirmation (user_id, created_at DESC);

CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_confirm_proposal_action
  ON v5_knowledge_confirmation (proposal_id, action);

CREATE TABLE IF NOT EXISTS v5_knowledge_idempotency (
  user_id              BIGINT       NOT NULL,
  operation            VARCHAR(32)  NOT NULL,
  idempotency_key      VARCHAR(128) NOT NULL,
  request_digest       CHAR(64)     NOT NULL,
  response_json        JSONB        NOT NULL,
  recorded_at          TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (user_id, operation, idempotency_key),
  CONSTRAINT ck_v5_knowledge_idem_digest CHECK (request_digest ~ '^[0-9a-f]{64}$')
);

CREATE TABLE IF NOT EXISTS v5_knowledge_mapping_version (
  mapping_version       VARCHAR(32)  NOT NULL,
  questionnaire_version VARCHAR(32)  NOT NULL,
  algorithm             VARCHAR(64)  NOT NULL,
  created_at            TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (mapping_version)
);

INSERT INTO v5_knowledge_mapping_version (mapping_version, questionnaire_version, algorithm, created_at)
VALUES ('onboarding-map-1', 'questions-export-1', 'DETERMINISTIC_STRUCTURED_V1', CURRENT_TIMESTAMP)
ON CONFLICT DO NOTHING;
