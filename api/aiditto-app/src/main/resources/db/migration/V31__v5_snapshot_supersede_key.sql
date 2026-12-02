-- A superseded MATCH snapshot must not block a later snapshot at the same
-- knowledge revision and consent version when the admitted claim set changes.
-- One live snapshot per user and purpose remains uq_v5_snapshot_user_purpose_live.
-- Snapshot identity remains the primary key.

DROP INDEX IF EXISTS uq_v5_snapshot_user_purpose_kr_consent;
