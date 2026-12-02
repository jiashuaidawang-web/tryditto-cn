package cn.aiditto.knowledge;

import cn.aiditto.account.UserLock;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.ConfirmationState;
import cn.aiditto.domain.knowledge.EpistemicState;
import cn.aiditto.domain.knowledge.EvidenceRef;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.KnowledgeTrust;
import cn.aiditto.domain.knowledge.ProposalState;
import cn.aiditto.domain.knowledge.ValueStatus;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import cn.aiditto.onboarding.AnswerStore;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * User confirmation / rejection of knowledge proposals.
 * Server recomputes digests; client confirmed=true is never trusted.
 * v3 proposals bind {@link EvidenceRef} pairs. Older digest versions fail closed.
 */
@Service
public class ConfirmProposalFlow {
    private final KnowledgeStore store;
    private final AnswerStore answers;
    private final UserLock userLock;
    private final Clock clock;
    private volatile boolean failBeforeCommitForTest;
    private volatile boolean failAfterWritesForTest;

    public ConfirmProposalFlow(KnowledgeStore store, AnswerStore answers, UserLock userLock, Clock clock) {
        this.store = store;
        this.answers = answers;
        this.userLock = userLock;
        this.clock = clock;
    }

    /** IT hook — throws after durable writes so the transaction rollback is observable. */
    public void armFailBeforeCommitOnceForTest() {
        failBeforeCommitForTest = true;
    }

    /** IT hook — same post-write failure point as {@link #armFailBeforeCommitOnceForTest()}. */
    public void armFailAfterWritesForTest() {
        failAfterWritesForTest = true;
    }

    @Transactional
    public Map<String, Object> confirm(long userId, long proposalId, int baseRevision,
                                       String proposalDigest, String idempotencyKey) {
        return decide(userId, proposalId, baseRevision, proposalDigest, idempotencyKey, true);
    }

    @Transactional
    public Map<String, Object> reject(long userId, long proposalId, int baseRevision,
                                      String proposalDigest, String idempotencyKey) {
        return decide(userId, proposalId, baseRevision, proposalDigest, idempotencyKey, false);
    }

    private Map<String, Object> decide(long userId, long proposalId, int baseRevision,
                                       String proposalDigest, String idempotencyKey, boolean confirm) {
        if (idempotencyKey == null || idempotencyKey.isBlank() || idempotencyKey.length() > 128) {
            throw DomainException.invalid("Idempotency-Key", "幂等键必填且长度 1–128");
        }
        if (proposalDigest == null || !proposalDigest.matches("(?i)^[0-9a-f]{64}$")) {
            throw DomainException.invalid("proposalDigest", "提案摘要必须是 64 位十六进制");
        }
        if (userLock.lock(userId) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }
        store.requireWritableAccount(userId);

        String operation = confirm ? "CONFIRM_PROPOSAL" : "REJECT_PROPOSAL";
        String requestDigest = KnowledgeDigests.confirmRequestDigest(
                confirm ? "CONFIRM" : "REJECT", proposalId, baseRevision, proposalDigest);

        var existingIdem = store.findIdempotency(userId, operation, idempotencyKey);
        if (existingIdem.isPresent()) {
            if (!existingIdem.get().requestDigest().equalsIgnoreCase(requestDigest)) {
                throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
            }
            return Json.readMap(existingIdem.get().responseJson());
        }

        KnowledgeStore.ProposalRow proposal = store.findProposal(proposalId)
                .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到提案"));
        if (proposal.userId() != userId) {
            throw new DomainException(ErrorCode.NOT_FOUND, "找不到提案");
        }
        if (!KnowledgeDigests.PROPOSAL_DIGEST_VERSION.equals(proposal.digestVersion())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案摘要版本已过期");
        }
        if (proposal.proposalState() != ProposalState.PENDING) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案已不是待确认状态");
        }
        Instant now = Times.millis(clock.instant());
        if (proposal.expiresAt() != null && !proposal.expiresAt().isAfter(now)) {
            store.updateProposalState(proposalId, ProposalState.EXPIRED, now);
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案已过期");
        }

        int current = store.currentRevision(userId);
        if (baseRevision != current || proposal.baseRevision() > current) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "知识修订已过期");
        }

        List<EvidenceRef> refs = verifiedRefs(userId, proposal, now);
        String recomputed = KnowledgeDigests.proposalDigest(
                proposal.proposalId(), proposal.userId(),
                proposal.targetClaimKey(), proposal.dimension(), proposal.canonicalPredicate(),
                proposal.candidateJson(), refs, proposal.mappingVersion());
        if (!recomputed.equalsIgnoreCase(proposalDigest)
                || !recomputed.equalsIgnoreCase(proposal.proposalDigest())) {
            throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH);
        }

        long confirmationId = KnowledgeDigests.stableId(
                Long.toString(userId), operation, Long.toString(proposalId), requestDigest);
        Integer resultRevision = null;
        Long claimId = null;
        List<Long> evidenceIds = refs.stream().map(EvidenceRef::evidenceId).toList();

        if (confirm) {
            resultRevision = store.bumpRevision(userId, current, now);
            if (resultRevision < 0) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "并发修订冲突");
            }
            Map<String, Object> candidate = Json.readMap(proposal.candidateJson());
            EpistemicState epistemic = EpistemicState.valueOf(String.valueOf(candidate.get("epistemicState")));
            ConfirmationState confirmation = ConfirmationState.USER_CONFIRMED;
            if (!KnowledgeTrust.trustedForMatching(confirmation, epistemic)) {
                throw new DomainException(ErrorCode.VALIDATION, "该候选不能成为可信匹配知识");
            }
            store.supersedeActiveClaims(userId, proposal.dimension(), proposal.canonicalPredicate(), now);
            // Other claim keys stay PENDING when their evidence is still valid.
            store.supersedePendingExcept(userId, proposal.targetClaimKey(), proposalId, now);
            claimId = KnowledgeDigests.stableId(
                    Long.toString(userId), "CLAIM", proposal.targetClaimKey(), Integer.toString(resultRevision));
            String objectText = Json.write(candidate.get("value"));
            String contentDigest = KnowledgeDigests.sha256Hex(
                    KnowledgeDigests.CLAIM_DIGEST_VERSION + "\n" + proposal.candidateJson());
            store.insertClaim(new KnowledgeStore.ClaimRow(
                    claimId, userId, proposal.dimension(), "SELF", proposal.canonicalPredicate(),
                    objectText, String.valueOf(candidate.getOrDefault("polarity", "AFFIRMS")),
                    epistemic, confirmation, "ACTIVE", Json.write(evidenceIds), resultRevision,
                    "knowledge-policy-1", now, null, now, now,
                    String.valueOf(candidate.getOrDefault("valueStatus", ValueStatus.KNOWN.name())),
                    proposal.mappingVersion(), proposal.canonicalPredicate(),
                    String.valueOf(candidate.getOrDefault("ownerScope", "SELF")),
                    String.valueOf(candidate.getOrDefault("targetScope", "SELF")),
                    String.valueOf(candidate.getOrDefault("valueType", "TEXT")),
                    null, proposalId, KnowledgeDigests.CLAIM_DIGEST_VERSION, contentDigest,
                    proposal.questionId(), confirmationId));
            store.updateProposalState(proposalId, ProposalState.CONFIRMED, now);
            store.supersedeLiveSnapshots(userId, "MATCH", now, "KNOWLEDGE_REVISED");
        } else {
            store.updateProposalState(proposalId, ProposalState.REJECTED, now);
        }

        String confirmationDigest = KnowledgeDigests.confirmationDigest(
                confirmationId, userId, proposalId, confirm ? "CONFIRM" : "REJECT",
                baseRevision, resultRevision, recomputed, claimId, refs);
        store.insertConfirmation(new KnowledgeStore.ConfirmationRow(
                confirmationId, userId, proposalId, confirm ? "CONFIRM" : "REJECT",
                baseRevision, resultRevision, recomputed.toLowerCase(Locale.ROOT), claimId, now,
                confirmationDigest, EvidenceJson.write(refs)));
        if (confirm) {
            store.updateClaimConfirmationId(claimId, userId, confirmationId, now);
        }

        // After bump + claim + confirmation + proposal update, so a forced failure rolls them back.
        maybeFailAfterWrites();

        Map<String, Object> body = new LinkedHashMap<>();
        body.put("proposalId", proposalId);
        body.put("action", confirm ? "CONFIRM" : "REJECT");
        body.put("confirmationId", confirmationId);
        body.put("baseRevision", baseRevision);
        body.put("resultRevision", resultRevision);
        body.put("claimId", claimId);
        body.put("proposalDigest", recomputed.toLowerCase(Locale.ROOT));
        body.put("confirmationDigest", confirmationDigest);
        body.put("confirmationState", confirm
                ? ConfirmationState.USER_CONFIRMED.name()
                : ConfirmationState.USER_REJECTED.name());
        store.saveIdempotency(userId, operation, idempotencyKey, requestDigest, Json.write(body), now);
        return body;
    }

    private List<EvidenceRef> verifiedRefs(long userId, KnowledgeStore.ProposalRow proposal, Instant now) {
        List<EvidenceRef> refs;
        try {
            refs = EvidenceJson.read(proposal.evidenceRefsJson());
        } catch (RuntimeException e) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据引用无法解析");
        }
        if (refs.isEmpty()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案缺少成对证据引用");
        }
        List<Long> ids = EvidenceJson.readLongs(proposal.evidenceIdsJson());
        List<String> digests = Json.readStringList(proposal.evidenceDigestsJson());
        if (ids.size() != refs.size() || digests.size() != refs.size()) {
            throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "证据引用与摘要长度不一致");
        }
        Map<String, Object> authoritative = answers.load(userId);
        for (int i = 0; i < refs.size(); i++) {
            EvidenceRef ref = refs.get(i);
            if (ref.evidenceId() != ids.get(i) || !ref.contentDigest().equalsIgnoreCase(digests.get(i).trim())) {
                throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "证据编号与摘要未成对");
            }
            KnowledgeStore.EvidenceRow ev = store.findEvidence(ref.evidenceId())
                    .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据缺失"));
            if (ev.userId() != userId || ref.ownerId() != userId) {
                throw new DomainException(ErrorCode.FORBIDDEN, "禁止跨用户绑定证据");
            }
            if (ev.revokedAt() != null) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据已失效");
            }
            if (ev.availableAt() != null && ev.availableAt().isAfter(now)) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据尚未可用");
            }
            if (!KnowledgeDigests.EVIDENCE_DIGEST_VERSION.equals(ev.digestVersion())
                    || !KnowledgeDigests.EVIDENCE_DIGEST_VERSION.equals(ref.digestVersion())) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据摘要版本已过期");
            }
            if (!ev.contentDigest().equalsIgnoreCase(ref.contentDigest())) {
                throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "证据摘要不匹配");
            }
            if (!ev.sourceType().equals(ref.sourceType())
                    || !ev.sourceRef().equals(ref.sourceRef())
                    || ev.sourceRevision() != ref.sourceRevision()) {
                throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "证据来源与引用不一致");
            }
            if (OnboardingConfirmFlow.SOURCE_TYPE.equals(ev.sourceType())) {
                if (ev.questionId() == null || !authoritative.containsKey(ev.questionId())) {
                    throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "权威答案已变更或删除");
                }
                String canonical = Json.write(authoritative.get(ev.questionId()));
                String recomputedEvidence = KnowledgeDigests.evidenceDigest(
                        userId, ev.sourceType(), ev.sourceRef(), ev.sourceRevision(),
                        ev.questionnaireVersion(), ev.questionId(), canonical);
                if (!recomputedEvidence.equalsIgnoreCase(ev.contentDigest())
                        || !recomputedEvidence.equalsIgnoreCase(ref.contentDigest())) {
                    throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "证据与权威答案不一致");
                }
            } else {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据来源不可核验");
            }
        }
        return refs;
    }

    private void maybeFailAfterWrites() {
        if (failBeforeCommitForTest || failAfterWritesForTest) {
            failBeforeCommitForTest = false;
            failAfterWritesForTest = false;
            throw new IllegalStateException("forced knowledge confirm failure for IT");
        }
    }
}
