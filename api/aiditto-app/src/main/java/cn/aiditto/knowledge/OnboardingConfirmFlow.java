package cn.aiditto.knowledge;

import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.EvidenceCollectionPolicy;
import cn.aiditto.domain.knowledge.EvidenceRef;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.OnboardingClaimMapping;
import cn.aiditto.domain.knowledge.ProposalState;
import cn.aiditto.domain.knowledge.ValueStatus;
import cn.aiditto.domain.questionnaire.QuestionCatalog;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import cn.aiditto.onboarding.AnswerStore;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * Deterministic onboarding → evidence → knowledge proposal flow.
 * No LLM. Candidates remain UNCONFIRMED until ConfirmProposalFlow.
 * Answer changes revoke prior evidence and do not revive old USER_CONFIRMED claims.
 */
@Service
public class OnboardingConfirmFlow {
    public static final String SOURCE_TYPE = "ONBOARDING_ANSWER";
    public static final String PURPOSE_SELF_KNOWLEDGE = "SELF_KNOWLEDGE";
    private static final String SOURCE_PREFIX = "onboarding_answer:";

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
        Map<String, Object> answersMap = answers.load(userId);
        Set<String> suppressed = revokeStaleEvidence(userId, answersMap, now);

        int evidenceUpserts = 0;
        int proposalsCreated = 0;
        int evidenceOnly = 0;
        List<Long> proposalIds = new ArrayList<>();

        for (Map.Entry<String, Object> entry : answersMap.entrySet()) {
            String questionId = entry.getKey();
            if (catalog.isFlag(questionId)) continue;
            if (!EvidenceCollectionPolicy.collects(questionId)) continue;
            if (EvidenceCollectionPolicy.isContactOrOps(questionId)) continue;
            if (suppressed.contains(questionId)) continue;
            IngestOne one = ingestOne(userId, questionId, entry.getValue(), now);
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
        out.put("baseRevision", store.currentRevision(userId));
        out.put("mappingVersion", OnboardingClaimMapping.MAPPING_VERSION);
        out.put("evidenceUpserts", evidenceUpserts);
        out.put("proposalsCreated", proposalsCreated);
        out.put("evidenceOnlyWithoutCandidate", evidenceOnly);
        out.put("proposalIds", proposalIds);
        return out;
    }

    /**
     * Deleted answers, contact/ops rows, and hobby branches whose hobby is no longer picked.
     * Returns question ids that must not grow a replacement evidence row in this pass.
     */
    private Set<String> revokeStaleEvidence(long userId, Map<String, Object> answersMap, Instant now) {
        List<KnowledgeStore.EvidenceRow> live = store.listLiveEvidence(userId, SOURCE_TYPE);
        Set<String> known = new LinkedHashSet<>(answersMap.keySet());
        Set<String> revoke = new LinkedHashSet<>();
        for (KnowledgeStore.EvidenceRow ev : live) {
            String questionId = questionIdOf(ev);
            if (questionId == null) continue;
            known.add(questionId);
            boolean missing = !answersMap.containsKey(questionId);
            boolean excluded = !EvidenceCollectionPolicy.collects(questionId)
                    || EvidenceCollectionPolicy.isContactOrOps(questionId);
            if (missing || excluded) revoke.add(questionId);
        }
        List<String> picked = answersMap.containsKey("hobbies")
                ? stringList(answersMap.get("hobbies"))
                : List.of();
        List<String> staleBranches = catalog.staleBranchKeys(picked, known);
        revoke.addAll(staleBranches);
        for (String questionId : revoke) {
            invalidateQuestion(userId, questionId, "REVOKED", now);
        }
        return new HashSet<>(revoke);
    }

    private IngestOne ingestOne(long userId, String questionId, Object value, Instant now) {
        String contentCanonical = Json.write(value);
        String sourceRef = SOURCE_PREFIX + questionId;
        var mapped = OnboardingClaimMapping.mapAnswer(questionId, value);
        boolean withheld = mapped.valueStatus() == ValueStatus.WITHHELD;
        var latest = store.findLatestEvidence(userId, SOURCE_TYPE, sourceRef);

        boolean evidenceWritten = false;
        int sourceRevision;
        String digest;
        long evidenceId;
        boolean reusable = latest.isPresent()
                && latest.get().revokedAt() == null
                && latest.get().userId() == userId
                && digestAt(userId, sourceRef, latest.get().sourceRevision(), questionId, contentCanonical)
                .equalsIgnoreCase(latest.get().contentDigest());
        if (reusable) {
            sourceRevision = latest.get().sourceRevision();
            digest = latest.get().contentDigest().toLowerCase(Locale.ROOT);
            evidenceId = latest.get().evidenceId();
        } else {
            // Content change, withheld replacement, or a previously revoked row. Never un-revoke.
            invalidateQuestion(userId, questionId, withheld ? "REVOKED" : "SUPERSEDED", now);
            sourceRevision = latest.map(e -> e.sourceRevision() + 1).orElse(1);
            digest = digestAt(userId, sourceRef, sourceRevision, questionId, contentCanonical);
            evidenceId = KnowledgeDigests.stableId(
                    Long.toString(userId), SOURCE_TYPE, sourceRef, Integer.toString(sourceRevision));
            var byId = store.findEvidence(evidenceId);
            if (byId.isPresent()) {
                if (byId.get().userId() != userId) {
                    throw new DomainException(ErrorCode.FORBIDDEN, "证据主体不匹配");
                }
                if (byId.get().revokedAt() != null
                        || !byId.get().contentDigest().equalsIgnoreCase(digest)) {
                    throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT, "同证据 ID 内容冲突，拒绝覆盖");
                }
                evidenceId = byId.get().evidenceId();
                digest = byId.get().contentDigest().toLowerCase(Locale.ROOT);
            } else {
                insertEvidence(userId, evidenceId, questionId, sourceRef, sourceRevision, digest, contentCanonical, now);
                evidenceWritten = true;
            }
        }

        // Target revision is the ACTIVE claim after this pass's invalidation (0 when the prior claim was ended).
        int targetClaimRevision = store.findActiveClaimByQuestion(userId, questionId)
                .map(KnowledgeStore.ClaimRow::revision)
                .orElse(0);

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

        EvidenceRef ref = new EvidenceRef(
                evidenceId, userId, SOURCE_TYPE, sourceRef, sourceRevision,
                OnboardingClaimMapping.QUESTIONNAIRE_VERSION, digest,
                KnowledgeDigests.EVIDENCE_DIGEST_VERSION, PURPOSE_SELF_KNOWLEDGE);
        List<EvidenceRef> refs = List.of(ref);
        long proposalId = KnowledgeDigests.stableId(
                Long.toString(userId), "PROPOSAL", claimKey, digest, Integer.toString(sourceRevision));
        var existingProposal = store.findProposal(proposalId);
        // Keep the revisions frozen on the existing row. Do not rebind them to a newer head.
        int boundSource = existingProposal.map(KnowledgeStore.ProposalRow::sourceEvidenceRevision).orElse(sourceRevision);
        int boundTarget = existingProposal.map(KnowledgeStore.ProposalRow::targetClaimRevision).orElse(targetClaimRevision);
        String proposalDigest = KnowledgeDigests.proposalDigest(
                proposalId, userId, claimKey, mapped.dimension().name(),
                mapped.canonicalPredicate(), candidateCanonical, refs,
                OnboardingClaimMapping.MAPPING_VERSION, boundSource, boundTarget);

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

        int baseRevision = store.currentRevision(userId);
        store.supersedePendingExcept(userId, claimKey, proposalId, now);
        List<Long> evidenceIds = List.of(evidenceId);
        List<String> evidenceDigests = List.of(digest.toLowerCase(Locale.ROOT));
        store.insertProposal(new KnowledgeStore.ProposalRow(
                proposalId, userId, baseRevision, claimKey, mapped.dimension().name(),
                mapped.canonicalPredicate(), candidateCanonical,
                Json.write(evidenceIds), Json.write(evidenceDigests),
                OnboardingClaimMapping.MAPPING_VERSION, proposalDigest,
                KnowledgeDigests.PROPOSAL_DIGEST_VERSION, ProposalState.PENDING,
                "ONBOARDING_CONFIRM_FLOW", questionId, now, null, null,
                EvidenceJson.write(refs), boundSource, boundTarget));
        return new IngestOne(evidenceWritten, proposalId);
    }

    /**
     * Revoke live evidence, end ACTIVE claims, and stale pending proposals for this question.
     * Bumps the knowledge head and supersedes live MATCH snapshots only when something changed.
     * Does not reactivate a prior USER_CONFIRMED claim.
     */
    private void invalidateQuestion(long userId, String questionId, String lifecycle, Instant now) {
        List<KnowledgeStore.EvidenceRow> live = store.listLiveEvidenceForQuestion(userId, SOURCE_TYPE, questionId);
        int changed = 0;
        for (KnowledgeStore.EvidenceRow ev : live) {
            changed += store.revokeEvidence(ev.evidenceId(), userId, now);
            changed += store.invalidateClaimsCitingEvidence(userId, ev.evidenceId(), lifecycle, now);
        }
        changed += store.invalidateClaimsByQuestion(userId, questionId, lifecycle, now);
        String claimKey = claimKey(questionId);
        if (claimKey != null) {
            changed += store.stalePendingProposalsForClaimKey(userId, claimKey, now);
        }
        changed += store.stalePendingProposalsForQuestion(userId, questionId, now);
        if (changed == 0) return;
        int current = store.currentRevision(userId);
        int next = store.bumpRevision(userId, current, now);
        if (next < 0) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "并发修订冲突");
        }
        store.supersedeLiveSnapshots(userId, "MATCH", now, "KNOWLEDGE_REVISED");
    }

    private void insertEvidence(
            long userId, long evidenceId, String questionId, String sourceRef, int sourceRevision,
            String digest, String contentCanonical, Instant now) {
        boolean sensitive = catalog.isSensitive(questionId);
        String sensitivity = sensitive ? "SENSITIVE" : "STANDARD";
        // Sensitive rows keep an authoritative pointer. Plaintext stays in AnswerStore.
        String contentRef = sensitive
                ? "auth:onboarding_answer:" + questionId + ":rev:" + sourceRevision
                : contentCanonical;
        store.insertEvidence(new KnowledgeStore.EvidenceRow(
                evidenceId, userId, SOURCE_TYPE, PURPOSE_SELF_KNOWLEDGE, questionId, digest,
                sourceRef, sourceRevision, OnboardingClaimMapping.QUESTIONNAIRE_VERSION,
                now, now, now, KnowledgeDigests.EVIDENCE_DIGEST_VERSION, contentRef, sensitivity, null));
    }

    private static String digestAt(
            long userId, String sourceRef, int sourceRevision, String questionId, String contentCanonical) {
        return KnowledgeDigests.evidenceDigest(
                userId, SOURCE_TYPE, sourceRef, sourceRevision,
                OnboardingClaimMapping.QUESTIONNAIRE_VERSION, questionId, contentCanonical);
    }

    private static String claimKey(String questionId) {
        return OnboardingClaimMapping.spec(questionId)
                .map(s -> s.dimension().name() + "|" + s.canonicalPredicate())
                .orElse(null);
    }

    private static String questionIdOf(KnowledgeStore.EvidenceRow ev) {
        if (ev.questionId() != null && !ev.questionId().isBlank()) return ev.questionId();
        if (ev.sourceRef() != null && ev.sourceRef().startsWith(SOURCE_PREFIX)) {
            return ev.sourceRef().substring(SOURCE_PREFIX.length());
        }
        return null;
    }

    private static List<String> stringList(Object value) {
        if (!(value instanceof List<?> list)) return List.of();
        List<String> out = new ArrayList<>();
        for (Object item : list) {
            if (item != null) out.add(String.valueOf(item));
        }
        return out;
    }

    private record IngestOne(boolean evidenceWritten, Long proposalId) {}
}
