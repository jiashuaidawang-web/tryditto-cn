-- R10-M2-FINAL: frozen snapshot body, confirmation lineage, claim confirmation_id.
-- Does not modify V1–V29. V29 experimental rows without lineage stay non-trusted for MATCH.

ALTER TABLE v5_knowledge_snapshot
  ADD COLUMN IF NOT EXISTS frozen_body TEXT;

ALTER TABLE v5_knowledge_snapshot
  ADD COLUMN IF NOT EXISTS frozen_body_digest CHAR(64);

ALTER TABLE v5_knowledge_snapshot
  ADD COLUMN IF NOT EXISTS knowledge_head_at_create INTEGER;

UPDATE v5_knowledge_snapshot
SET frozen_body = COALESCE(frozen_body, '{"legacyV29":true,"trusted":false}'),
    frozen_body_digest = COALESCE(frozen_body_digest, repeat('0', 64)),
    knowledge_head_at_create = COALESCE(knowledge_head_at_create, knowledge_revision)
WHERE frozen_body IS NULL OR frozen_body_digest IS NULL OR knowledge_head_at_create IS NULL;

ALTER TABLE v5_knowledge_snapshot ALTER COLUMN frozen_body SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN frozen_body_digest SET NOT NULL;
ALTER TABLE v5_knowledge_snapshot ALTER COLUMN knowledge_head_at_create SET NOT NULL;

ALTER TABLE v5_claim
  ADD COLUMN IF NOT EXISTS confirmation_id BIGINT;

ALTER TABLE v5_knowledge_confirmation
  ADD COLUMN IF NOT EXISTS confirmation_digest CHAR(64);

ALTER TABLE v5_knowledge_confirmation
  ADD COLUMN IF NOT EXISTS evidence_refs_json JSONB;

ALTER TABLE v5_knowledge_proposal
  ADD COLUMN IF NOT EXISTS evidence_refs_json JSONB;

ALTER TABLE v5_knowledge_proposal
  ADD COLUMN IF NOT EXISTS source_evidence_revision INTEGER;

ALTER TABLE v5_knowledge_proposal
  ADD COLUMN IF NOT EXISTS target_claim_revision INTEGER;

-- Paired evidence refs on proposals created under V30; legacy V29 rows remain readable but fail-closed on confirm.
UPDATE v5_knowledge_proposal
SET evidence_refs_json = COALESCE(evidence_refs_json, '[]'::jsonb),
    source_evidence_revision = COALESCE(source_evidence_revision, 0),
    target_claim_revision = COALESCE(target_claim_revision, 0)
WHERE evidence_refs_json IS NULL;

CREATE INDEX IF NOT EXISTS idx_v5_claim_confirmation_id
  ON v5_claim (confirmation_id)
  WHERE confirmation_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_v5_claim_question_active
  ON v5_claim (user_id, question_id)
  WHERE lifecycle_state = 'ACTIVE';
