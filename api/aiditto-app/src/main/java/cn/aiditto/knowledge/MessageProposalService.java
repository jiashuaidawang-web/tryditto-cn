package cn.aiditto.knowledge;

import cn.aiditto.ditto.DittoMessageEvidenceSource;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.EvidenceRef;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.OnboardingClaimMapping;
import cn.aiditto.domain.knowledge.ProposalState;
import cn.aiditto.infra.json.Json;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Turns one real user message into an UNCONFIRMED proposal.
 * Never writes USER_CONFIRMED or an active claim.
 */
@Service
public class MessageProposalService {
    private final KnowledgeStore store;

    public MessageProposalService(KnowledgeStore store) {
        this.store = store;
    }

    public Optional<Long> createUnconfirmed(
            long userId, String sessionId, long messageId, int messageSequence, String messageText,
            String questionId, Object value, Instant now) {
        var mapped = OnboardingClaimMapping.mapAnswer(questionId, value);
        if (!mapped.createsCandidate() || mapped.canonicalPredicate() == null) return Optional.empty();
        store.ensureRevisionHead(userId, now);
        String sourceRef = Long.toString(messageId);
        String digest = KnowledgeDigests.evidenceDigest(
                userId, DittoMessageEvidenceSource.SOURCE_TYPE, sourceRef, messageSequence,
                DittoMessageEvidenceSource.QUESTIONNAIRE_VERSION, questionId, messageText);
        long evidenceId = KnowledgeDigests.stableId(
                Long.toString(userId), DittoMessageEvidenceSource.SOURCE_TYPE, sourceRef, Integer.toString(messageSequence));
        var existingEvidence = store.findEvidence(evidenceId);
        if (existingEvidence.isPresent()) {
            if (existingEvidence.get().userId() != userId
                    || !existingEvidence.get().contentDigest().equalsIgnoreCase(digest)) {
                throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT, "同消息证据正文冲突");
            }
        } else {
            store.insertEvidence(new KnowledgeStore.EvidenceRow(
                    evidenceId, userId, DittoMessageEvidenceSource.SOURCE_TYPE,
                    DittoMessageEvidenceSource.PURPOSE, questionId, digest, sourceRef, messageSequence,
                    DittoMessageEvidenceSource.QUESTIONNAIRE_VERSION, now, now, now,
                    KnowledgeDigests.EVIDENCE_DIGEST_VERSION, sessionId, "STANDARD", null));
        }
        int targetRevision = store.findActiveClaimByQuestion(userId, questionId)
                .map(KnowledgeStore.ClaimRow::revision).orElse(0);
        if (targetRevision > 0) {
            KnowledgeStore.ClaimRow active = store.findActiveClaimByQuestion(userId, questionId).orElseThrow();
            if (Json.write(mapped.value()).equals(active.objectText())) return Optional.empty();
        }
        String claimKey = mapped.dimension().name() + "|" + mapped.canonicalPredicate();
        Map<String, Object> candidate = new LinkedHashMap<>();
        candidate.put("dimension", mapped.dimension().name());
        candidate.put("canonicalPredicate", mapped.canonicalPredicate());
        candidate.put("ownerScope", mapped.ownerScope().name());
        candidate.put("targetScope", mapped.targetScope());
        candidate.put("valueType", mapped.valueType());
        candidate.put("valueStatus", mapped.valueStatus().name());
        candidate.put("epistemicState", mapped.epistemicState().name());
        candidate.put("polarity", mapped.polarity());
        candidate.put("value", mapped.value());
        candidate.put("questionId", questionId);
        candidate.put("mappingVersion", OnboardingClaimMapping.MAPPING_VERSION);
        String candidateCanonical = Json.canonicalWrite(candidate);
        EvidenceRef ref = new EvidenceRef(
                evidenceId, userId, DittoMessageEvidenceSource.SOURCE_TYPE, sourceRef, messageSequence,
                DittoMessageEvidenceSource.QUESTIONNAIRE_VERSION, digest,
                KnowledgeDigests.EVIDENCE_DIGEST_VERSION, DittoMessageEvidenceSource.PURPOSE);
        List<EvidenceRef> refs = List.of(ref);
        long proposalId = KnowledgeDigests.stableId(
                Long.toString(userId), "DITTO_PROPOSAL", claimKey, Long.toString(messageId));
        String proposalDigest = KnowledgeDigests.proposalDigestPerEvidence(
                proposalId, userId, claimKey, mapped.dimension().name(), mapped.canonicalPredicate(),
                candidateCanonical, refs, OnboardingClaimMapping.MAPPING_VERSION, targetRevision);
        var existing = store.findProposal(proposalId);
        if (existing.isPresent()) {
            if (existing.get().userId() != userId || !existing.get().proposalDigest().equalsIgnoreCase(proposalDigest)) {
                throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT, "同提案正文冲突");
            }
            return Optional.of(proposalId);
        }
        var pending = store.findPendingByKey(userId, claimKey);
        if (pending.isPresent() && pending.get().proposalDigest().equalsIgnoreCase(proposalDigest)) {
            return Optional.of(pending.get().proposalId());
        }
        int baseRevision = store.currentRevision(userId);
        store.insertProposal(new KnowledgeStore.ProposalRow(
                proposalId, userId, baseRevision, claimKey, mapped.dimension().name(),
                mapped.canonicalPredicate(), candidateCanonical,
                Json.write(List.of(evidenceId)), Json.write(List.of(digest)),
                OnboardingClaimMapping.MAPPING_VERSION, proposalDigest,
                KnowledgeDigests.PROPOSAL_DIGEST_VERSION_V5, ProposalState.PENDING,
                "DITTO_CONVERSATION", questionId, now, null, null,
                EvidenceJson.write(refs), messageSequence, targetRevision));
        return Optional.of(proposalId);
    }
}
