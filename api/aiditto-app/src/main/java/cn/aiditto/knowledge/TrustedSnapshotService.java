package cn.aiditto.knowledge;

import cn.aiditto.account.TransactionPause;
import cn.aiditto.account.UserLock;
import cn.aiditto.consent.MatchingConsentService;
import cn.aiditto.consent.PurposeConsentService;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.consent.ConsentDecision;
import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentStatus;
import cn.aiditto.domain.consent.MatchingConsent;
import cn.aiditto.domain.knowledge.EvidenceRef;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.MatchProjectionWhitelist;
import cn.aiditto.domain.knowledge.OnboardingClaimMapping;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Purpose-scoped trusted knowledge snapshots.
 * MATCH uses V13 matching_consent authority via authorizeCurrentConsumption (empty scopes).
 * Create and consume share {@link KnowledgeAuthorityVerifier}. A history read or the
 * {@code authorizesNewConsumption} response flag is not a stored grant. M4 must authorize
 * again inside its own transaction.
 */
@Service
public class TrustedSnapshotService {
    public static final String SCHEMA_VERSION = "v5-knowledge-1";
    public static final String DICTIONARY_VERSION = "v5-dict-1";

    private final KnowledgeStore store;
    private final KnowledgeAuthorityVerifier authority;
    private final PurposeConsentService consents;
    private final MatchingConsentService matching;
    private final UserLock userLock;
    private final TransactionPause pause;
    private final Clock clock;

    public TrustedSnapshotService(KnowledgeStore store, KnowledgeAuthorityVerifier authority,
                                  PurposeConsentService consents, MatchingConsentService matching,
                                  UserLock userLock, TransactionPause pause, Clock clock) {
        this.store = store;
        this.authority = authority;
        this.consents = consents;
        this.matching = matching;
        this.userLock = userLock;
        this.pause = pause;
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
        store.requireWritableAccount(userId);
        Instant now = Times.millis(clock.instant());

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

        ConsentDecision second = consents.authorizeCurrentConsumption(
                userId, ConsentPurpose.MATCH, List.of(), "m2-match-snapshot-commit");
        if (!second.allowed()) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED, "MATCH 授权已撤回");
        }

        int knowledgeRevision = store.currentRevision(userId);
        Instant asOf = store.revisionUpdatedAt(userId);
        if (asOf == null) asOf = now;
        List<KnowledgeStore.ClaimRow> trusted = new ArrayList<>();
        List<EvidenceRef> evidenceRefs = new ArrayList<>();
        List<Long> confirmationIds = new ArrayList<>();
        List<Map<String, Object>> bodyClaims = new ArrayList<>();
        for (KnowledgeStore.ClaimRow c : store.listTrustedActive(userId)) {
            KnowledgeAuthorityVerifier.Admission admission = authority.admit(userId, c, now);
            if (admission == KnowledgeAuthorityVerifier.Admission.SKIP) continue;
            List<EvidenceRef> claimRefs = evidenceRefsOf(c);
            trusted.add(c);
            evidenceRefs.addAll(claimRefs);
            confirmationIds.add(c.confirmationId());
            bodyClaims.add(claimSlim(c));
        }

        List<Long> claimIds = trusted.stream().map(KnowledgeStore.ClaimRow::claimId).sorted().toList();
        List<String> claimRevisionRefs = trusted.stream()
                .sorted(Comparator.comparingLong(KnowledgeStore.ClaimRow::claimId))
                .map(c -> c.claimId() + "@" + c.revision())
                .toList();
        evidenceRefs.sort(Comparator.comparing(EvidenceRef::canonicalLine));
        List<Long> sortedConfirmations = confirmationIds.stream().distinct().sorted().toList();
        bodyClaims.sort(Comparator.comparingLong(m -> ((Number) m.get("claimId")).longValue()));

        String frozenCanonical = frozenCanonical(bodyClaims, sortedConfirmations, evidenceRefs);
        String frozenDigest = KnowledgeDigests.sha256Hex(frozenCanonical);

        String consentReceiptRef = "matching_consent:" + userId + ":v" + match.consentVersion();
        String policyVersion = match.policyVersion() == null ? "legacy-match" : match.policyVersion();
        long snapshotId = KnowledgeDigests.stableId(
                Long.toString(userId), "SNAP", "MATCH", Integer.toString(knowledgeRevision),
                Integer.toString(match.consentVersion()), Json.write(claimIds));
        String asOfIso = Times.iso(asOf);
        String contentDigest = snapshotDigest(
                snapshotId, userId, knowledgeRevision, claimIds, claimRevisionRefs, evidenceRefs,
                sortedConfirmations, match.consentVersion(), consentReceiptRef, policyVersion, asOfIso,
                frozenCanonical);

        var existing = store.findSnapshotById(snapshotId);
        if (existing.isPresent()) {
            KnowledgeStore.SnapshotRow prior = existing.get();
            if (prior.contentDigest() != null
                    && prior.contentDigest().equalsIgnoreCase(contentDigest)
                    && prior.supersededAt() == null) {
                pause.awaitHoldingLock(userId);
                return snapshotView(prior, bodyClaims, "PURPOSE_CONSUMPTION", false);
            }
            throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT, "同快照 ID 内容冲突");
        }

        store.supersedeLiveSnapshots(userId, "MATCH", now, "SUPERSEDED_BY_NEW");
        store.insertSnapshot(new KnowledgeStore.SnapshotRow(
                snapshotId, userId, knowledgeRevision, "MATCH", Json.write(claimIds),
                match.consentVersion(), contentDigest, now, null,
                SCHEMA_VERSION, DICTIONARY_VERSION, OnboardingClaimMapping.MAPPING_VERSION,
                policyVersion, KnowledgeDigests.SNAPSHOT_DIGEST_VERSION, consentReceiptRef,
                Json.write(claimRevisionRefs), EvidenceJson.write(evidenceRefs),
                Json.write(sortedConfirmations), asOf, now, null, null,
                frozenCanonical, frozenDigest, knowledgeRevision));

        pause.awaitHoldingLock(userId);
        return snapshotView(store.findSnapshot(snapshotId).orElseThrow(), bodyClaims, "PURPOSE_CONSUMPTION", false);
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
        return snapshotView(row, null, "OWNER_HISTORY", false);
    }

    /**
     * Internal consumption read for a future M4 caller. Re-checks CURRENT MATCH authorization
     * in this transaction. The returned flag is not a grant the caller can keep.
     * M4 must call this again inside the task transaction that would use the knowledge.
     */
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
        Instant now = Times.millis(clock.instant());
        if (row.expiresAt() != null && !row.expiresAt().isAfter(now)) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照已过期");
        }
        if (!SCHEMA_VERSION.equals(row.schemaVersion())
                || !DICTIONARY_VERSION.equals(row.dictionaryVersion())
                || !OnboardingClaimMapping.MAPPING_VERSION.equals(row.mappingVersion())
                || !KnowledgeDigests.SNAPSHOT_DIGEST_VERSION.equals(row.digestVersion())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照版本字段不符合当前合同");
        }
        String frozenBody = row.frozenBody() == null ? "" : row.frozenBody();
        String projectionVersion = projectionVersion(frozenBody);
        if (!MatchProjectionWhitelist.VERSION.equals(projectionVersion)) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照投影版本不符合当前合同");
        }
        String recomputedFrozen = KnowledgeDigests.sha256Hex(frozenBody);
        if (row.frozenBodyDigest() == null || !recomputedFrozen.equalsIgnoreCase(row.frozenBodyDigest())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照冻结正文摘要不匹配");
        }
        // New consumption requires the head captured at create. A later revision stales the snapshot
        // even when the row has not yet been marked superseded.
        if (row.knowledgeHeadAtCreate() != store.currentRevision(userId)) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "知识修订已变化，快照不能新消费");
        }
        List<EvidenceRef> storedRefs = readRefsOrStale(row.evidenceRefsJson());
        String recomputed = KnowledgeDigests.snapshotDigest(
                row.snapshotId(), row.userId(), row.purpose(), row.knowledgeRevision(),
                EvidenceJson.readLongs(row.claimIdsJson()),
                Json.readStringList(row.claimRevisionRefsJson()),
                storedRefs,
                EvidenceJson.readLongs(row.confirmationRefsJson()),
                row.consentVersion(), row.consentReceiptRef(), row.policyVersion(),
                row.mappingVersion(), row.schemaVersion(), row.dictionaryVersion(),
                Times.iso(row.asOf()), frozenBody, projectionVersion);
        if (!recomputed.equalsIgnoreCase(row.contentDigest())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照摘要不匹配");
        }
        List<EvidenceRef> liveRefs = new ArrayList<>();
        List<Long> liveConfirmations = new ArrayList<>();
        List<Map<String, Object>> liveClaims = new ArrayList<>();
        for (long claimId : EvidenceJson.readLongs(row.claimIdsJson())) {
            KnowledgeStore.ClaimRow claim = store.findClaim(claimId)
                    .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照主张已不存在"));
            if (authority.admit(userId, claim, now) != KnowledgeAuthorityVerifier.Admission.INCLUDE) {
                throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照主张已不是当前权威知识");
            }
            liveRefs.addAll(evidenceRefsOf(claim));
            liveConfirmations.add(claim.confirmationId());
            liveClaims.add(claimSlim(claim));
        }
        liveClaims.sort(Comparator.comparingLong(m -> ((Number) m.get("claimId")).longValue()));
        liveRefs.sort(Comparator.comparing(EvidenceRef::canonicalLine));
        List<Long> sortedLiveConfirmations = liveConfirmations.stream().distinct().sorted().toList();
        String liveFrozen = frozenCanonical(liveClaims, sortedLiveConfirmations, liveRefs);
        if (!liveFrozen.equals(frozenBody)) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照冻结正文或引用与当前权威知识不一致");
        }
        ConsentDecision decision = consents.authorizeCurrentConsumption(
                userId, ConsentPurpose.MATCH, List.of(), "m2-match-snapshot-consume");
        if (!decision.allowed()) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED, "MATCH 未授权，拒绝新消费");
        }
        MatchingConsent match = matching.current(userId);
        String expectedReceipt = "matching_consent:" + userId + ":v" + match.consentVersion();
        String expectedPolicy = match.policyVersion() == null ? "legacy-match" : match.policyVersion();
        if (match.consentVersion() != row.consentVersion()
                || !expectedReceipt.equals(row.consentReceiptRef())
                || !expectedPolicy.equals(row.policyVersion())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "授权版本已变化，需重新生成快照");
        }
        return snapshotView(row, null, "VERIFIED_MATCH_SNAPSHOT", true);
    }

    public List<Map<String, Object>> listOwned(long userId, String purpose) {
        return store.listSnapshots(userId, purpose).stream()
                .map(s -> snapshotView(s, null, "OWNER_HISTORY", false))
                .toList();
    }

    private static String snapshotDigest(
            long snapshotId, long ownerId, int knowledgeRevision, List<Long> claimIds,
            List<String> claimRevisionRefs, List<EvidenceRef> evidenceRefs, List<Long> confirmationIds,
            int consentVersion, String consentReceiptRef, String policyVersion, String asOfIso,
            String frozenBodyCanonical) {
        return KnowledgeDigests.snapshotDigest(
                snapshotId, ownerId, "MATCH", knowledgeRevision, claimIds, claimRevisionRefs, evidenceRefs,
                confirmationIds, consentVersion, consentReceiptRef, policyVersion,
                OnboardingClaimMapping.MAPPING_VERSION, SCHEMA_VERSION, DICTIONARY_VERSION, asOfIso,
                frozenBodyCanonical, MatchProjectionWhitelist.VERSION);
    }

    private static String frozenCanonical(
            List<Map<String, Object>> claims, List<Long> confirmationIds, List<EvidenceRef> evidenceRefs) {
        Map<String, Object> frozen = new LinkedHashMap<>();
        frozen.put("claims", claims);
        frozen.put("confirmationRefs", confirmationIds);
        frozen.put("evidenceRefs", evidenceRefs.stream().map(EvidenceJson::toMap).toList());
        frozen.put("matchProjectionVersion", MatchProjectionWhitelist.VERSION);
        return Json.canonicalWrite(frozen);
    }

    private static String projectionVersion(String frozenBody) {
        Map<String, Object> parsed;
        try {
            parsed = Json.readMap(frozenBody);
        } catch (RuntimeException e) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照冻结正文无法解析");
        }
        Object version = parsed.get("matchProjectionVersion");
        return version == null ? "" : String.valueOf(version);
    }

    private List<EvidenceRef> evidenceRefsOf(KnowledgeStore.ClaimRow claim) {
        List<EvidenceRef> claimRefs = new ArrayList<>();
        for (long evidenceId : EvidenceJson.readLongs(claim.evidenceIdsJson())) {
            KnowledgeStore.EvidenceRow ev = store.findEvidence(evidenceId)
                    .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照证据已不存在"));
            claimRefs.add(toRef(ev));
        }
        if (claimRefs.isEmpty()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照主张缺少证据");
        }
        return claimRefs;
    }

    private static List<EvidenceRef> readRefsOrStale(String json) {
        try {
            return EvidenceJson.read(json);
        } catch (RuntimeException e) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "快照证据引用无法解析");
        }
    }

    private static EvidenceRef toRef(KnowledgeStore.EvidenceRow ev) {
        return new EvidenceRef(
                ev.evidenceId(), ev.userId(), ev.sourceType(), ev.sourceRef(), ev.sourceRevision(),
                ev.questionnaireVersion(), ev.contentDigest(), ev.digestVersion(), ev.purpose());
    }

    private static Map<String, Object> claimSlim(KnowledgeStore.ClaimRow c) {
        Map<String, Object> slim = new LinkedHashMap<>();
        slim.put("canonicalPredicate", c.canonicalPredicate());
        slim.put("claimId", c.claimId());
        slim.put("confirmationId", c.confirmationId());
        slim.put("confirmationState", c.confirmationState().name());
        slim.put("dimension", c.dimension());
        slim.put("epistemicState", c.epistemicState().name());
        slim.put("objectText", c.objectText());
        slim.put("ownerScope", c.ownerScope());
        slim.put("revision", c.revision());
        slim.put("targetScope", c.targetScope());
        slim.put("valueStatus", c.valueStatus());
        return slim;
    }

    private Map<String, Object> snapshotView(
            KnowledgeStore.SnapshotRow row, List<Map<String, Object>> bodyClaims,
            String viewMode, boolean authorizesNewConsumption) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("snapshotId", row.snapshotId());
        body.put("ownerId", row.userId());
        body.put("purpose", row.purpose());
        body.put("knowledgeRevision", row.knowledgeRevision());
        body.put("knowledgeHeadAtCreate", row.knowledgeHeadAtCreate());
        body.put("consentVersion", row.consentVersion());
        body.put("consentReceiptRef", row.consentReceiptRef());
        body.put("policyVersion", row.policyVersion());
        body.put("mappingVersion", row.mappingVersion());
        body.put("schemaVersion", row.schemaVersion());
        body.put("dictionaryVersion", row.dictionaryVersion());
        body.put("contentDigest", row.contentDigest());
        body.put("digestVersion", row.digestVersion());
        body.put("frozenBodyDigest", row.frozenBodyDigest());
        body.put("claimIds", Json.readPlain(row.claimIdsJson()));
        body.put("claimRevisionRefs", Json.readPlain(row.claimRevisionRefsJson()));
        body.put("evidenceRefs", Json.readPlain(row.evidenceRefsJson()));
        body.put("confirmationRefs", Json.readPlain(row.confirmationRefsJson()));
        body.put("asOf", Times.iso(row.asOf()));
        body.put("availableAt", Times.iso(row.availableAt()));
        body.put("expiresAt", row.expiresAt() == null ? null : Times.iso(row.expiresAt()));
        body.put("supersededAt", row.supersededAt() == null ? null : Times.iso(row.supersededAt()));
        body.put("staleReason", row.staleReason());
        body.put("viewMode", viewMode);
        body.put("authorizesNewConsumption", authorizesNewConsumption);
        if (bodyClaims != null) body.put("trustedClaims", bodyClaims);
        // Verified MATCH consumption returns the authoritative frozen body. Owner history does not.
        if ("VERIFIED_MATCH_SNAPSHOT".equals(viewMode) && row.frozenBody() != null && !row.frozenBody().isBlank()) {
            body.put("frozenBody", row.frozenBody());
            body.put("verifiedMatchSnapshot", true);
        } else {
            body.put("verifiedMatchSnapshot", false);
        }
        return body;
    }
}
