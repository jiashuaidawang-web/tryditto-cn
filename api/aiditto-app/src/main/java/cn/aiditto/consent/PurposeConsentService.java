package cn.aiditto.consent;

import cn.aiditto.account.User;
import cn.aiditto.account.UserLock;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.consent.ConsentDenyReason;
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
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

/**
 * Purpose-specific consent authority for V5 writable purposes.
 * MATCH remains on {@link MatchingConsentService}; this service refuses MATCH writes.
 */
@Service
public class PurposeConsentService {
    private final PurposeConsentStore store;
    private final ConsentPolicyCatalog policies;
    private final MatchingConsentService matching;
    private final UserLock userLock;
    private final JdbcTemplate jdbc;
    private final Clock clock;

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
        body.put("statementText", policy.statementText());
        body.put("allowedDataScopes", policy.allowedDataScopes());
        body.put("markedDev", policy.markedDev());
        body.put("legalComplianceCertified", false);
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
        requireOperableAccount(actorUserId);

        String requestDigest = ConsentReceiptDigest.requestDigest(status, policyVersion, statementDigest);
        Optional<PurposeConsentStore.IdempotencyRow> existing =
                store.findIdempotency(actorUserId, purpose, idempotencyKey);
        if (existing.isPresent()) {
            PurposeConsentStore.IdempotencyRow row = existing.get();
            if (!row.requestDigest().equals(requestDigest)) {
                throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT, "同幂等键正文不一致");
            }
            return view(store.current(actorUserId, purpose));
        }

        Instant now = Times.millis(clock.instant());
        PurposeConsent current = store.current(actorUserId, purpose);

        ConsentPolicyCatalog.Policy policy;
        List<String> scopes;
        String resolvedPolicyVersion;
        String resolvedStatementDigest;
        if (status == ConsentStatus.GRANTED) {
            policy = policies.requireMatchingGrantPolicy(purpose, policyVersion, statementDigest);
            scopes = policy.allowedDataScopes();
            resolvedPolicyVersion = policy.policyVersion();
            resolvedStatementDigest = policy.statementDigest();
        } else {
            // Revoke must not be blocked by inability to supply the latest policy text.
            resolvedPolicyVersion = policyVersion == null || policyVersion.isBlank()
                    ? (current.policyVersion() == null ? "revoke-without-policy" : current.policyVersion())
                    : policyVersion;
            resolvedStatementDigest = statementDigest == null || statementDigest.isBlank()
                    ? (current.statementDigest() == null ? ("0".repeat(64)) : current.statementDigest())
                    : statementDigest.toLowerCase();
            scopes = current.allowedDataScopes();
            if (scopes.isEmpty()) {
                scopes = policies.active(purpose).map(ConsentPolicyCatalog.Policy::allowedDataScopes).orElse(List.of());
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
        store.saveCurrent(next);
        store.saveIdempotency(actorUserId, purpose, idempotencyKey, requestDigest, receiptId, now);
        return view(next);
    }

    /** Consumer gate for M2+ — fail-closed. Does not accept client success flags. */
    public Optional<ConsentDenyReason> checkConsumable(long userId, ConsentPurpose purpose, Instant asOf) {
        if (purpose == ConsentPurpose.MATCH) {
            MatchingConsent match = matching.current(userId);
            return cn.aiditto.domain.consent.ConsentPolicy.allows(match)
                    ? Optional.empty()
                    : Optional.of(match.consentStatus() == ConsentStatus.REVOKED
                    ? ConsentDenyReason.REVOKED
                    : ConsentDenyReason.UNKNOWN);
        }
        if (!accountAllowsConsumption(userId)) {
            return Optional.of(ConsentDenyReason.ACCOUNT_INACTIVE);
        }
        return PurposeConsentPolicy.denyReason(store.current(userId, purpose), asOf);
    }

    public boolean allows(long userId, ConsentPurpose purpose, Instant asOf) {
        return checkConsumable(userId, purpose, asOf).isEmpty();
    }

    /**
     * Verifies an historical receipt against server recomputation and current projection.
     * An old GRANTED receipt cannot authorize new consumption after a later revoke.
     */
    public Optional<ConsentDenyReason> checkReceiptForNewConsumption(
            long userId, ConsentPurpose purpose, String receiptId, Instant asOf) {
        Optional<ConsentReceipt> found = store.findReceipt(receiptId);
        if (found.isEmpty()) return Optional.of(ConsentDenyReason.MISSING);
        ConsentReceipt receipt = found.get();
        if (receipt.userId() != userId) return Optional.of(ConsentDenyReason.PURPOSE_MISMATCH);
        Optional<ConsentDenyReason> receiptDeny =
                PurposeConsentPolicy.denyReasonForReceipt(receipt, purpose, asOf, receipt.receiptDigest());
        if (receiptDeny.isPresent()) return receiptDeny;
        PurposeConsent current = store.current(userId, purpose);
        if (!PurposeConsentPolicy.allows(current, asOf)) {
            return PurposeConsentPolicy.denyReason(current, asOf);
        }
        if (current.currentReceiptId() != null && !current.currentReceiptId().equals(receiptId)
                && current.consentVersion() > receipt.consentVersion()) {
            // Stale granted receipt after a later state change.
            if (current.status() != ConsentStatus.GRANTED
                    || current.receiptDigest() == null
                    || !current.receiptDigest().equals(receipt.receiptDigest())) {
                return Optional.of(ConsentDenyReason.REVOKED);
            }
        }
        return Optional.empty();
    }

    @Transactional
    public void revokeAllWritableForErasure(long userId) {
        Instant now = Times.millis(clock.instant());
        for (ConsentPurpose purpose : List.of(
                ConsentPurpose.PERSONAL_LEARNING,
                ConsentPurpose.GLOBAL_MODEL_TRAINING,
                ConsentPurpose.MODEL_PROCESSING)) {
            PurposeConsent current = store.current(userId, purpose);
            if (current.status() == ConsentStatus.REVOKED && current.consentVersion() > 0) continue;
            String receiptId = "cr_erase_" + purpose.name().toLowerCase() + "_" + userId + "_" + now.toEpochMilli();
            String policyVersion = current.policyVersion() == null ? "account-erasure" : current.policyVersion();
            String statementDigest = current.statementDigest() == null ? ("0".repeat(64)) : current.statementDigest();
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

    private void requireOperableAccount(long userId) {
        String status = jdbc.query("""
                SELECT status FROM \"user\" WHERE id = ?
                """, (rs, n) -> rs.getString(1), userId).stream().findFirst().orElse(null);
        if (status == null) throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        if (User.DELETING.equals(status) || "purged".equals(status) || "banned".equals(status)
                || User.DEACTIVATED.equals(status) || "suspended".equals(status)) {
            throw new DomainException(ErrorCode.ACCOUNT_INACTIVE, "账号状态不允许授权操作");
        }
    }

    private boolean accountAllowsConsumption(long userId) {
        String status = jdbc.query("""
                SELECT status FROM \"user\" WHERE id = ?
                """, (rs, n) -> rs.getString(1), userId).stream().findFirst().orElse(null);
        if (status == null) return false;
        return User.ACTIVE.equals(status) || User.ONBOARDING.equals(status) || "paused".equals(status);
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
        body.put("revokedAt", consent.revokedAt() == null ? null : Times.iso(consent.revokedAt()));
        body.put("expiresAt", consent.expiresAt() == null ? null : Times.iso(consent.expiresAt()));
        body.put("updatedAt", consent.updatedAt() == null ? null : Times.iso(consent.updatedAt()));
        body.put("writer", "V5");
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
        return body;
    }
}
