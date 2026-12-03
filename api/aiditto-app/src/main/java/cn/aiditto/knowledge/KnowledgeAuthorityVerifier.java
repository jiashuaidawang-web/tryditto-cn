package cn.aiditto.knowledge;

import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.ClaimOwnerScope;
import cn.aiditto.domain.knowledge.ConfirmationState;
import cn.aiditto.domain.knowledge.EpistemicState;
import cn.aiditto.domain.knowledge.EvidenceRef;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.KnowledgeTrust;
import cn.aiditto.domain.knowledge.OnboardingClaimMapping;
import cn.aiditto.domain.knowledge.ProposalState;
import cn.aiditto.domain.knowledge.ValueStatus;
import cn.aiditto.infra.json.Json;
import cn.aiditto.onboarding.AnswerStore;
import org.springframework.stereotype.Component;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * One authority contract for proposal confirmation and MATCH snapshot admission.
 * Chain: Evidence → Proposal → Confirmation → Claim → Snapshot.
 * A history view or a response flag is not a grant.
 */
@Component
public class KnowledgeAuthorityVerifier {
    public enum Admission {
        INCLUDE,
        SKIP
    }

    private final KnowledgeStore store;
    private final AnswerStore answers;
    private final List<EvidenceSourceVerifier> extraSources;

    public KnowledgeAuthorityVerifier(KnowledgeStore store, AnswerStore answers,
                                      List<EvidenceSourceVerifier> extraSources) {
        this.store = store;
        this.answers = answers;
        this.extraSources = extraSources == null ? List.of() : List.copyOf(extraSources);
    }

    /**
     * Current MATCH admission. Expired or not-yet-valid claims are skipped.
     * A trusted-looking claim whose lineage fails throws and must not be snapshotted.
     */
    public Admission admit(long userId, KnowledgeStore.ClaimRow claim, Instant now) {
        if (claim.userId() != userId) return Admission.SKIP;
        if (!KnowledgeTrust.trustedForMatchSnapshot(
                claim.confirmationState(), claim.epistemicState(), claim.lifecycleState(),
                claim.confirmationId(), claim.canonicalPredicate())) {
            return Admission.SKIP;
        }
        if (claim.validFrom() != null && claim.validFrom().isAfter(now)) return Admission.SKIP;
        if (claim.validUntil() != null && !claim.validUntil().isAfter(now)) return Admission.SKIP;
        verifyLineage(userId, claim, now);
        return Admission.INCLUDE;
    }

    public void verifyLineage(long userId, KnowledgeStore.ClaimRow claim, Instant now) {
        if (claim.confirmationId() == null || claim.confirmationId() <= 0) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "可信主张缺少确认记录");
        }
        KnowledgeStore.ConfirmationRow confirmation = store.findConfirmation(claim.confirmationId())
                .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "确认记录不存在"));
        if (confirmation.userId() != userId || claim.userId() != userId) {
            throw new DomainException(ErrorCode.FORBIDDEN, "确认主体与主张不一致");
        }
        if (!"CONFIRM".equalsIgnoreCase(confirmation.action())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "只有 CONFIRM 确认能支撑可信主张");
        }
        if (confirmation.claimId() == null || confirmation.claimId() != claim.claimId()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "确认记录没有绑定该主张");
        }
        if (claim.proposalId() == null || confirmation.proposalId() != claim.proposalId()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "确认记录指向了错误的提案或主张");
        }
        if (confirmation.resultRevision() == null || confirmation.resultRevision() != claim.revision()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "确认结果修订与主张修订不一致");
        }

        KnowledgeStore.ProposalRow proposal = store.findProposal(confirmation.proposalId())
                .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "确认指向的提案不存在"));
        if (proposal.userId() != userId || proposal.proposalState() != ProposalState.CONFIRMED) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案不是已确认状态");
        }
        if (!KnowledgeDigests.PROPOSAL_DIGEST_VERSION.equals(proposal.digestVersion())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案摘要版本不能进入新的可信消费");
        }
        List<EvidenceRef> refs = verifyEvidence(userId, proposal, now);
        String recomputedProposal = proposalDigest(proposal, refs);
        if (!recomputedProposal.equalsIgnoreCase(proposal.proposalDigest())
                || !recomputedProposal.equalsIgnoreCase(confirmation.proposalDigest())) {
            throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "确认与提案摘要不一致");
        }
        List<EvidenceRef> confirmationRefs = readRefs(confirmation.evidenceRefsJson(), "确认证据引用无法解析");
        if (!EvidenceRef.canonicalList(confirmationRefs).equals(EvidenceRef.canonicalList(refs))) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "确认证据引用与提案不一致");
        }
        String recomputedConfirmation = KnowledgeDigests.confirmationDigest(
                confirmation.confirmationId(), confirmation.userId(), confirmation.proposalId(),
                confirmation.action(), confirmation.baseRevision(), confirmation.resultRevision(),
                recomputedProposal, confirmation.claimId(), refs);
        if (confirmation.confirmationDigest() == null
                || !recomputedConfirmation.equalsIgnoreCase(confirmation.confirmationDigest())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "确认摘要不一致");
        }
        assertClaimMatchesProposal(claim, proposal);
        List<Long> claimEvidenceIds = EvidenceJson.readLongs(claim.evidenceIdsJson());
        List<Long> refIds = refs.stream().map(EvidenceRef::evidenceId).toList();
        if (!claimEvidenceIds.equals(refIds)) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张证据与已确认提案不一致");
        }
    }

    /** Same evidence contract ConfirmProposalFlow uses before it writes a confirmation. */
    public List<EvidenceRef> verifyEvidence(long userId, KnowledgeStore.ProposalRow proposal, Instant now) {
        List<EvidenceRef> refs = readRefs(proposal.evidenceRefsJson(), "证据引用无法解析");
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
                verifyOnboardingBody(userId, ev, ref, authoritative);
            } else {
                EvidenceSourceVerifier source = extraSources.stream()
                        .filter(s -> s.supports(ev.sourceType()))
                        .findFirst()
                        .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据来源不可核验"));
                source.verify(userId, ev, ref, now);
            }
        }
        return refs;
    }

    private void verifyOnboardingBody(long userId, KnowledgeStore.EvidenceRow ev, EvidenceRef ref,
                                      Map<String, Object> authoritative) {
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
    }

    /**
     * Stored dependency revisions are immutable. Refreshing the knowledge head does not retarget them.
     * {@code targetClaimRevision == 0} means no ACTIVE claim for this question may exist.
     * A positive value must still be the ACTIVE claim revision.
     */
    public void assertDependenciesCurrent(long userId, KnowledgeStore.ProposalRow proposal, List<EvidenceRef> refs) {
        if (proposal.sourceEvidenceRevision() < 1) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案缺少来源修订绑定");
        }
        if (proposal.targetClaimRevision() < 0) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案目标修订非法");
        }
        for (EvidenceRef ref : refs) {
            if (ref.sourceRevision() != proposal.sourceEvidenceRevision()) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "来源修订与证据引用不一致");
            }
            Optional<KnowledgeStore.EvidenceRow> latest = store.findLatestEvidence(
                    userId, ref.sourceType(), ref.sourceRef());
            if (latest.isEmpty()
                    || latest.get().revokedAt() != null
                    || latest.get().sourceRevision() != proposal.sourceEvidenceRevision()
                    || latest.get().evidenceId() != ref.evidenceId()) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "来源修订已变化");
            }
        }
        Optional<KnowledgeStore.ClaimRow> active = activeTarget(userId, proposal);
        if (proposal.targetClaimRevision() == 0) {
            if (active.isPresent()) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "目标知识已变化，不能仅刷新修订头后确认");
            }
            return;
        }
        if (active.isEmpty() || active.get().revision() != proposal.targetClaimRevision()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "目标知识已变化，不能仅刷新修订头后确认");
        }
    }

    /**
     * v5 proposals bind each evidence ref's own source revision.
     * Refs are not required to share {@code proposal.sourceEvidenceRevision}.
     */
    public void assertPerEvidenceDependencies(long userId, KnowledgeStore.ProposalRow proposal, List<EvidenceRef> refs) {
        if (proposal.targetClaimRevision() < 0) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案目标修订非法");
        }
        if (refs == null || refs.isEmpty()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "提案缺少成对证据引用");
        }
        for (EvidenceRef ref : refs) {
            if (ref.sourceRevision() < 1) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据来源修订非法");
            }
            Optional<KnowledgeStore.EvidenceRow> latest = store.findLatestEvidence(
                    userId, ref.sourceType(), ref.sourceRef());
            if (latest.isEmpty()
                    || latest.get().revokedAt() != null
                    || latest.get().sourceRevision() != ref.sourceRevision()
                    || latest.get().evidenceId() != ref.evidenceId()) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "来源修订已变化");
            }
        }
        Optional<KnowledgeStore.ClaimRow> active = activeTarget(userId, proposal);
        if (proposal.targetClaimRevision() == 0) {
            if (active.isPresent()) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "目标知识已变化，不能仅刷新修订头后确认");
            }
            return;
        }
        if (active.isEmpty() || active.get().revision() != proposal.targetClaimRevision()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "目标知识已变化，不能仅刷新修订头后确认");
        }
    }

    public static String proposalDigest(KnowledgeStore.ProposalRow proposal, List<EvidenceRef> refs) {
        return KnowledgeDigests.proposalDigest(
                proposal.proposalId(), proposal.userId(),
                proposal.targetClaimKey(), proposal.dimension(), proposal.canonicalPredicate(),
                proposal.candidateJson(), refs, proposal.mappingVersion(),
                proposal.sourceEvidenceRevision(), proposal.targetClaimRevision());
    }

    private Optional<KnowledgeStore.ClaimRow> activeTarget(long userId, KnowledgeStore.ProposalRow proposal) {
        if (proposal.questionId() != null && !proposal.questionId().isBlank()) {
            return store.findActiveClaimByQuestion(userId, proposal.questionId());
        }
        return store.findActiveClaimByPredicate(userId, proposal.dimension(), proposal.canonicalPredicate());
    }

    private static void assertClaimMatchesProposal(
            KnowledgeStore.ClaimRow claim, KnowledgeStore.ProposalRow proposal) {
        if (!KnowledgeDigests.CLAIM_DIGEST_VERSION.equals(claim.digestVersion())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张摘要版本已过期");
        }
        if (!OnboardingClaimMapping.MAPPING_VERSION.equals(claim.mappingVersion())
                || !OnboardingClaimMapping.MAPPING_VERSION.equals(proposal.mappingVersion())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张映射版本不符合合同");
        }
        Map<String, Object> candidate = Json.readMap(proposal.candidateJson());
        String expectedObject = Json.write(candidate.get("value"));
        if (!expectedObject.equals(claim.objectText())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张正文与已确认提案不一致");
        }
        if (!proposal.dimension().equals(claim.dimension())
                || !proposal.canonicalPredicate().equals(claim.canonicalPredicate())
                || !proposal.canonicalPredicate().equals(claim.predicate())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张谓词与已确认提案不一致");
        }
        if (!text(candidate.get("ownerScope")).equals(claim.ownerScope())
                || !text(candidate.get("targetScope")).equals(claim.targetScope())
                || !text(candidate.get("valueStatus")).equals(claim.valueStatus())
                || !text(candidate.get("epistemicState")).equals(claim.epistemicState().name())
                || !text(candidate.get("polarity")).equals(claim.polarity())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张作用域或值状态与已确认提案不一致");
        }
        ValueStatus valueStatus;
        try {
            valueStatus = ValueStatus.valueOf(claim.valueStatus());
            ClaimOwnerScope.valueOf(claim.ownerScope());
        } catch (IllegalArgumentException e) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张作用域或值状态非法");
        }
        if (valueStatus != ValueStatus.KNOWN && valueStatus != ValueStatus.NO_PREFERENCE) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "该值状态不能进入匹配快照");
        }
        if (claim.targetScope() == null || claim.targetScope().isBlank()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张缺少目标作用域");
        }
        if (claim.confirmationState() != ConfirmationState.USER_CONFIRMED) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张不是用户确认状态");
        }
        if (claim.epistemicState() != EpistemicState.OBSERVED && claim.epistemicState() != EpistemicState.INFERRED) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张认识状态不能进入匹配快照");
        }
        String contentDigest = KnowledgeDigests.sha256Hex(
                KnowledgeDigests.CLAIM_DIGEST_VERSION + "\n" + proposal.candidateJson());
        if (claim.contentDigest() == null || !contentDigest.equalsIgnoreCase(claim.contentDigest())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张正文摘要与已确认提案不一致");
        }
        OnboardingClaimMapping.spec(claim.questionId()).ifPresent(spec -> {
            if (!spec.ownerScope().name().equals(claim.ownerScope())
                    || !spec.targetScope().equals(claim.targetScope())
                    || !spec.canonicalPredicate().equals(claim.canonicalPredicate())) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "主张作用域不符合映射合同");
            }
        });
    }

    private static List<EvidenceRef> readRefs(String json, String message) {
        try {
            return EvidenceJson.read(json);
        } catch (RuntimeException e) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, message);
        }
    }

    private static String text(Object value) {
        return value == null ? "" : String.valueOf(value).trim();
    }
}
