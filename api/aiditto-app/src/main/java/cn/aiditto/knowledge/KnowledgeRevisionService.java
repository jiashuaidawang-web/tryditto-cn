package cn.aiditto.knowledge;

import cn.aiditto.account.UserLock;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import cn.aiditto.onboarding.OnboardingService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Locked, account-gated knowledge revision and onboarding ingest.
 * {@code writeAnswer} already ingests once; revise does not ingest a second time.
 */
@Service
public class KnowledgeRevisionService {
    static final String REVISE_KNOWLEDGE = "REVISE_KNOWLEDGE";

    private final KnowledgeStore store;
    private final OnboardingService onboarding;
    private final OnboardingConfirmFlow ingest;
    private final UserLock userLock;
    private final Clock clock;

    public KnowledgeRevisionService(KnowledgeStore store, OnboardingService onboarding,
                                    OnboardingConfirmFlow ingest, UserLock userLock, Clock clock) {
        this.store = store;
        this.onboarding = onboarding;
        this.ingest = ingest;
        this.userLock = userLock;
        this.clock = clock;
    }

    @Transactional
    public Map<String, Object> revise(long userId, String questionId, Object value, String idempotencyKey,
                                      Integer expectedKnowledgeHead) {
        if (questionId == null || questionId.isBlank()) {
            throw DomainException.invalid("questionId", "questionId 必填");
        }
        requireIdempotencyKey(idempotencyKey);
        if (userLock.lock(userId) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }
        store.requireWritableAccount(userId);

        String valueCanonical = value == null ? "null" : Json.canonicalWrite(value);
        String requestDigest = KnowledgeDigests.reviseRequestDigest(questionId, valueCanonical, expectedKnowledgeHead);
        var existing = store.findIdempotency(userId, REVISE_KNOWLEDGE, idempotencyKey);
        if (existing.isPresent()) {
            if (!existing.get().requestDigest().equalsIgnoreCase(requestDigest)) {
                throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
            }
            return Json.readMap(existing.get().responseJson());
        }
        if (expectedKnowledgeHead != null && expectedKnowledgeHead != store.currentRevision(userId)) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "知识修订已过期");
        }

        Map<String, Object> ingestSummary = onboarding.writeAnswer(userId, questionId, value);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("revisedQuestionId", questionId);
        out.put("ingest", ingestSummary == null ? Map.of() : ingestSummary);
        out.put("knowledgeRevision", store.currentRevision(userId));
        Instant now = Times.millis(clock.instant());
        store.saveIdempotency(userId, REVISE_KNOWLEDGE, idempotencyKey, requestDigest, Json.write(out), now);
        return out;
    }

    /** Explicit re-ingest. Lock and account check live inside the transaction, not only in the controller. */
    @Transactional
    public Map<String, Object> ingestLocked(long userId) {
        if (userLock.lock(userId) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }
        store.requireWritableAccount(userId);
        return ingest.ingestAuthoritativeAnswers(userId);
    }

    private static void requireIdempotencyKey(String idempotencyKey) {
        if (idempotencyKey == null || idempotencyKey.isBlank() || idempotencyKey.length() > 128) {
            throw DomainException.invalid("Idempotency-Key", "幂等键必填且长度 1–128");
        }
    }
}
