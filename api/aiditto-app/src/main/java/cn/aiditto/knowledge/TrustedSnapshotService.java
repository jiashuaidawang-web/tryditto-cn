package cn.aiditto.knowledge;

import cn.aiditto.account.UserLock;
import cn.aiditto.consent.MatchingConsentService;
import cn.aiditto.consent.PurposeConsentService;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.consent.ConsentDecision;
import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.MatchingConsent;
import cn.aiditto.domain.consent.ConsentStatus;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.KnowledgeTrust;
import cn.aiditto.domain.knowledge.OnboardingClaimMapping;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Purpose-scoped trusted knowledge snapshots.
 * MATCH uses V13 matching_consent authority via authorizeCurrentConsumption (empty scopes).
 */
@Service
public class TrustedSnapshotService {
    public static final String SCHEMA_VERSION = "v5-knowledge-1";
    public static final String DICTIONARY_VERSION = "v5-dict-1";

    private final KnowledgeStore store;
    private final PurposeConsentService consents;
    private final MatchingConsentService matching;
    private final UserLock userLock;
    private final Clock clock;

    public TrustedSnapshotService(KnowledgeStore store, PurposeConsentService consents,
                                  MatchingConsentService matching, UserLock userLock, Clock clock) {
        this.store = store;
        this.consents = consents;
        this.matching = matching;
        this.userLock = userLock;
        this.clock = clock;
    }

    /**
     * Create a MATCH-purpose snapshot of currently trusted confirmed knowledge.
     * Re-checks CURRENT authorization under UserLock before durable write.
     */
    @Transactional
    public Map<String, Object> createMatchSnapshot(long userId) {
        if (userLock.lock(userId) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }
        Instant now = Times.millis(clock.instant());

        // First auth check
        ConsentDecision first = consents.authorizeCurrentConsumption(
                userId, ConsentPurpose.MATCH, List.of(), "m2-match-snapshot-create");
        if (!first.allowed()) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED,
                    first.detail() == null ? "MATCH 未授权，不能生成匹配用途快照" : first.detail());
        }

        MatchingConsent match = matching.current(userId);
        if (match.consentStatus() != ConsentStatus.GRANTED) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED, "MATCH 未授权");
        }

        // Re-check immediately before write (revoke race)
        ConsentDecision second = consents.authorizeCurrentConsumption(
                userId, ConsentPurpose.MATCH, List.of(), "m2-match-snapshot-commit");
        if (!second.allowed()) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED, "MATCH 授权已撤回");
        }

        int knowledgeRevision = store.currentRevision(userId);
        List<KnowledgeStore.ClaimRow> trusted = store.listTrustedActive(userId).stream()
                .filter(c -> KnowledgeTrust.trustedForMatching(c.confirmationState(), c.epistemicState()))
                .filter(c -> c.userId() == userId)
                .toList();

        List<Long> claimIds = new ArrayList<>();
        List<String> claimRevisionRefs = new ArrayList<>();
        List<Long> evidenceIds = new ArrayList<>();
        List<Map<String, Object>> bodyClaims = new ArrayList<>();
        for (KnowledgeStore.ClaimRow c : trusted) {
            claimIds.add(c.claimId());
            claimRevisionRefs.add(c.claimId() + "@" + c.revision());
            List<Long> eids = Json.read(c.evidenceIdsJson(), List.class).stream()
                    .map(o -> ((Number) o).longValue()).toList();
            evidenceIds.addAll(eids);
            Map<String, Object> slim = new LinkedHashMap<>();
            slim.put("claimId", c.claimId());
            slim.put("dimension", c.dimension());
            slim.put("canonicalPredicate", c.canonicalPredicate());
            slim.put("ownerScope", c.ownerScope());
            slim.put("targetScope", c.targetScope());
            slim.put("valueStatus", c.valueStatus());
            slim.put("epistemicState", c.epistemicState().name());
            slim.put("confirmationState", c.confirmationState().name());
            slim.put("revision", c.revision());
            slim.put("objectText", c.objectText());
            bodyClaims.add(slim);
        }

        String consentReceiptRef = "matching_consent:" + userId + ":v" + match.consentVersion();
        String policyVersion = match.policyVersion() == null ? "legacy-match" : match.policyVersion();
        long snapshotId = KnowledgeDigests.stableId(
                Long.toString(userId), "SNAP", "MATCH", Integer.toString(knowledgeRevision),
                Integer.toString(match.consentVersion()), Json.write(claimIds));

        String claimsBodyCanonical = Json.write(bodyClaims);
        String contentDigest = KnowledgeDigests.snapshotDigest(
                snapshotId, userId, "MATCH", knowledgeRevision, claimIds, claimRevisionRefs,
                evidenceIds.stream().distinct().sorted().toList(), List.of(),
                match.consentVersion(), consentReceiptRef, policyVersion,
                OnboardingClaimMapping.MAPPING_VERSION, SCHEMA_VERSION, DICTIONARY_VERSION,
                Times.iso(now), claimsBodyCanonical);

        store.supersedeLiveSnapshots(userId, "MATCH", now, "SUPERSEDED_BY_NEW");
        store.insertSnapshot(new KnowledgeStore.SnapshotRow(
                snapshotId, userId, knowledgeRevision, "MATCH", Json.write(claimIds),
                match.consentVersion(), contentDigest, now, null,
                SCHEMA_VERSION, DICTIONARY_VERSION, OnboardingClaimMapping.MAPPING_VERSION,
                policyVersion, KnowledgeDigests.SNAPSHOT_DIGEST_VERSION, consentReceiptRef,
                Json.write(claimRevisionRefs), Json.write(evidenceIds.stream().distinct().sorted().toList()),
                Json.write(List.of()), now, now, null, null));

        return snapshotView(store.findSnapshot(snapshotId).orElseThrow(), bodyClaims, false);
    }

    /**
     * Owner history view — does not re-authorize MATCH and must not be used as consumption proof.
     */
    public Map<String, Object> getOwnedSnapshot(long userId, long snapshotId) {
        KnowledgeStore.SnapshotRow row = store.findSnapshot(snapshotId)
                .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到快照"));
        if (row.userId() != userId) {
            throw new DomainException(ErrorCode.NOT_FOUND, "找不到快照");
        }
        return snapshotView(row, null, true);
    }

    /**
     * Internal consumption read for future M4. Re-checks CURRENT MATCH authorization.
     * Historical snapshot rows do not authorize new consumption after revoke.
     */
    /** Not readOnly: UserLock takes a write lock to serialize against MATCH revoke. */
    @Transactional
    public Map<String, Object> consumeMatchSnapshot(long userId, long snapshotId) {
        if (userLock.lock(userId) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }
        KnowledgeStore.SnapshotRow row = store.findSnapshot(snapshotId)
                .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到快照"));
        if (row.userId() != userId) {
            throw new DomainException(ErrorCode.NOT_FOUND, "找不到快照");
        }
        if (!"MATCH".equals(row.purpose())) {
            throw new DomainException(ErrorCode.FORBIDDEN, "非 MATCH 快照");
        }
        if (row.supersededAt() != null) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照已失效，不能作为新消费");
        }
        ConsentDecision decision = consents.authorizeCurrentConsumption(
                userId, ConsentPurpose.MATCH, List.of(), "m2-match-snapshot-consume");
        if (!decision.allowed()) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED, "MATCH 未授权，拒绝新消费");
        }
        MatchingConsent match = matching.current(userId);
        if (match.consentVersion() != row.consentVersion()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "授权版本已变化，需重新生成快照");
        }
        return snapshotView(row, null, false);
    }

    public List<Map<String, Object>> listOwned(long userId, String purpose) {
        return store.listSnapshots(userId, purpose).stream()
                .map(s -> snapshotView(s, null, true))
                .toList();
    }

    private Map<String, Object> snapshotView(
            KnowledgeStore.SnapshotRow row, List<Map<String, Object>> bodyClaims, boolean historyView) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("snapshotId", row.snapshotId());
        body.put("ownerId", row.userId());
        body.put("purpose", row.purpose());
        body.put("knowledgeRevision", row.knowledgeRevision());
        body.put("consentVersion", row.consentVersion());
        body.put("consentReceiptRef", row.consentReceiptRef());
        body.put("policyVersion", row.policyVersion());
        body.put("mappingVersion", row.mappingVersion());
        body.put("schemaVersion", row.schemaVersion());
        body.put("dictionaryVersion", row.dictionaryVersion());
        body.put("contentDigest", row.contentDigest());
        body.put("digestVersion", row.digestVersion());
        body.put("claimIds", Json.readPlain(row.claimIdsJson()));
        body.put("claimRevisionRefs", Json.readPlain(row.claimRevisionRefsJson()));
        body.put("evidenceRefs", Json.readPlain(row.evidenceRefsJson()));
        body.put("confirmationRefs", Json.readPlain(row.confirmationRefsJson()));
        body.put("asOf", Times.iso(row.asOf()));
        body.put("availableAt", Times.iso(row.availableAt()));
        body.put("supersededAt", row.supersededAt() == null ? null : Times.iso(row.supersededAt()));
        body.put("staleReason", row.staleReason());
        body.put("viewMode", historyView ? "OWNER_HISTORY" : "PURPOSE_CONSUMPTION");
        body.put("authorizesNewConsumption", false);
        if (bodyClaims != null) body.put("trustedClaims", bodyClaims);
        return body;
    }
}
