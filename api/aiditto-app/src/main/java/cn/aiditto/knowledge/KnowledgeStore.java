package cn.aiditto.knowledge;

import cn.aiditto.account.User;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.ConfirmationState;
import cn.aiditto.domain.knowledge.EpistemicState;
import cn.aiditto.domain.knowledge.ProposalState;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Component;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/** JDBC authority for V5 knowledge tables (V26 + V29 + V30). */
@Component
public class KnowledgeStore {
    private static final String EVIDENCE_SELECT = """
            SELECT evidence_id, user_id, source_type, purpose, question_id,
                   TRIM(content_digest) AS content_digest,
                   source_ref, source_revision, questionnaire_version, occurred_at, recorded_at,
                   available_at, digest_version, content_ref, sensitivity, revoked_at
            """;

    private static final String PROPOSAL_SELECT = """
            SELECT proposal_id, user_id, base_revision, target_claim_key, dimension, canonical_predicate,
                   candidate_json, evidence_ids::text AS evidence_ids, evidence_digests::text AS evidence_digests,
                   mapping_version, TRIM(proposal_digest) AS proposal_digest, digest_version, proposal_state,
                   source, question_id, created_at, expires_at, decided_at,
                   COALESCE(evidence_refs_json::text, '[]') AS evidence_refs_json,
                   COALESCE(source_evidence_revision, 0) AS source_evidence_revision,
                   COALESCE(target_claim_revision, 0) AS target_claim_revision
            """;

    private static final String CLAIM_SELECT = """
            SELECT claim_id, user_id, dimension, subject, predicate, object_text, polarity,
                   epistemic_state, confirmation_state, lifecycle_state, evidence_ids::text AS evidence_ids,
                   revision, policy_version, valid_from, valid_until, created_at, updated_at,
                   value_status, mapping_version, canonical_predicate, owner_scope, target_scope,
                   value_type, supersedes_claim_id, proposal_id, digest_version,
                   TRIM(content_digest) AS content_digest, question_id, confirmation_id
            """;

    private static final String SNAPSHOT_SELECT = """
            SELECT snapshot_id, user_id, knowledge_revision, purpose, claim_ids::text AS claim_ids,
                   consent_version, TRIM(content_digest) AS content_digest, created_at, superseded_at,
                   schema_version, dictionary_version, mapping_version, policy_version, digest_version,
                   consent_receipt_ref, claim_revision_refs::text AS claim_revision_refs,
                   evidence_refs::text AS evidence_refs, confirmation_refs::text AS confirmation_refs,
                   as_of, available_at, expires_at, stale_reason,
                   COALESCE(frozen_body, '') AS frozen_body,
                   COALESCE(TRIM(frozen_body_digest), '') AS frozen_body_digest,
                   COALESCE(knowledge_head_at_create, knowledge_revision) AS knowledge_head_at_create
            """;

    private static final String CONFIRMATION_SELECT = """
            SELECT confirmation_id, user_id, proposal_id, action, base_revision, result_revision,
                   TRIM(proposal_digest) AS proposal_digest, claim_id, created_at,
                   COALESCE(TRIM(confirmation_digest), '') AS confirmation_digest,
                   COALESCE(evidence_refs_json::text, '[]') AS evidence_refs_json
            """;

    private final JdbcTemplate jdbc;

    public KnowledgeStore(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public int currentRevision(long userId) {
        List<Integer> rows = jdbc.query(
                "SELECT current_revision FROM v5_knowledge_revision_head WHERE user_id = ?",
                (rs, n) -> rs.getInt(1), userId);
        return rows.isEmpty() ? 0 : rows.get(0);
    }

    /** Stable clock for snapshot as-of: unchanged until the head is bumped. */
    public Instant revisionUpdatedAt(long userId) {
        List<Instant> rows = jdbc.query(
                "SELECT updated_at FROM v5_knowledge_revision_head WHERE user_id = ?",
                (rs, n) -> rs.getTimestamp(1).toInstant(), userId);
        return rows.isEmpty() ? null : rows.get(0);
    }

    public Optional<String> userStatus(long userId) {
        List<String> rows = jdbc.query(
                "SELECT status FROM \"user\" WHERE id = ?",
                (rs, n) -> rs.getString(1), userId);
        return rows.stream().findFirst();
    }

    public void requireWritableAccount(long userId) {
        String status = userStatus(userId).orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "用户不存在"));
        if (User.DELETING.equals(status) || User.DEACTIVATED.equals(status) || "purged".equals(status)) {
            throw new DomainException(ErrorCode.ACCOUNT_INACTIVE, "账号已停用或正在注销");
        }
    }

    public void ensureRevisionHead(long userId, Instant at) {
        jdbc.update("""
                INSERT INTO v5_knowledge_revision_head (user_id, current_revision, updated_at)
                VALUES (?, 0, ?)
                ON CONFLICT (user_id) DO NOTHING
                """, userId, Timestamp.from(at));
    }

    public int bumpRevision(long userId, int expectedBase, Instant at) {
        int updated = jdbc.update("""
                UPDATE v5_knowledge_revision_head
                SET current_revision = current_revision + 1, updated_at = ?
                WHERE user_id = ? AND current_revision = ?
                """, Timestamp.from(at), userId, expectedBase);
        if (updated != 1) return -1;
        return expectedBase + 1;
    }

    public Optional<EvidenceRow> findEvidence(long evidenceId) {
        List<EvidenceRow> rows = jdbc.query(
                EVIDENCE_SELECT + " FROM v5_evidence WHERE evidence_id = ?",
                evidenceMapper(), evidenceId);
        return rows.stream().findFirst();
    }

    public Optional<EvidenceRow> findEvidenceByNatural(
            long userId, String sourceType, String sourceRef, int sourceRevision) {
        List<EvidenceRow> rows = jdbc.query(
                EVIDENCE_SELECT + """
                 FROM v5_evidence
                WHERE user_id = ? AND source_type = ? AND source_ref = ? AND source_revision = ?
                """, evidenceMapper(), userId, sourceType, sourceRef, sourceRevision);
        return rows.stream().findFirst();
    }

    public Optional<EvidenceRow> findLatestEvidence(long userId, String sourceType, String sourceRef) {
        List<EvidenceRow> rows = jdbc.query(
                EVIDENCE_SELECT + """
                 FROM v5_evidence
                WHERE user_id = ? AND source_type = ? AND source_ref = ?
                ORDER BY source_revision DESC
                LIMIT 1
                """, evidenceMapper(), userId, sourceType, sourceRef);
        return rows.stream().findFirst();
    }

    public List<EvidenceRow> listLiveEvidence(long userId, String sourceType) {
        return jdbc.query(
                EVIDENCE_SELECT + """
                 FROM v5_evidence
                WHERE user_id = ? AND source_type = ? AND revoked_at IS NULL
                ORDER BY source_revision DESC
                """, evidenceMapper(), userId, sourceType);
    }

    public List<EvidenceRow> listLiveEvidenceForQuestion(long userId, String sourceType, String questionId) {
        return jdbc.query(
                EVIDENCE_SELECT + """
                 FROM v5_evidence
                WHERE user_id = ? AND source_type = ? AND question_id = ? AND revoked_at IS NULL
                ORDER BY source_revision DESC
                """, evidenceMapper(), userId, sourceType, questionId);
    }

    public void insertEvidence(EvidenceRow row) {
        jdbc.update("""
                INSERT INTO v5_evidence (
                  evidence_id, user_id, source_type, purpose, question_id, content_digest,
                  captured_at, revoked_at, created_at, source_ref, source_revision,
                  questionnaire_version, occurred_at, recorded_at, available_at, digest_version,
                  content_ref, sensitivity, owner_bound)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,TRUE)
                """,
                row.evidenceId(), row.userId(), row.sourceType(), row.purpose(), row.questionId(),
                row.contentDigest(), Timestamp.from(row.occurredAt()), null, Timestamp.from(row.recordedAt()),
                row.sourceRef(), row.sourceRevision(), row.questionnaireVersion(),
                Timestamp.from(row.occurredAt()), Timestamp.from(row.recordedAt()),
                Timestamp.from(row.availableAt()), row.digestVersion(), row.contentRef(), row.sensitivity());
    }

    public int revokeEvidence(long evidenceId, long userId, Instant at) {
        return jdbc.update("""
                UPDATE v5_evidence SET revoked_at = ?
                WHERE evidence_id = ? AND user_id = ? AND revoked_at IS NULL
                """, Timestamp.from(at), evidenceId, userId);
    }

    public Optional<ProposalRow> findProposal(long proposalId) {
        List<ProposalRow> rows = jdbc.query(
                PROPOSAL_SELECT + " FROM v5_knowledge_proposal WHERE proposal_id = ?",
                proposalMapper(), proposalId);
        return rows.stream().findFirst();
    }

    public Optional<ProposalRow> findPendingByKey(long userId, String claimKey) {
        List<ProposalRow> rows = jdbc.query(
                PROPOSAL_SELECT + """
                 FROM v5_knowledge_proposal
                WHERE user_id = ? AND target_claim_key = ? AND proposal_state = 'PENDING'
                """, proposalMapper(), userId, claimKey);
        return rows.stream().findFirst();
    }

    public void insertProposal(ProposalRow row) {
        jdbc.update("""
                INSERT INTO v5_knowledge_proposal (
                  proposal_id, user_id, base_revision, target_claim_key, dimension, canonical_predicate,
                  candidate_json, evidence_ids, evidence_digests, mapping_version, proposal_digest,
                  digest_version, proposal_state, source, question_id, created_at, expires_at, decided_at,
                  evidence_refs_json, source_evidence_revision, target_claim_revision)
                VALUES (?,?,?,?,?,?,?,CAST(? AS JSONB),CAST(? AS JSONB),?,?,?,?,?,?,?,?,?,
                        CAST(? AS JSONB),?,?)
                """,
                row.proposalId(), row.userId(), row.baseRevision(), row.targetClaimKey(), row.dimension(),
                row.canonicalPredicate(), row.candidateJson(), row.evidenceIdsJson(), row.evidenceDigestsJson(),
                row.mappingVersion(), row.proposalDigest().toLowerCase(Locale.ROOT), row.digestVersion(),
                row.proposalState().name(),
                row.source(), row.questionId(), Timestamp.from(row.createdAt()),
                row.expiresAt() == null ? null : Timestamp.from(row.expiresAt()), null,
                row.evidenceRefsJson(), row.sourceEvidenceRevision(), row.targetClaimRevision());
    }

    public void updateProposalState(long proposalId, ProposalState state, Instant decidedAt) {
        jdbc.update("""
                UPDATE v5_knowledge_proposal
                SET proposal_state = ?, decided_at = ?
                WHERE proposal_id = ?
                """, state.name(), decidedAt == null ? null : Timestamp.from(decidedAt), proposalId);
    }

    public void supersedePendingExcept(long userId, String claimKey, long keepProposalId, Instant at) {
        jdbc.update("""
                UPDATE v5_knowledge_proposal
                SET proposal_state = 'SUPERSEDED', decided_at = ?
                WHERE user_id = ? AND target_claim_key = ? AND proposal_state = 'PENDING'
                  AND proposal_id <> ?
                """, Timestamp.from(at), userId, claimKey, keepProposalId);
    }

    public int stalePendingProposalsForClaimKey(long userId, String claimKey, Instant at) {
        return jdbc.update("""
                UPDATE v5_knowledge_proposal
                SET proposal_state = 'STALE', decided_at = ?
                WHERE user_id = ? AND target_claim_key = ? AND proposal_state = 'PENDING'
                """, Timestamp.from(at), userId, claimKey);
    }

    public int stalePendingProposalsForQuestion(long userId, String questionId, Instant at) {
        return jdbc.update("""
                UPDATE v5_knowledge_proposal
                SET proposal_state = 'STALE', decided_at = ?
                WHERE user_id = ? AND question_id = ? AND proposal_state = 'PENDING'
                """, Timestamp.from(at), userId, questionId);
    }

    public List<ProposalRow> listProposals(long userId, String stateOrNull) {
        if (stateOrNull == null || stateOrNull.isBlank()) {
            return jdbc.query(
                    PROPOSAL_SELECT + " FROM v5_knowledge_proposal WHERE user_id = ? ORDER BY created_at DESC",
                    proposalMapper(), userId);
        }
        return jdbc.query(
                PROPOSAL_SELECT + """
                 FROM v5_knowledge_proposal WHERE user_id = ? AND proposal_state = ?
                ORDER BY created_at DESC
                """, proposalMapper(), userId, stateOrNull);
    }

    public void insertConfirmation(ConfirmationRow row) {
        jdbc.update("""
                INSERT INTO v5_knowledge_confirmation (
                  confirmation_id, user_id, proposal_id, action, base_revision, result_revision,
                  proposal_digest, claim_id, created_at, confirmation_digest, evidence_refs_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,CAST(? AS JSONB))
                """,
                row.confirmationId(), row.userId(), row.proposalId(), row.action(), row.baseRevision(),
                row.resultRevision(), row.proposalDigest(), row.claimId(), Timestamp.from(row.createdAt()),
                row.confirmationDigest().toLowerCase(Locale.ROOT), row.evidenceRefsJson());
    }

    public Optional<ConfirmationRow> findConfirmation(long confirmationId) {
        List<ConfirmationRow> rows = jdbc.query(
                CONFIRMATION_SELECT + " FROM v5_knowledge_confirmation WHERE confirmation_id = ?",
                confirmationMapper(), confirmationId);
        return rows.stream().findFirst();
    }

    public void supersedeActiveClaims(long userId, String dimension, String predicate, Instant at) {
        jdbc.update("""
                UPDATE v5_claim
                SET lifecycle_state = 'SUPERSEDED', updated_at = ?
                WHERE user_id = ? AND dimension = ? AND canonical_predicate = ?
                  AND lifecycle_state = 'ACTIVE'
                """, Timestamp.from(at), userId, dimension, predicate);
    }

    public int invalidateClaimsByQuestion(long userId, String questionId, String lifecycle, Instant at) {
        return jdbc.update("""
                UPDATE v5_claim
                SET lifecycle_state = ?, updated_at = ?
                WHERE user_id = ? AND question_id = ? AND lifecycle_state = 'ACTIVE'
                """, lifecycle, Timestamp.from(at), userId, questionId);
    }

    public int invalidateClaimsCitingEvidence(long userId, long evidenceId, String lifecycle, Instant at) {
        return jdbc.update("""
                UPDATE v5_claim
                SET lifecycle_state = ?, updated_at = ?
                WHERE user_id = ? AND lifecycle_state = 'ACTIVE'
                  AND evidence_ids @> CAST(? AS JSONB)
                """, lifecycle, Timestamp.from(at), userId, Json.write(List.of(evidenceId)));
    }

    public void insertClaim(ClaimRow row) {
        jdbc.update("""
                INSERT INTO v5_claim (
                  claim_id, user_id, dimension, subject, predicate, object_text, polarity,
                  epistemic_state, confirmation_state, lifecycle_state, evidence_ids, revision,
                  policy_version, valid_from, valid_until, created_at, updated_at,
                  value_status, mapping_version, canonical_predicate, owner_scope, target_scope,
                  value_type, supersedes_claim_id, proposal_id, digest_version, content_digest,
                  question_id, confirmation_id)
                VALUES (?,?,?,?,?,?,?,?,?,?,CAST(? AS JSONB),?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                row.claimId(), row.userId(), row.dimension(), row.subject(), row.predicate(), row.objectText(),
                row.polarity(), row.epistemicState().name(), row.confirmationState().name(),
                row.lifecycleState(), row.evidenceIdsJson(), row.revision(), row.policyVersion(),
                row.validFrom() == null ? null : Timestamp.from(row.validFrom()),
                row.validUntil() == null ? null : Timestamp.from(row.validUntil()),
                Timestamp.from(row.createdAt()), Timestamp.from(row.updatedAt()),
                row.valueStatus(), row.mappingVersion(), row.canonicalPredicate(), row.ownerScope(),
                row.targetScope(), row.valueType(), row.supersedesClaimId(), row.proposalId(),
                row.digestVersion(), row.contentDigest(), row.questionId(), row.confirmationId());
    }

    public void updateClaimConfirmationId(long claimId, long userId, long confirmationId, Instant at) {
        jdbc.update("""
                UPDATE v5_claim
                SET confirmation_id = ?, updated_at = ?
                WHERE claim_id = ? AND user_id = ?
                """, confirmationId, Timestamp.from(at), claimId, userId);
    }

    public Optional<ClaimRow> findClaim(long claimId) {
        List<ClaimRow> rows = jdbc.query(
                CLAIM_SELECT + " FROM v5_claim WHERE claim_id = ?",
                claimMapper(), claimId);
        return rows.stream().findFirst();
    }

    public Optional<ClaimRow> findActiveClaimByPredicate(long userId, String dimension, String predicate) {
        List<ClaimRow> rows = jdbc.query(
                CLAIM_SELECT + """
                 FROM v5_claim
                WHERE user_id = ? AND dimension = ? AND canonical_predicate = ?
                  AND lifecycle_state = 'ACTIVE'
                ORDER BY revision DESC
                LIMIT 1
                """, claimMapper(), userId, dimension, predicate);
        return rows.stream().findFirst();
    }

    public Optional<ClaimRow> findActiveClaimByQuestion(long userId, String questionId) {
        List<ClaimRow> rows = jdbc.query(
                CLAIM_SELECT + """
                 FROM v5_claim
                WHERE user_id = ? AND question_id = ? AND lifecycle_state = 'ACTIVE'
                ORDER BY revision DESC
                LIMIT 1
                """, claimMapper(), userId, questionId);
        return rows.stream().findFirst();
    }

    public List<ClaimRow> listClaims(long userId, String dimensionOrNull, String confirmationOrNull) {
        StringBuilder sql = new StringBuilder(CLAIM_SELECT).append(" FROM v5_claim WHERE user_id = ?");
        ArrayList<Object> args = new ArrayList<>();
        args.add(userId);
        if (dimensionOrNull != null && !dimensionOrNull.isBlank()) {
            sql.append(" AND dimension = ?");
            args.add(dimensionOrNull);
        }
        if (confirmationOrNull != null && !confirmationOrNull.isBlank()) {
            sql.append(" AND confirmation_state = ?");
            args.add(confirmationOrNull);
        }
        sql.append(" ORDER BY updated_at DESC");
        return jdbc.query(sql.toString(), claimMapper(), args.toArray());
    }

    public List<ClaimRow> listTrustedActive(long userId) {
        return jdbc.query(
                CLAIM_SELECT + """
                 FROM v5_claim
                WHERE user_id = ? AND lifecycle_state = 'ACTIVE'
                  AND confirmation_state = 'USER_CONFIRMED'
                  AND epistemic_state IN ('OBSERVED', 'INFERRED')
                ORDER BY claim_id
                """, claimMapper(), userId);
    }

    public void supersedeLiveSnapshots(long userId, String purpose, Instant at, String reason) {
        jdbc.update("""
                UPDATE v5_knowledge_snapshot
                SET superseded_at = ?, stale_reason = ?
                WHERE user_id = ? AND purpose = ? AND superseded_at IS NULL
                """, Timestamp.from(at), reason, userId, purpose);
    }

    public void insertSnapshot(SnapshotRow row) {
        jdbc.update("""
                INSERT INTO v5_knowledge_snapshot (
                  snapshot_id, user_id, revision, purpose, claim_ids, consent_version, content_digest,
                  created_at, superseded_at, schema_version, dictionary_version, mapping_version,
                  policy_version, digest_version, consent_receipt_ref, claim_revision_refs,
                  evidence_refs, confirmation_refs, as_of, available_at, expires_at, stale_reason,
                  knowledge_revision, frozen_body, frozen_body_digest, knowledge_head_at_create)
                VALUES (?,?,?,?,CAST(? AS JSONB),?,?,?,?,?,?,?,?,?,?,CAST(? AS JSONB),CAST(? AS JSONB),
                        CAST(? AS JSONB),?,?,?,?,?,?,?,?)
                """,
                row.snapshotId(), row.userId(), row.knowledgeRevision(), row.purpose(), row.claimIdsJson(),
                row.consentVersion(), row.contentDigest(), Timestamp.from(row.createdAt()), null,
                row.schemaVersion(), row.dictionaryVersion(), row.mappingVersion(), row.policyVersion(),
                row.digestVersion(), row.consentReceiptRef(), row.claimRevisionRefsJson(),
                row.evidenceRefsJson(), row.confirmationRefsJson(), Timestamp.from(row.asOf()),
                Timestamp.from(row.availableAt()),
                row.expiresAt() == null ? null : Timestamp.from(row.expiresAt()), null,
                row.knowledgeRevision(), row.frozenBody(), row.frozenBodyDigest().toLowerCase(Locale.ROOT),
                row.knowledgeHeadAtCreate());
    }

    public Optional<SnapshotRow> findSnapshot(long snapshotId) {
        return findSnapshotById(snapshotId);
    }

    public Optional<SnapshotRow> findSnapshotById(long snapshotId) {
        List<SnapshotRow> rows = jdbc.query(
                SNAPSHOT_SELECT + " FROM v5_knowledge_snapshot WHERE snapshot_id = ?",
                snapshotMapper(), snapshotId);
        return rows.stream().findFirst();
    }

    public List<SnapshotRow> listSnapshots(long userId, String purposeOrNull) {
        if (purposeOrNull == null || purposeOrNull.isBlank()) {
            return jdbc.query(
                    SNAPSHOT_SELECT + " FROM v5_knowledge_snapshot WHERE user_id = ? ORDER BY created_at DESC",
                    snapshotMapper(), userId);
        }
        return jdbc.query(
                SNAPSHOT_SELECT + """
                 FROM v5_knowledge_snapshot WHERE user_id = ? AND purpose = ?
                ORDER BY created_at DESC
                """, snapshotMapper(), userId, purposeOrNull);
    }

    public Optional<IdempotencyRow> findIdempotency(long userId, String operation, String key) {
        List<IdempotencyRow> rows = jdbc.query("""
                SELECT user_id, operation, idempotency_key, request_digest, response_json::text, recorded_at
                FROM v5_knowledge_idempotency
                WHERE user_id = ? AND operation = ? AND idempotency_key = ?
                """, (rs, n) -> new IdempotencyRow(
                rs.getLong("user_id"),
                rs.getString("operation"),
                rs.getString("idempotency_key"),
                rs.getString("request_digest"),
                rs.getString("response_json"),
                rs.getTimestamp("recorded_at").toInstant()), userId, operation, key);
        return rows.stream().findFirst();
    }

    public void saveIdempotency(long userId, String operation, String key, String requestDigest,
                                String responseJson, Instant at) {
        jdbc.update("""
                INSERT INTO v5_knowledge_idempotency
                  (user_id, operation, idempotency_key, request_digest, response_json, recorded_at)
                VALUES (?,?,?,?,CAST(? AS JSONB),?)
                """, userId, operation, key, requestDigest, responseJson, Timestamp.from(at));
    }

    private static RowMapper<EvidenceRow> evidenceMapper() {
        return (rs, n) -> new EvidenceRow(
                rs.getLong("evidence_id"),
                rs.getLong("user_id"),
                rs.getString("source_type"),
                rs.getString("purpose"),
                rs.getString("question_id"),
                rs.getString("content_digest"),
                rs.getString("source_ref"),
                rs.getInt("source_revision"),
                rs.getString("questionnaire_version"),
                rs.getTimestamp("occurred_at").toInstant(),
                rs.getTimestamp("recorded_at").toInstant(),
                rs.getTimestamp("available_at").toInstant(),
                rs.getString("digest_version"),
                rs.getString("content_ref"),
                rs.getString("sensitivity"),
                rs.getTimestamp("revoked_at") == null ? null : rs.getTimestamp("revoked_at").toInstant());
    }

    private static RowMapper<ProposalRow> proposalMapper() {
        return (rs, n) -> new ProposalRow(
                rs.getLong("proposal_id"),
                rs.getLong("user_id"),
                rs.getInt("base_revision"),
                rs.getString("target_claim_key"),
                rs.getString("dimension"),
                rs.getString("canonical_predicate"),
                rs.getString("candidate_json"),
                rs.getString("evidence_ids"),
                rs.getString("evidence_digests"),
                rs.getString("mapping_version"),
                rs.getString("proposal_digest"),
                rs.getString("digest_version"),
                ProposalState.valueOf(rs.getString("proposal_state")),
                rs.getString("source"),
                rs.getString("question_id"),
                rs.getTimestamp("created_at").toInstant(),
                rs.getTimestamp("expires_at") == null ? null : rs.getTimestamp("expires_at").toInstant(),
                rs.getTimestamp("decided_at") == null ? null : rs.getTimestamp("decided_at").toInstant(),
                rs.getString("evidence_refs_json"),
                rs.getInt("source_evidence_revision"),
                rs.getInt("target_claim_revision"));
    }

    private static RowMapper<ConfirmationRow> confirmationMapper() {
        return (rs, n) -> new ConfirmationRow(
                rs.getLong("confirmation_id"),
                rs.getLong("user_id"),
                rs.getLong("proposal_id"),
                rs.getString("action"),
                rs.getInt("base_revision"),
                (Integer) rs.getObject("result_revision"),
                rs.getString("proposal_digest"),
                (Long) rs.getObject("claim_id"),
                rs.getTimestamp("created_at").toInstant(),
                rs.getString("confirmation_digest"),
                rs.getString("evidence_refs_json"));
    }

    private static RowMapper<ClaimRow> claimMapper() {
        return (rs, n) -> new ClaimRow(
                rs.getLong("claim_id"),
                rs.getLong("user_id"),
                rs.getString("dimension"),
                rs.getString("subject"),
                rs.getString("predicate"),
                rs.getString("object_text"),
                rs.getString("polarity"),
                EpistemicState.valueOf(rs.getString("epistemic_state")),
                ConfirmationState.valueOf(rs.getString("confirmation_state")),
                rs.getString("lifecycle_state"),
                rs.getString("evidence_ids"),
                rs.getInt("revision"),
                rs.getString("policy_version"),
                rs.getTimestamp("valid_from") == null ? null : rs.getTimestamp("valid_from").toInstant(),
                rs.getTimestamp("valid_until") == null ? null : rs.getTimestamp("valid_until").toInstant(),
                rs.getTimestamp("created_at").toInstant(),
                rs.getTimestamp("updated_at").toInstant(),
                rs.getString("value_status"),
                rs.getString("mapping_version"),
                rs.getString("canonical_predicate"),
                rs.getString("owner_scope"),
                rs.getString("target_scope"),
                rs.getString("value_type"),
                (Long) rs.getObject("supersedes_claim_id"),
                (Long) rs.getObject("proposal_id"),
                rs.getString("digest_version"),
                rs.getString("content_digest"),
                rs.getString("question_id"),
                (Long) rs.getObject("confirmation_id"));
    }

    private static RowMapper<SnapshotRow> snapshotMapper() {
        return (rs, n) -> new SnapshotRow(
                rs.getLong("snapshot_id"),
                rs.getLong("user_id"),
                rs.getInt("knowledge_revision"),
                rs.getString("purpose"),
                rs.getString("claim_ids"),
                rs.getInt("consent_version"),
                rs.getString("content_digest"),
                rs.getTimestamp("created_at").toInstant(),
                rs.getTimestamp("superseded_at") == null ? null : rs.getTimestamp("superseded_at").toInstant(),
                rs.getString("schema_version"),
                rs.getString("dictionary_version"),
                rs.getString("mapping_version"),
                rs.getString("policy_version"),
                rs.getString("digest_version"),
                rs.getString("consent_receipt_ref"),
                rs.getString("claim_revision_refs"),
                rs.getString("evidence_refs"),
                rs.getString("confirmation_refs"),
                rs.getTimestamp("as_of").toInstant(),
                rs.getTimestamp("available_at").toInstant(),
                rs.getTimestamp("expires_at") == null ? null : rs.getTimestamp("expires_at").toInstant(),
                rs.getString("stale_reason"),
                rs.getString("frozen_body"),
                rs.getString("frozen_body_digest"),
                rs.getInt("knowledge_head_at_create"));
    }

    public record EvidenceRow(
            long evidenceId, long userId, String sourceType, String purpose, String questionId,
            String contentDigest, String sourceRef, int sourceRevision, String questionnaireVersion,
            Instant occurredAt, Instant recordedAt, Instant availableAt, String digestVersion,
            String contentRef, String sensitivity, Instant revokedAt) {}

    public record ProposalRow(
            long proposalId, long userId, int baseRevision, String targetClaimKey, String dimension,
            String canonicalPredicate, String candidateJson, String evidenceIdsJson, String evidenceDigestsJson,
            String mappingVersion, String proposalDigest, String digestVersion, ProposalState proposalState,
            String source, String questionId, Instant createdAt, Instant expiresAt, Instant decidedAt,
            String evidenceRefsJson, int sourceEvidenceRevision, int targetClaimRevision) {}

    public record ConfirmationRow(
            long confirmationId, long userId, long proposalId, String action, int baseRevision,
            Integer resultRevision, String proposalDigest, Long claimId, Instant createdAt,
            String confirmationDigest, String evidenceRefsJson) {}

    public record ClaimRow(
            long claimId, long userId, String dimension, String subject, String predicate, String objectText,
            String polarity, EpistemicState epistemicState, ConfirmationState confirmationState,
            String lifecycleState, String evidenceIdsJson, int revision, String policyVersion,
            Instant validFrom, Instant validUntil, Instant createdAt, Instant updatedAt,
            String valueStatus, String mappingVersion, String canonicalPredicate, String ownerScope,
            String targetScope, String valueType, Long supersedesClaimId, Long proposalId,
            String digestVersion, String contentDigest, String questionId, Long confirmationId) {}

    public record SnapshotRow(
            long snapshotId, long userId, int knowledgeRevision, String purpose, String claimIdsJson,
            int consentVersion, String contentDigest, Instant createdAt, Instant supersededAt,
            String schemaVersion, String dictionaryVersion, String mappingVersion, String policyVersion,
            String digestVersion, String consentReceiptRef, String claimRevisionRefsJson,
            String evidenceRefsJson, String confirmationRefsJson, Instant asOf, Instant availableAt,
            Instant expiresAt, String staleReason, String frozenBody, String frozenBodyDigest,
            int knowledgeHeadAtCreate) {}

    public record IdempotencyRow(
            long userId, String operation, String key, String requestDigest, String responseJson,
            Instant recordedAt) {}

    public static String iso(Instant instant) {
        return Times.iso(instant);
    }

    public static String writeJson(Object value) {
        return Json.write(value);
    }

    public static Map<String, Object> readMap(String json) {
        return Json.readMap(json);
    }
}
