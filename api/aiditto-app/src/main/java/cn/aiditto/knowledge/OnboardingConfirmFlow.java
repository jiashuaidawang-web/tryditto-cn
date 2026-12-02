package cn.aiditto.knowledge;

import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.OnboardingClaimMapping;
import cn.aiditto.domain.knowledge.ProposalState;
import cn.aiditto.domain.questionnaire.QuestionCatalog;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import cn.aiditto.onboarding.AnswerStore;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Deterministic onboarding → evidence → knowledge proposal flow.
 * No LLM. Candidates remain UNCONFIRMED until ConfirmProposalFlow.
 */
@Service
public class OnboardingConfirmFlow {
    public static final String SOURCE_TYPE = "ONBOARDING_ANSWER";
    public static final String PURPOSE_SELF_KNOWLEDGE = "SELF_KNOWLEDGE";

    private final AnswerStore answers;
    private final QuestionCatalog catalog;
    private final KnowledgeStore store;
    private final Clock clock;

    public OnboardingConfirmFlow(AnswerStore answers, QuestionCatalog catalog, KnowledgeStore store, Clock clock) {
        this.answers = answers;
        this.catalog = catalog;
        this.store = store;
        this.clock = clock;
    }

    /** Ingest all current authoritative answers for the subject (caller holds UserLock). */
    @Transactional
    public Map<String, Object> ingestAuthoritativeAnswers(long userId) {
        Instant now = Times.millis(clock.instant());
        store.ensureRevisionHead(userId, now);
        int baseRevision = store.currentRevision(userId);
        Map<String, Object> answersMap = answers.load(userId);
        int evidenceUpserts = 0;
        int proposalsCreated = 0;
        int evidenceOnly = 0;
        List<Long> proposalIds = new ArrayList<>();

        for (Map.Entry<String, Object> entry : answersMap.entrySet()) {
            String questionId = entry.getKey();
            if (catalog.isFlag(questionId)) continue;
            Object value = entry.getValue();
            IngestOne one = ingestOne(userId, questionId, value, baseRevision, now);
            if (one.evidenceWritten()) evidenceUpserts++;
            if (one.proposalId() != null) {
                proposalsCreated++;
                proposalIds.add(one.proposalId());
            } else if (one.evidenceWritten()) {
                evidenceOnly++;
            }
        }

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("userId", userId);
        out.put("baseRevision", baseRevision);
        out.put("mappingVersion", OnboardingClaimMapping.MAPPING_VERSION);
        out.put("evidenceUpserts", evidenceUpserts);
        out.put("proposalsCreated", proposalsCreated);
        out.put("evidenceOnlyWithoutCandidate", evidenceOnly);
        out.put("proposalIds", proposalIds);
        return out;
    }

    private IngestOne ingestOne(long userId, String questionId, Object value, int baseRevision, Instant now) {
        String contentCanonical = Json.write(value);
        String sourceRef = "onboarding_answer:" + questionId;
        var latest = store.findLatestEvidence(userId, SOURCE_TYPE, sourceRef);
        int sourceRevision = latest.map(e -> e.sourceRevision()).orElse(1);
        String digest = KnowledgeDigests.evidenceDigest(
                userId, SOURCE_TYPE, sourceRef, sourceRevision,
                OnboardingClaimMapping.QUESTIONNAIRE_VERSION, questionId, contentCanonical);
        long evidenceId = KnowledgeDigests.stableId(
                Long.toString(userId), SOURCE_TYPE, sourceRef, Integer.toString(sourceRevision));

        boolean evidenceWritten = false;
        if (latest.isPresent()) {
            KnowledgeStore.EvidenceRow prior = latest.get();
            if (prior.userId() != userId) {
                throw new DomainException(ErrorCode.FORBIDDEN, "证据主体不匹配");
            }
            if (prior.contentDigest().equalsIgnoreCase(digest)) {
                evidenceId = prior.evidenceId();
            } else {
                // Content changed: new source revision (preserve history). Never overwrite.
                sourceRevision = prior.sourceRevision() + 1;
                digest = KnowledgeDigests.evidenceDigest(
                        userId, SOURCE_TYPE, sourceRef, sourceRevision,
                        OnboardingClaimMapping.QUESTIONNAIRE_VERSION, questionId, contentCanonical);
                evidenceId = KnowledgeDigests.stableId(
                        Long.toString(userId), SOURCE_TYPE, sourceRef, Integer.toString(sourceRevision));
                var byId = store.findEvidence(evidenceId);
                if (byId.isPresent() && !byId.get().contentDigest().equalsIgnoreCase(digest)) {
                    throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT,
                            "同证据 ID 内容冲突，拒绝覆盖");
                }
                if (byId.isEmpty()) {
                    insertEvidence(userId, evidenceId, questionId, sourceRef, sourceRevision, digest, contentCanonical, now);
                    evidenceWritten = true;
                }
            }
        } else {
            var byId = store.findEvidence(evidenceId);
            if (byId.isPresent()) {
                if (byId.get().userId() != userId) {
                    throw new DomainException(ErrorCode.FORBIDDEN, "证据主体不匹配");
                }
                if (!byId.get().contentDigest().equalsIgnoreCase(digest)) {
                    throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT,
                            "同证据 ID 内容冲突，拒绝覆盖");
                }
            } else {
                insertEvidence(userId, evidenceId, questionId, sourceRef, sourceRevision, digest, contentCanonical, now);
                evidenceWritten = true;
            }
        }

        var mapped = OnboardingClaimMapping.mapAnswer(questionId, value);
        if (!mapped.createsCandidate()) {
            return new IngestOne(evidenceWritten, null);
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

        long proposalId = KnowledgeDigests.stableId(
                Long.toString(userId), "PROPOSAL", claimKey, digest, Integer.toString(sourceRevision));
        List<Long> evidenceIds = List.of(evidenceId);
        List<String> evidenceDigests = List.of(digest.toLowerCase());
        String proposalDigest = KnowledgeDigests.proposalDigest(
                proposalId, userId, baseRevision, claimKey, mapped.dimension().name(),
                mapped.canonicalPredicate(), candidateCanonical, evidenceIds, evidenceDigests,
                OnboardingClaimMapping.MAPPING_VERSION);

        var existingProposal = store.findProposal(proposalId);
        if (existingProposal.isPresent()) {
            KnowledgeStore.ProposalRow prior = existingProposal.get();
            if (prior.userId() != userId) {
                throw new DomainException(ErrorCode.FORBIDDEN, "提案主体不匹配");
            }
            if (!prior.proposalDigest().equalsIgnoreCase(proposalDigest)) {
                throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT, "同提案 ID 正文冲突");
            }
            return new IngestOne(evidenceWritten, proposalId);
        }

        var pending = store.findPendingByKey(userId, claimKey);
        if (pending.isPresent() && pending.get().proposalDigest().equalsIgnoreCase(proposalDigest)) {
            return new IngestOne(evidenceWritten, pending.get().proposalId());
        }

        store.supersedePendingExcept(userId, claimKey, proposalId, now);
        store.insertProposal(new KnowledgeStore.ProposalRow(
                proposalId, userId, baseRevision, claimKey, mapped.dimension().name(),
                mapped.canonicalPredicate(), candidateCanonical,
                Json.write(evidenceIds), Json.write(evidenceDigests),
                OnboardingClaimMapping.MAPPING_VERSION, proposalDigest,
                KnowledgeDigests.PROPOSAL_DIGEST_VERSION, ProposalState.PENDING,
                "ONBOARDING_CONFIRM_FLOW", questionId, now, null, null));
        return new IngestOne(evidenceWritten, proposalId);
    }

    private void insertEvidence(
            long userId, long evidenceId, String questionId, String sourceRef, int sourceRevision,
            String digest, String contentCanonical, Instant now) {
        String sensitivity = catalog.isSensitive(questionId) ? "SENSITIVE" : "STANDARD";
        // For sensitive answers store digest-only content_ref pointer, not plaintext in evidence table.
        String contentRef = "SENSITIVE".equals(sensitivity)
                ? "enc:onboarding_answer:" + questionId + ":rev:" + sourceRevision
                : contentCanonical;
        store.insertEvidence(new KnowledgeStore.EvidenceRow(
                evidenceId, userId, SOURCE_TYPE, PURPOSE_SELF_KNOWLEDGE, questionId, digest,
                sourceRef, sourceRevision, OnboardingClaimMapping.QUESTIONNAIRE_VERSION,
                now, now, now, KnowledgeDigests.EVIDENCE_DIGEST_VERSION, contentRef, sensitivity, null));
    }

    private record IngestOne(boolean evidenceWritten, Long proposalId) {}
}
