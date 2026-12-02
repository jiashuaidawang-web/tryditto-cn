package cn.aiditto.knowledge;

import cn.aiditto.account.UserLock;
import cn.aiditto.auth.AuthUser;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.ProposalState;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import cn.aiditto.onboarding.OnboardingService;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.Clock;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** V5 trusted user knowledge APIs (R09 + M2 contract extensions). */
@RestController
public class KnowledgeController {
    private final KnowledgeStore store;
    private final ConfirmProposalFlow confirmFlow;
    private final TrustedSnapshotService snapshots;
    private final OnboardingConfirmFlow onboardingFlow;
    private final OnboardingService onboarding;
    private final UserLock userLock;
    private final Clock clock;

    public KnowledgeController(KnowledgeStore store, ConfirmProposalFlow confirmFlow,
                               TrustedSnapshotService snapshots, OnboardingConfirmFlow onboardingFlow,
                               OnboardingService onboarding, UserLock userLock, Clock clock) {
        this.store = store;
        this.confirmFlow = confirmFlow;
        this.snapshots = snapshots;
        this.onboardingFlow = onboardingFlow;
        this.onboarding = onboarding;
        this.userLock = userLock;
        this.clock = clock;
    }

    @GetMapping("/api/v5/me/knowledge/claims")
    Map<String, Object> listClaims(@AuthenticationPrincipal AuthUser user,
                                   @RequestParam(required = false) String dimension,
                                   @RequestParam(required = false) String confirmationState) {
        List<Map<String, Object>> items = store.listClaims(user.userId(), dimension, confirmationState).stream()
                .map(this::claimView)
                .toList();
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("items", items);
        body.put("knowledgeRevision", store.currentRevision(user.userId()));
        body.put("nextCursor", null);
        return body;
    }

    @GetMapping("/api/v5/me/knowledge/claims/{claimId}")
    Map<String, Object> getClaim(@AuthenticationPrincipal AuthUser user, @PathVariable long claimId) {
        KnowledgeStore.ClaimRow row = store.findClaim(claimId)
                .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到主张"));
        if (row.userId() != user.userId()) {
            throw new DomainException(ErrorCode.NOT_FOUND, "找不到主张");
        }
        return claimView(row);
    }

    @GetMapping("/api/v5/me/knowledge/proposals")
    Map<String, Object> listProposals(@AuthenticationPrincipal AuthUser user,
                                      @RequestParam(required = false) String state) {
        List<Map<String, Object>> items = store.listProposals(user.userId(), state).stream()
                .map(this::proposalView)
                .toList();
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("items", items);
        body.put("knowledgeRevision", store.currentRevision(user.userId()));
        body.put("nextCursor", null);
        return body;
    }

    @GetMapping("/api/v5/me/knowledge/proposals/{proposalId}")
    Map<String, Object> getProposal(@AuthenticationPrincipal AuthUser user, @PathVariable long proposalId) {
        KnowledgeStore.ProposalRow row = store.findProposal(proposalId)
                .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到提案"));
        if (row.userId() != user.userId()) {
            throw new DomainException(ErrorCode.NOT_FOUND, "找不到提案");
        }
        Map<String, Object> body = proposalView(row);
        body.put("knowledgeRevision", store.currentRevision(user.userId()));
        // Confirm/reject CAS uses current knowledge revision, not the proposal creation revision.
        body.put("baseRevision", store.currentRevision(user.userId()));
        body.put("proposalBaseRevision", row.baseRevision());
        return body;
    }

    @PostMapping("/api/v5/me/knowledge/proposals/{proposalId}/confirm")
    Map<String, Object> confirm(@AuthenticationPrincipal AuthUser user,
                                @PathVariable long proposalId,
                                @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
                                @RequestBody Map<String, Object> body) {
        return confirmFlow.confirm(user.userId(), proposalId, intVal(body.get("baseRevision"), "baseRevision"),
                string(body.get("proposalDigest")), idempotencyKey);
    }

    @PostMapping("/api/v5/me/knowledge/proposals/{proposalId}/reject")
    Map<String, Object> reject(@AuthenticationPrincipal AuthUser user,
                               @PathVariable long proposalId,
                               @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
                               @RequestBody Map<String, Object> body) {
        return confirmFlow.reject(user.userId(), proposalId, intVal(body.get("baseRevision"), "baseRevision"),
                string(body.get("proposalDigest")), idempotencyKey);
    }

    /**
     * Small-scope revise: write a new authoritative onboarding answer for questionId, then re-ingest.
     * Does not open a full M3 dialogue editor.
     */
    @PostMapping("/api/v5/me/knowledge/revise")
    Map<String, Object> revise(@AuthenticationPrincipal AuthUser user,
                               @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
                               @RequestBody Map<String, Object> body) {
        String questionId = string(body.get("questionId"));
        if (questionId == null || questionId.isBlank()) {
            throw DomainException.invalid("questionId", "questionId 必填");
        }
        if (idempotencyKey == null || idempotencyKey.isBlank()) {
            throw DomainException.invalid("Idempotency-Key", "幂等键必填");
        }
        Object value = body.get("value");
        if (userLock.lock(user.userId()) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }
        onboarding.writeAnswer(user.userId(), questionId, value);
        Map<String, Object> ingest = onboardingFlow.ingestAuthoritativeAnswers(user.userId());
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("revisedQuestionId", questionId);
        out.put("ingest", ingest);
        out.put("knowledgeRevision", store.currentRevision(user.userId()));
        return out;
    }

    @GetMapping("/api/v5/me/knowledge/snapshots")
    Map<String, Object> listSnapshots(@AuthenticationPrincipal AuthUser user,
                                      @RequestParam(required = false) String purpose) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("items", snapshots.listOwned(user.userId(), purpose));
        body.put("viewMode", "OWNER_HISTORY");
        body.put("nextCursor", null);
        return body;
    }

    @GetMapping("/api/v5/me/knowledge/snapshots/{snapshotId}")
    Map<String, Object> getSnapshot(@AuthenticationPrincipal AuthUser user, @PathVariable long snapshotId) {
        return snapshots.getOwnedSnapshot(user.userId(), snapshotId);
    }

    @PostMapping("/api/v5/me/knowledge/snapshots/match")
    Map<String, Object> createMatchSnapshot(@AuthenticationPrincipal AuthUser user) {
        return snapshots.createMatchSnapshot(user.userId());
    }

    /** Controlled consumption probe for future M4 — not week-match publish. */
    @PostMapping("/api/v5/me/knowledge/snapshots/{snapshotId}/consume-check")
    Map<String, Object> consumeCheck(@AuthenticationPrincipal AuthUser user, @PathVariable long snapshotId) {
        return snapshots.consumeMatchSnapshot(user.userId(), snapshotId);
    }

    /** Explicit re-ingest from authoritative answers (also runs after onboarding writes). */
    @PostMapping("/api/v5/me/knowledge/ingest-onboarding")
    Map<String, Object> ingest(@AuthenticationPrincipal AuthUser user) {
        if (userLock.lock(user.userId()) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }
        return onboardingFlow.ingestAuthoritativeAnswers(user.userId());
    }

    private Map<String, Object> claimView(KnowledgeStore.ClaimRow row) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("claimId", row.claimId());
        body.put("dimension", row.dimension());
        body.put("canonicalPredicate", row.canonicalPredicate());
        body.put("subject", row.subject());
        body.put("predicate", row.predicate());
        body.put("objectText", row.objectText());
        body.put("polarity", row.polarity());
        body.put("epistemicState", row.epistemicState().name());
        body.put("confirmationState", row.confirmationState().name());
        body.put("lifecycleState", row.lifecycleState());
        body.put("valueStatus", row.valueStatus());
        body.put("ownerScope", row.ownerScope());
        body.put("targetScope", row.targetScope());
        body.put("valueType", row.valueType());
        body.put("evidenceIds", Json.readPlain(row.evidenceIdsJson()));
        body.put("revision", row.revision());
        body.put("mappingVersion", row.mappingVersion());
        body.put("proposalId", row.proposalId());
        body.put("questionId", row.questionId());
        body.put("contentDigest", row.contentDigest());
        body.put("updatedAt", Times.iso(row.updatedAt()));
        return body;
    }

    private Map<String, Object> proposalView(KnowledgeStore.ProposalRow row) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("proposalId", row.proposalId());
        body.put("baseRevision", row.baseRevision());
        body.put("targetClaimKey", row.targetClaimKey());
        body.put("dimension", row.dimension());
        body.put("canonicalPredicate", row.canonicalPredicate());
        body.put("candidate", Json.readMap(row.candidateJson()));
        body.put("evidenceIds", Json.readPlain(row.evidenceIdsJson()));
        body.put("evidenceDigests", Json.readPlain(row.evidenceDigestsJson()));
        body.put("mappingVersion", row.mappingVersion());
        body.put("proposalDigest", row.proposalDigest());
        body.put("digestVersion", row.digestVersion());
        body.put("proposalState", row.proposalState().name());
        body.put("source", row.source());
        body.put("questionId", row.questionId());
        body.put("createdAt", Times.iso(row.createdAt()));
        body.put("expiresAt", row.expiresAt() == null ? null : Times.iso(row.expiresAt()));
        body.put("pending", row.proposalState() == ProposalState.PENDING);
        return body;
    }

    private static String string(Object value) {
        return value == null ? null : String.valueOf(value);
    }

    private static int intVal(Object value, String field) {
        if (value instanceof Number n) return n.intValue();
        if (value instanceof String s && !s.isBlank()) {
            try {
                return Integer.parseInt(s.trim());
            } catch (NumberFormatException e) {
                throw DomainException.invalid(field, field + " 必须是整数");
            }
        }
        throw DomainException.invalid(field, field + " 必填");
    }
}
