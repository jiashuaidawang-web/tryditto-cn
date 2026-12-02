package cn.aiditto.consent;

import cn.aiditto.account.User;
import cn.aiditto.account.UserLock;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.consent.ConsentConsumptionRequest;
import cn.aiditto.domain.consent.ConsentDataScope;
import cn.aiditto.domain.consent.ConsentDecision;
import cn.aiditto.domain.consent.ConsentDenyReason;
import cn.aiditto.domain.consent.ConsentEligibility;
import cn.aiditto.domain.consent.ConsentEvaluationMode;
import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentReceipt;
import cn.aiditto.domain.consent.ConsentReceiptDigest;
import cn.aiditto.domain.consent.ConsentStatus;
import cn.aiditto.domain.consent.MatchingConsent;
import cn.aiditto.domain.consent.PurposeConsent;
import cn.aiditto.domain.consent.PurposeConsentPolicy;
import cn.aiditto.infra.web.Times;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.Period;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

/**
 * Purpose-specific consent authority for V5 writable purposes.
 * MATCH remains on {@link MatchingConsentService}; this service refuses MATCH writes.
 *
 * <p>Three contracts:
 * <ul>
 *   <li>CURRENT — new data consumption; server clock only</li>
 *   <li>HISTORICAL — point-in-time from receipt history; never backfills from later grants</li>
 *   <li>RECEIPT_INTEGRITY — proves a receipt; does not alone authorize current consumption</li>
 * </ul>
 */
@Service
public class PurposeConsentService {
    private static final ZoneId SHANGHAI = ZoneId.of("Asia/Shanghai");
    private static final String REVOKE_NO_PRIOR_POLICY = "server:revoke-without-prior-grant";
    private static final String REVOKE_NO_PRIOR_DIGEST = "0".repeat(64);

    private final PurposeConsentStore store;
    private final ConsentPolicyCatalog policies;
    private final MatchingConsentService matching;
    private final UserLock userLock;
    private final JdbcTemplate jdbc;
    private final Clock clock;

    /** Test-only: when true, fail once after receipt insert to prove full txn rollback. */
    private volatile boolean failAfterReceiptForTest;

    public PurposeConsentService(PurposeConsentStore store, ConsentPolicyCatalog policies,
                                 MatchingConsentService matching, UserLock userLock,
                                 JdbcTemplate jdbc, Clock clock) {
        this.store = store;
        this.policies = policies;
        this.matching = matching;
        this.userLock = userLock;
        this.jdbc = jdbc;
        this.clock = clock;
    }

    /** IT hook — not a product API. */
    public void armFailAfterReceiptOnceForTest() {
        failAfterReceiptForTest = true;
    }

    public List<Map<String, Object>> listViews(long userId) {
        List<Map<String, Object>> items = new ArrayList<>();
        items.add(matchView(matching.current(userId)));
        for (PurposeConsent consent : store.listWritable(userId)) {
            items.add(view(consent));
        }
        return items;
    }

    public Map<String, Object> getView(long userId, ConsentPurpose purpose) {
        if (purpose == ConsentPurpose.MATCH) {
            return matchView(matching.current(userId));
        }
        return view(store.current(userId, purpose));
    }

    public Map<String, Object> policyView(ConsentPurpose purpose) {
        if (!purpose.writableViaV5()) {
            throw new DomainException(ErrorCode.MATCH_CONSENT_USE_LEGACY,
                    "MATCH 政策请使用 /api/me/matching-consent");
        }
        ConsentPolicyCatalog.Policy policy = policies.active(purpose)
                .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "无可用授权政策"));
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("purpose", purpose.name());
        body.put("policyVersion", policy.policyVersion());
        body.put("statementDigest", policy.statementDigest());
        body.put("storedStatementDigest", policy.storedStatementDigest());
        body.put("computedStatementDigest", policy.computedStatementDigest());
        body.put("statementText", policy.statementText());
        body.put("allowedDataScopes", policy.allowedDataScopes());
        body.put("markedDev", policy.markedDev());
        body.put("digestIntegrityOk", policy.digestIntegrityOk());
        body.put("legalComplianceCertified", false);
        body.put("productionRuntime", policies.productionRuntime());
        return body;
    }

    @Transactional
    public Map<String, Object> put(long actorUserId, ConsentPurpose purpose, ConsentStatus status,
                                   String policyVersion, String statementDigest, String idempotencyKey) {
        if (purpose == ConsentPurpose.MATCH) {
            throw new DomainException(ErrorCode.MATCH_CONSENT_USE_LEGACY,
                    "MATCH 请使用 POST/DELETE /api/me/matching-consent，禁止双写");
        }
        if (!purpose.writableViaV5()) {
            throw new DomainException(ErrorCode.BAD_REQUEST, "不支持的用途");
        }
        if (status != ConsentStatus.GRANTED && status != ConsentStatus.REVOKED) {
            throw DomainException.invalid("status", "仅支持 GRANTED 或 REVOKED");
        }
        if (idempotencyKey == null || idempotencyKey.isBlank() || idempotencyKey.length() > 128) {
            throw DomainException.invalid("Idempotency-Key", "幂等键必填且长度 1–128");
        }
        if (userLock.lock(actorUserId) == null) {
            throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        }

        ConsentEligibility eligibility = basicEligibility(actorUserId);
        if (status == ConsentStatus.GRANTED && !eligibility.accountAllowsGrant()) {
            throw new DomainException(ErrorCode.ACCOUNT_INACTIVE, "账号状态不允许授予授权");
        }
        // Revoke remains available for active/onboarding/paused and for deleting/deactivated
        // when the row still locks — erasure path uses revokeAllWritableForErasure under caller lock.
        if (status == ConsentStatus.REVOKED && !eligibility.accountAllowsRevoke()
                && !isDeletingOrDeactivated(eligibility.accountStatus())) {
            throw new DomainException(ErrorCode.ACCOUNT_INACTIVE, "账号状态不允许撤回");
        }

        // Grant idempotency binds policy fields; revoke ignores client policy fields.
        String requestDigest = status == ConsentStatus.GRANTED
                ? ConsentReceiptDigest.requestDigest(status, policyVersion, statementDigest)
                : ConsentReceiptDigest.requestDigest(ConsentStatus.REVOKED, "", "");

        Optional<PurposeConsentStore.IdempotencyRow> existing =
                store.findIdempotency(actorUserId, purpose, idempotencyKey);
        if (existing.isPresent()) {
            PurposeConsentStore.IdempotencyRow row = existing.get();
            if (!row.requestDigest().equals(requestDigest)) {
                throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT, "同幂等键正文不一致");
            }
            ConsentReceipt op = store.findReceipt(row.receiptId())
                    .orElseThrow(() -> new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT, "幂等回执缺失"));
            PurposeConsent current = store.current(actorUserId, purpose);
            return putResponse(true, op, current);
        }

        Instant now = Times.millis(clock.instant());
        PurposeConsent current = store.current(actorUserId, purpose);

        List<String> scopes;
        String resolvedPolicyVersion;
        String resolvedStatementDigest;
        if (status == ConsentStatus.GRANTED) {
            ConsentPolicyCatalog.Policy policy =
                    policies.requireMatchingGrantPolicy(purpose, policyVersion, statementDigest);
            try {
                scopes = ConsentDataScope.normalizeWires(policy.allowedDataScopes());
            } catch (IllegalArgumentException ex) {
                throw new DomainException(ErrorCode.CONSENT_POLICY_MISMATCH, "政策作用域非法");
            }
            if (scopes.isEmpty()) {
                throw new DomainException(ErrorCode.CONSENT_POLICY_MISMATCH, "政策作用域不能为空");
            }
            resolvedPolicyVersion = policy.policyVersion();
            resolvedStatementDigest = policy.storedStatementDigest();
        } else {
            // Prefer authoritative current projection; never trust client policy fields for receipts.
            if (current.policyVersion() != null && !current.policyVersion().isBlank()) {
                resolvedPolicyVersion = current.policyVersion();
            } else {
                resolvedPolicyVersion = REVOKE_NO_PRIOR_POLICY;
            }
            if (current.statementDigest() != null
                    && current.statementDigest().matches("(?i)^[0-9a-f]{64}$")) {
                resolvedStatementDigest = current.statementDigest().toLowerCase(Locale.ROOT);
            } else {
                resolvedStatementDigest = REVOKE_NO_PRIOR_DIGEST;
            }
            scopes = current.allowedDataScopes();
            try {
                if (!scopes.isEmpty()) {
                    scopes = ConsentDataScope.normalizeWires(scopes);
                }
            } catch (IllegalArgumentException ex) {
                scopes = List.of();
            }
        }

        String receiptId = "cr_" + UUID.randomUUID().toString().replace("-", "");
        int nextVersion = current.consentVersion() + 1;
        Instant revokedAt = status == ConsentStatus.REVOKED ? now : null;
        String digest = ConsentReceiptDigest.receiptDigest(
                receiptId, actorUserId, purpose, status, nextVersion,
                resolvedPolicyVersion, resolvedStatementDigest, scopes, "USER",
                now, now, null, revokedAt);

        ConsentReceipt receipt = new ConsentReceipt(
                receiptId, actorUserId, purpose, status, nextVersion,
                resolvedPolicyVersion, resolvedStatementDigest, scopes, "USER",
                now, now, null, revokedAt, now, digest, idempotencyKey);

        PurposeConsent next = status == ConsentStatus.GRANTED
                ? PurposeConsentPolicy.applyGrant(current, receiptId, resolvedPolicyVersion,
                resolvedStatementDigest, scopes, digest, now)
                : PurposeConsentPolicy.applyRevoke(current, receiptId, resolvedPolicyVersion,
                resolvedStatementDigest, scopes, digest, now);

        store.insertReceipt(receipt);
        maybeFailAfterReceiptForTest();
        store.saveCurrent(next);
        store.saveIdempotency(actorUserId, purpose, idempotencyKey, requestDigest, receiptId, now);
        return putResponse(false, receipt, next);
    }

    /**
     * Status-only projection probe. Does <strong>not</strong> authorize scoped data consumption.
     * M2+ must call {@link #authorizeCurrentConsumption} / {@link #authorize} with CURRENT.
     */
    public Optional<ConsentDenyReason> checkConsumable(long userId, ConsentPurpose purpose, Instant asOf) {
        return statusOnlyDeny(userId, purpose);
    }

    /** Status-only alias. Empty deny ≠ CURRENT consumption allow. */
    public boolean statusAllows(long userId, ConsentPurpose purpose) {
        return checkConsumable(userId, purpose, null).isEmpty();
    }

    /**
     * @deprecated Status-only; never a scoped consumption gate. Prefer {@link #statusAllows}
     *             or {@link #authorizeCurrentConsumption}.
     */
    @Deprecated
    public boolean allows(long userId, ConsentPurpose purpose, Instant asOf) {
        return statusAllows(userId, purpose);
    }

    /**
     * Authoritative evaluation for M2+. Only {@link ConsentEvaluationMode#CURRENT} with non-empty
     * required scopes (except MATCH) may authorize new data consumption.
     */
    public ConsentDecision authorize(ConsentConsumptionRequest request) {
        if (request == null) {
            return ConsentDecision.deny(ConsentDenyReason.UNKNOWN, ConsentEvaluationMode.CURRENT,
                    Times.millis(clock.instant()), "null request");
        }
        Instant serverNow = Times.millis(clock.instant());
        return switch (request.mode()) {
            case CURRENT -> authorizeCurrent(request, serverNow);
            case HISTORICAL -> authorizeHistorical(request, serverNow);
            case RECEIPT_INTEGRITY -> authorizeReceiptIntegrity(request, serverNow);
        };
    }

    /** Sole formal CURRENT consumption gate for V5 purpose data (and MATCH pool eligibility). */
    public ConsentDecision authorizeCurrentConsumption(
            long subjectUserId, ConsentPurpose purpose, List<String> requiredScopes, String context) {
        return authorize(ConsentConsumptionRequest.current(subjectUserId, purpose, requiredScopes, context));
    }

    /**
     * Receipt/staleness probe only — <strong>never</strong> a CURRENT consumption allow.
     * Even when the receipt matches the current projection, returns {@link ConsentDenyReason#NOT_CONSUMPTION_GATE}.
     * Use {@link #authorizeCurrentConsumption} for real data use.
     */
    public Optional<ConsentDenyReason> checkReceiptForNewConsumption(
            long userId, ConsentPurpose purpose, String receiptId, Instant asOf) {
        Instant now = Times.millis(clock.instant());
        ConsentEligibility eligibility = basicEligibility(userId);
        if (!eligibility.accountAllowsConsumption()) {
            return Optional.of(ConsentDenyReason.ACCOUNT_INACTIVE);
        }
        Optional<ConsentReceipt> found = store.findReceipt(receiptId);
        if (found.isEmpty()) return Optional.of(ConsentDenyReason.MISSING_RECEIPT);
        ConsentReceipt receipt = found.get();
        if (receipt.userId() != userId) return Optional.of(ConsentDenyReason.SUBJECT_MISMATCH);
        if (receipt.purpose() != purpose) return Optional.of(ConsentDenyReason.PURPOSE_MISMATCH);
        Optional<ConsentDenyReason> receiptDeny =
                PurposeConsentPolicy.denyReasonForReceipt(receipt, purpose, now, receipt.receiptDigest());
        if (receiptDeny.isPresent()) return receiptDeny;
        PurposeConsent current = store.current(userId, purpose);
        if (PurposeConsentPolicy.oldReceiptCannotBypassCurrentRevoke(current, receipt, now)) {
            if (current.status() == ConsentStatus.REVOKED) return Optional.of(ConsentDenyReason.REVOKED);
            if (current.consentVersion() > receipt.consentVersion()
                    || (current.currentReceiptId() != null
                    && !current.currentReceiptId().equals(receiptId))) {
                return Optional.of(ConsentDenyReason.STALE_RECEIPT);
            }
            return PurposeConsentPolicy.denyReason(current, now).or(() -> Optional.of(ConsentDenyReason.STALE_RECEIPT));
        }
        // Never Optional.empty() — that would look like a consumption allow.
        return Optional.of(ConsentDenyReason.NOT_CONSUMPTION_GATE);
    }

    @Transactional
    public void revokeAllWritableForErasure(long userId) {
        // Caller (AccountLifecycleCoordinator) must already hold UserLock in the same transaction.
        Instant now = Times.millis(clock.instant());
        for (ConsentPurpose purpose : List.of(
                ConsentPurpose.PERSONAL_LEARNING,
                ConsentPurpose.GLOBAL_MODEL_TRAINING,
                ConsentPurpose.MODEL_PROCESSING)) {
            PurposeConsent current = store.current(userId, purpose);
            if (current.status() == ConsentStatus.REVOKED && current.consentVersion() > 0) continue;
            String receiptId = "cr_erase_" + purpose.name().toLowerCase(Locale.ROOT) + "_" + userId + "_" + now.toEpochMilli();
            String policyVersion = current.policyVersion() == null || current.policyVersion().isBlank()
                    ? "account-erasure" : current.policyVersion();
            String statementDigest = current.statementDigest() != null
                    && current.statementDigest().matches("(?i)^[0-9a-f]{64}$")
                    ? current.statementDigest().toLowerCase(Locale.ROOT) : REVOKE_NO_PRIOR_DIGEST;
            List<String> scopes = current.allowedDataScopes();
            int nextVersion = current.consentVersion() + 1;
            String digest = ConsentReceiptDigest.receiptDigest(
                    receiptId, userId, purpose, ConsentStatus.REVOKED, nextVersion,
                    policyVersion, statementDigest, scopes, "ACCOUNT_ERASURE",
                    now, now, null, now);
            ConsentReceipt receipt = new ConsentReceipt(
                    receiptId, userId, purpose, ConsentStatus.REVOKED, nextVersion,
                    policyVersion, statementDigest, scopes, "ACCOUNT_ERASURE",
                    now, now, null, now, now, digest, null);
            PurposeConsent next = PurposeConsentPolicy.applyRevoke(
                    current, receiptId, policyVersion, statementDigest, scopes, digest, now);
            store.insertReceipt(receipt);
            store.saveCurrent(next);
        }
    }

    public List<ConsentReceipt> history(long userId, ConsentPurpose purpose) {
        return store.history(userId, purpose);
    }

    /** M1 basic eligibility — not full M4 bidirectional matching eligibility. */
    public ConsentEligibility basicEligibility(long userId) {
        String status = accountStatus(userId);
        if (status == null) {
            return ConsentEligibility.inactive(null, "user missing");
        }
        boolean grant = User.ACTIVE.equals(status) || User.ONBOARDING.equals(status) || "paused".equals(status);
        boolean revoke = grant || User.DELETING.equals(status) || User.DEACTIVATED.equals(status)
                || "suspended".equals(status) || "banned".equals(status);
        boolean consume = User.ACTIVE.equals(status) || User.ONBOARDING.equals(status) || "paused".equals(status);
        MatchingConsent match = matching.current(userId);
        boolean matchConsent = cn.aiditto.domain.consent.ConsentPolicy.allows(match);
        Optional<LocalDate> birthday = profileBirthday(userId);
        boolean ageOk = birthday.map(b -> Period.between(b, LocalDate.now(SHANGHAI)).getYears() >= 18)
                .orElse(false);
        boolean matchingBasic = consume && matchConsent && ageOk;
        String detail = birthday.isEmpty() ? "birthday_missing_for_match_eligibility" : null;
        if (birthday.isPresent() && !ageOk) detail = "under_age";
        return new ConsentEligibility(grant, revoke, consume, matchConsent, ageOk, matchingBasic, status, detail);
    }

    private ConsentDecision authorizeCurrent(ConsentConsumptionRequest request, Instant serverNow) {
        if (request.asOf() != null) {
            // Client-supplied asOf must not rewind revoke for CURRENT consumption.
            return ConsentDecision.deny(ConsentDenyReason.AS_OF_FORBIDDEN, ConsentEvaluationMode.CURRENT,
                    serverNow, "CURRENT mode rejects client asOf");
        }
        Instant asOf = serverNow;
        long userId = request.subjectUserId();
        ConsentPurpose purpose = request.purpose();

        ConsentEligibility eligibility = basicEligibility(userId);
        if (!eligibility.accountAllowsConsumption()) {
            return ConsentDecision.deny(ConsentDenyReason.ACCOUNT_INACTIVE, ConsentEvaluationMode.CURRENT,
                    asOf, eligibility.accountStatus());
        }

        if (purpose == ConsentPurpose.MATCH) {
            if (!eligibility.matchingConsentPresent()) {
                return ConsentDecision.deny(ConsentDenyReason.UNKNOWN, ConsentEvaluationMode.CURRENT,
                        asOf, "matching consent missing");
            }
            if (!eligibility.matchingAgeEligible()) {
                return ConsentDecision.deny(ConsentDenyReason.ACCOUNT_INELIGIBLE, ConsentEvaluationMode.CURRENT,
                        asOf, eligibility.detail());
            }
            // MATCH scopes are not V5 purpose scopes; empty required list is OK for MATCH pool gate.
            if (request.requiredDataScopes() != null && !request.requiredDataScopes().isEmpty()) {
                return ConsentDecision.deny(ConsentDenyReason.SCOPE_NOT_ALLOWED, ConsentEvaluationMode.CURRENT,
                        asOf, "MATCH does not authorize V5 data scopes");
            }
            MatchingConsent match = matching.current(userId);
            return ConsentDecision.allow(ConsentEvaluationMode.CURRENT, asOf, null, null, match.consentVersion());
        }

        if (!purpose.writableViaV5()) {
            return ConsentDecision.deny(ConsentDenyReason.UNKNOWN, ConsentEvaluationMode.CURRENT, asOf, "purpose");
        }

        // requiredDataScopes is mandatory for V5 data consumption (fail-closed).
        if (request.requiredDataScopes() == null || request.requiredDataScopes().isEmpty()) {
            return ConsentDecision.deny(ConsentDenyReason.EMPTY_SCOPE, ConsentEvaluationMode.CURRENT,
                    asOf, "requiredDataScopes required for consumption");
        }
        try {
            ConsentDataScope.normalizeWires(request.requiredDataScopes());
        } catch (IllegalArgumentException ex) {
            return ConsentDecision.deny(ConsentDenyReason.UNKNOWN_SCOPE, ConsentEvaluationMode.CURRENT,
                    asOf, ex.getMessage());
        }

        PurposeConsent current = store.current(userId, purpose);
        Optional<ConsentDenyReason> projectionDeny = PurposeConsentPolicy.denyReason(current, asOf);
        if (projectionDeny.isPresent()) {
            return ConsentDecision.deny(projectionDeny.get(), ConsentEvaluationMode.CURRENT, asOf, null);
        }

        Optional<ConsentDenyReason> allowedDeny =
                PurposeConsentPolicy.denyScopes(request.requiredDataScopes(), current.allowedDataScopes());
        if (allowedDeny.isPresent()) {
            return ConsentDecision.deny(allowedDeny.get(), ConsentEvaluationMode.CURRENT, asOf, null);
        }

        if (current.currentReceiptId() == null || current.currentReceiptId().isBlank()) {
            return ConsentDecision.deny(ConsentDenyReason.MISSING_RECEIPT, ConsentEvaluationMode.CURRENT, asOf, null);
        }
        Optional<ConsentReceipt> found = store.findReceipt(current.currentReceiptId());
        if (found.isEmpty()) {
            return ConsentDecision.deny(ConsentDenyReason.MISSING_RECEIPT, ConsentEvaluationMode.CURRENT, asOf, null);
        }
        ConsentReceipt receipt = found.get();
        Optional<ConsentDenyReason> bind = bindCurrent(current, receipt, request, asOf);
        if (bind.isPresent()) {
            return ConsentDecision.deny(bind.get(), ConsentEvaluationMode.CURRENT, asOf, null);
        }

        Optional<ConsentDenyReason> triple =
                bindAuthoritativePolicy(current, receipt, request.requiredDataScopes(), asOf);
        if (triple.isPresent()) {
            return ConsentDecision.deny(triple.get(), ConsentEvaluationMode.CURRENT, asOf, null);
        }

        return ConsentDecision.allow(ConsentEvaluationMode.CURRENT, asOf,
                receipt.receiptId(), receipt.receiptDigest(), current.consentVersion());
    }

    private ConsentDecision authorizeHistorical(ConsentConsumptionRequest request, Instant serverNow) {
        Instant asOf = request.asOf();
        if (asOf == null) {
            return ConsentDecision.deny(ConsentDenyReason.AS_OF_FORBIDDEN, ConsentEvaluationMode.HISTORICAL,
                    serverNow, "historical asOf required");
        }
        if (request.purpose() == ConsentPurpose.MATCH) {
            return ConsentDecision.deny(ConsentDenyReason.MATCH_HISTORY_LIMITED, ConsentEvaluationMode.HISTORICAL,
                    asOf, "legacy MATCH lacks complete historical receipts");
        }
        List<ConsentReceipt> history = store.history(request.subjectUserId(), request.purpose());
        if (history.isEmpty()) {
            return ConsentDecision.deny(ConsentDenyReason.HISTORICAL_UNVERIFIED, ConsentEvaluationMode.HISTORICAL,
                    asOf, "no receipts");
        }
        ConsentReceipt covering = null;
        for (ConsentReceipt r : history) {
            if (r.recordedAt() != null && r.recordedAt().isAfter(asOf)) {
                break; // do not use later grants to backfill
            }
            covering = r;
        }
        if (covering == null) {
            return ConsentDecision.deny(ConsentDenyReason.HISTORICAL_UNVERIFIED, ConsentEvaluationMode.HISTORICAL,
                    asOf, "no receipt at asOf");
        }
        Optional<ConsentDenyReason> integrity = PurposeConsentPolicy.denyReasonForReceipt(
                covering, request.purpose(), asOf, covering.receiptDigest());
        if (integrity.isPresent()) {
            return ConsentDecision.deny(integrity.get(), ConsentEvaluationMode.HISTORICAL, asOf, null);
        }
        if (request.requiredDataScopes() != null && !request.requiredDataScopes().isEmpty()) {
            Optional<ConsentDenyReason> scope =
                    PurposeConsentPolicy.denyScopes(request.requiredDataScopes(), covering.allowedDataScopes());
            if (scope.isPresent()) {
                return ConsentDecision.deny(scope.get(), ConsentEvaluationMode.HISTORICAL, asOf, null);
            }
        }
        return ConsentDecision.allow(ConsentEvaluationMode.HISTORICAL, asOf,
                covering.receiptId(), covering.receiptDigest(), covering.consentVersion());
    }

    private ConsentDecision authorizeReceiptIntegrity(ConsentConsumptionRequest request, Instant serverNow) {
        Instant asOf = request.asOf() == null ? serverNow : request.asOf();
        if (request.expectedReceiptId() == null || request.expectedReceiptId().isBlank()) {
            return ConsentDecision.deny(ConsentDenyReason.MISSING_RECEIPT, ConsentEvaluationMode.RECEIPT_INTEGRITY,
                    asOf, null);
        }
        Optional<ConsentReceipt> found = store.findReceipt(request.expectedReceiptId());
        if (found.isEmpty()) {
            return ConsentDecision.deny(ConsentDenyReason.MISSING_RECEIPT, ConsentEvaluationMode.RECEIPT_INTEGRITY,
                    asOf, null);
        }
        ConsentReceipt receipt = found.get();
        if (receipt.userId() != request.subjectUserId()) {
            return ConsentDecision.deny(ConsentDenyReason.SUBJECT_MISMATCH, ConsentEvaluationMode.RECEIPT_INTEGRITY,
                    asOf, null);
        }
        if (receipt.purpose() != request.purpose()) {
            return ConsentDecision.deny(ConsentDenyReason.PURPOSE_MISMATCH, ConsentEvaluationMode.RECEIPT_INTEGRITY,
                    asOf, null);
        }
        Optional<ConsentDenyReason> deny = PurposeConsentPolicy.denyReasonForReceipt(
                receipt, request.purpose(), asOf, request.expectedReceiptDigest());
        if (deny.isPresent()) {
            // Integrity mode reports digest/subject issues; GRANTED/EXPIRED still reported.
            return ConsentDecision.deny(deny.get(), ConsentEvaluationMode.RECEIPT_INTEGRITY, asOf,
                    "integrity-only; not a current consumption allow");
        }
        // Integrity verified — still not a current consumption allow.
        return ConsentDecision.deny(ConsentDenyReason.NOT_CONSUMPTION_GATE, ConsentEvaluationMode.RECEIPT_INTEGRITY,
                asOf, "integrity_ok_not_current_allow");
    }

    private Optional<ConsentDenyReason> bindCurrent(
            PurposeConsent current, ConsentReceipt receipt, ConsentConsumptionRequest request, Instant asOf) {
        if (receipt.userId() != current.userId()) return Optional.of(ConsentDenyReason.SUBJECT_MISMATCH);
        if (receipt.purpose() != current.purpose()) return Optional.of(ConsentDenyReason.PURPOSE_MISMATCH);
        if (receipt.consentVersion() != current.consentVersion()) {
            return Optional.of(ConsentDenyReason.RECEIPT_BINDING_MISMATCH);
        }
        if (current.receiptDigest() == null
                || !current.receiptDigest().equalsIgnoreCase(receipt.receiptDigest())) {
            return Optional.of(ConsentDenyReason.RECEIPT_BINDING_MISMATCH);
        }
        if (!ConsentDataScope.sameSet(current.allowedDataScopes(), receipt.allowedDataScopes())) {
            return Optional.of(ConsentDenyReason.RECEIPT_BINDING_MISMATCH);
        }
        // Projection ↔ receipt policy/statement fields must agree before consulting catalog.
        if (current.policyVersion() == null || current.policyVersion().isBlank()
                || receipt.policyVersion() == null || receipt.policyVersion().isBlank()) {
            return Optional.of(ConsentDenyReason.POLICY_NOT_ALLOWED);
        }
        if (!current.policyVersion().equals(receipt.policyVersion())) {
            return Optional.of(ConsentDenyReason.RECEIPT_BINDING_MISMATCH);
        }
        if (current.statementDigest() == null
                || !current.statementDigest().matches("(?i)^[0-9a-f]{64}$")
                || receipt.statementDigest() == null
                || !receipt.statementDigest().matches("(?i)^[0-9a-f]{64}$")) {
            return Optional.of(ConsentDenyReason.POLICY_MISMATCH);
        }
        if (!current.statementDigest().equalsIgnoreCase(receipt.statementDigest())) {
            return Optional.of(ConsentDenyReason.RECEIPT_BINDING_MISMATCH);
        }
        Optional<ConsentDenyReason> receiptDeny = PurposeConsentPolicy.denyReasonForReceipt(
                receipt, current.purpose(), asOf, receipt.receiptDigest());
        if (receiptDeny.isPresent()) return receiptDeny;
        if (request.expectedReceiptId() != null && !request.expectedReceiptId().isBlank()
                && !request.expectedReceiptId().equals(receipt.receiptId())) {
            return Optional.of(ConsentDenyReason.STALE_RECEIPT);
        }
        if (request.expectedReceiptDigest() != null && !request.expectedReceiptDigest().isBlank()
                && !request.expectedReceiptDigest().equalsIgnoreCase(receipt.receiptDigest())) {
            return Optional.of(ConsentDenyReason.RECEIPT_DIGEST_MISMATCH);
        }
        if (request.expectedConsentVersion() != null
                && request.expectedConsentVersion() != current.consentVersion()) {
            return Optional.of(ConsentDenyReason.STALE_RECEIPT);
        }
        return Optional.empty();
    }

    /**
     * Third authority: catalog policy must exist, match stored/computed digests, match the receipt's
     * confirmed statementDigest, be active, and constrain scopes (with receipt scopes).
     */
    private Optional<ConsentDenyReason> bindAuthoritativePolicy(
            PurposeConsent current, ConsentReceipt receipt, List<String> required, Instant asOf) {
        Optional<ConsentPolicyCatalog.Policy> found =
                policies.find(current.purpose(), current.policyVersion());
        if (found.isEmpty()) {
            return Optional.of(ConsentDenyReason.POLICY_NOT_ALLOWED);
        }
        ConsentPolicyCatalog.Policy policy = found.get();
        if (!policy.digestIntegrityOk()) {
            return Optional.of(ConsentDenyReason.POLICY_MISMATCH);
        }
        if (!policy.storedStatementDigest().equalsIgnoreCase(receipt.statementDigest())) {
            return Optional.of(ConsentDenyReason.POLICY_MISMATCH);
        }
        if (!policy.active()) {
            return Optional.of(ConsentDenyReason.POLICY_NOT_ALLOWED);
        }
        if (policy.markedDev() && policies.productionRuntime()) {
            return Optional.of(ConsentDenyReason.DEV_POLICY_FORBIDDEN);
        }
        Optional<ConsentDenyReason> vsReceipt =
                PurposeConsentPolicy.denyScopes(required, receipt.allowedDataScopes());
        if (vsReceipt.isPresent()) return vsReceipt;
        Optional<ConsentDenyReason> vsPolicy =
                PurposeConsentPolicy.denyScopes(required, policy.allowedDataScopes());
        if (vsPolicy.isPresent()) return vsPolicy;
        return Optional.empty();
    }

    private Optional<ConsentDenyReason> statusOnlyDeny(long userId, ConsentPurpose purpose) {
        Instant asOf = Times.millis(clock.instant());
        ConsentEligibility eligibility = basicEligibility(userId);
        if (!eligibility.accountAllowsConsumption()) {
            return Optional.of(ConsentDenyReason.ACCOUNT_INACTIVE);
        }
        if (purpose == ConsentPurpose.MATCH) {
            // Status-only: matching consent + account. Full age/student pool eligibility is
            // authorizeCurrentConsumption / basicEligibility.matchingBasicEligible (M4 expands).
            if (!eligibility.matchingConsentPresent()) {
                MatchingConsent match = matching.current(userId);
                return Optional.of(match.consentStatus() == ConsentStatus.REVOKED
                        ? ConsentDenyReason.REVOKED : ConsentDenyReason.UNKNOWN);
            }
            return Optional.empty();
        }
        return PurposeConsentPolicy.denyReason(store.current(userId, purpose), asOf);
    }

    private void maybeFailAfterReceiptForTest() {
        if (failAfterReceiptForTest) {
            failAfterReceiptForTest = false;
            throw new IllegalStateException("forced consent write failure for IT");
        }
    }

    private String accountStatus(long userId) {
        return jdbc.query("""
                SELECT status FROM \"user\" WHERE id = ?
                """, (rs, n) -> rs.getString(1), userId).stream().findFirst().orElse(null);
    }

    private Optional<LocalDate> profileBirthday(long userId) {
        List<java.sql.Date> rows = jdbc.query("""
                SELECT birthday FROM profile WHERE user_id = ?
                """, (rs, n) -> rs.getDate(1), userId);
        if (!rows.isEmpty() && rows.get(0) != null) {
            return Optional.of(rows.get(0).toLocalDate());
        }
        // In-progress onboarding may have answered birthday before profile projection.
        List<String> answers = jdbc.query("""
                SELECT TRIM(BOTH '"' FROM value_json::text) FROM onboarding_answer
                WHERE user_id = ? AND question_id = 'birthday'
                """, (rs, n) -> rs.getString(1), userId);
        if (answers.isEmpty() || answers.get(0) == null || answers.get(0).isBlank()) {
            return Optional.empty();
        }
        try {
            return Optional.of(LocalDate.parse(answers.get(0).trim()));
        } catch (Exception ignored) {
            return Optional.empty();
        }
    }

    private static boolean isDeletingOrDeactivated(String status) {
        return User.DELETING.equals(status) || User.DEACTIVATED.equals(status)
                || "suspended".equals(status) || "banned".equals(status) || "purged".equals(status);
    }

    private static Map<String, Object> putResponse(boolean replayed, ConsentReceipt operation, PurposeConsent current) {
        Map<String, Object> body = new LinkedHashMap<>(view(current));
        body.put("replayed", replayed);
        body.put("operationReceipt", receiptView(operation));
        body.put("currentConsent", view(current));
        return body;
    }

    private static Map<String, Object> receiptView(ConsentReceipt receipt) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("receiptId", receipt.receiptId());
        body.put("purpose", receipt.purpose().name());
        body.put("status", receipt.status().name());
        body.put("consentVersion", receipt.consentVersion());
        body.put("policyVersion", receipt.policyVersion());
        body.put("statementDigest", receipt.statementDigest());
        body.put("allowedDataScopes", receipt.allowedDataScopes());
        body.put("receiptDigest", receipt.receiptDigest());
        body.put("issuedAt", Times.iso(receipt.issuedAt()));
        body.put("effectiveAt", Times.iso(receipt.effectiveAt()));
        body.put("revokedAt", receipt.revokedAt() == null ? null : Times.iso(receipt.revokedAt()));
        body.put("source", receipt.source());
        return body;
    }

    static Map<String, Object> view(PurposeConsent consent) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("purpose", consent.purpose().name());
        body.put("status", consent.status().name());
        body.put("consentVersion", consent.consentVersion());
        body.put("policyVersion", consent.policyVersion());
        body.put("statementDigest", consent.statementDigest());
        body.put("allowedDataScopes", consent.allowedDataScopes());
        body.put("receiptId", consent.currentReceiptId());
        body.put("receiptDigest", consent.receiptDigest() == null ? "" : consent.receiptDigest());
        body.put("grantedAt", consent.grantedAt() == null ? null : Times.iso(consent.grantedAt()));
        body.put("effectiveAt", consent.effectiveAt() == null ? null : Times.iso(consent.effectiveAt()));
        body.put("revokedAt", consent.revokedAt() == null ? null : Times.iso(consent.revokedAt()));
        body.put("expiresAt", consent.expiresAt() == null ? null : Times.iso(consent.expiresAt()));
        body.put("updatedAt", consent.updatedAt() == null ? null : Times.iso(consent.updatedAt()));
        body.put("writer", "V5");
        body.put("statusOnly", true);
        body.put("consumptionGate", "authorizeCurrentConsumption");
        return body;
    }

    static Map<String, Object> matchView(MatchingConsent consent) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("purpose", ConsentPurpose.MATCH.name());
        body.put("status", consent.consentStatus().name());
        body.put("consentVersion", consent.consentVersion());
        body.put("policyVersion", consent.policyVersion());
        body.put("receiptDigest", "");
        body.put("grantedAt", consent.grantedAt() == null ? null : Times.iso(consent.grantedAt()));
        body.put("revokedAt", consent.revokedAt() == null ? null : Times.iso(consent.revokedAt()));
        body.put("updatedAt", consent.updatedAt() == null ? null : Times.iso(consent.updatedAt()));
        body.put("writer", "LEGACY_MATCHING_CONSENT");
        body.put("writePath", "/api/me/matching-consent");
        body.put("historyLimited", true);
        body.put("statusOnly", true);
        body.put("consumptionGate", "authorizeCurrentConsumption");
        return body;
    }
}
