-- V28: purpose-consent hardening (R10-M1-FINAL).
-- Keeps V27 tables; adds effective_at on current projection, uniqueness, and binding guards.
-- Does not modify V1–V27 scripts or checksums.

ALTER TABLE v5_purpose_consent
  ADD COLUMN IF NOT EXISTS effective_at TIMESTAMP(3) NULL;

-- Backfill effective_at from granted_at for existing GRANTED rows (pre-V28).
UPDATE v5_purpose_consent
SET effective_at = granted_at
WHERE status = 'GRANTED' AND effective_at IS NULL AND granted_at IS NOT NULL;

-- One receipt per (user, purpose, version).
CREATE UNIQUE INDEX IF NOT EXISTS uq_v5_consent_receipt_user_purpose_version
  ON v5_consent_receipt (user_id, purpose, consent_version);

-- current_receipt_id must reference an existing receipt when set.
-- NOT VALID first so existing rows can be checked; then VALIDATE.
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'fk_v5_purpose_consent_current_receipt'
  ) THEN
    ALTER TABLE v5_purpose_consent
      ADD CONSTRAINT fk_v5_purpose_consent_current_receipt
      FOREIGN KEY (current_receipt_id) REFERENCES v5_consent_receipt (receipt_id)
      NOT VALID;
  END IF;
END $$;

ALTER TABLE v5_purpose_consent
  VALIDATE CONSTRAINT fk_v5_purpose_consent_current_receipt;

-- GRANTED requires a current receipt pointer.
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_v5_purpose_consent_granted_has_receipt'
  ) THEN
    ALTER TABLE v5_purpose_consent
      ADD CONSTRAINT ck_v5_purpose_consent_granted_has_receipt
      CHECK (status <> 'GRANTED' OR (current_receipt_id IS NOT NULL AND receipt_digest IS NOT NULL))
      NOT VALID;
  END IF;
END $$;

ALTER TABLE v5_purpose_consent
  VALIDATE CONSTRAINT ck_v5_purpose_consent_granted_has_receipt;

-- Server vs DB split (documented for consumers):
-- DB: unique version, FK current_receipt, GRANTED requires receipt pointer.
-- App: subject/purpose/version/digest/scope binding, time semantics, DEV isolation, idempotent replay.
