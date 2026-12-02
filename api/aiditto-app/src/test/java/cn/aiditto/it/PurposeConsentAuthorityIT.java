package cn.aiditto.it;

import cn.aiditto.consent.ConsentPolicyCatalog;
import cn.aiditto.consent.PurposeConsentService;
import cn.aiditto.domain.consent.ConsentConsumptionRequest;
import cn.aiditto.domain.consent.ConsentDecision;
import cn.aiditto.domain.consent.ConsentDenyReason;
import cn.aiditto.domain.consent.ConsentEvaluationMode;
import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentReceiptDigest;
import cn.aiditto.domain.consent.ConsentStatus;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.JdbcTemplate;
import tools.jackson.databind.JsonNode;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * R10-M1 acceptance counter-examples for unified CURRENT gate + three-way authority binding.
 * All assertions go through {@link PurposeConsentService} production entrypoints.
 */
class PurposeConsentAuthorityIT extends ApiIT {
    private static final HttpClient HTTP = HttpClient.newHttpClient();

    @Autowired PurposeConsentService purposes;
    @Autowired ConsentPolicyCatalog catalog;
    @Autowired JdbcTemplate jdbc;

    @AfterEach
    void clearProductionOverride() {
        catalog.overrideProductionRuntimeForTest(null);
    }

    @Test
    void threeWayBindingAndLegacyGateCounterExamples() throws Exception {
        String token = login(randomPhone());
        long userId = meId(token);
        ConsentPolicyCatalog.Policy learning = catalog.active(ConsentPurpose.PERSONAL_LEARNING).orElseThrow();
        List<String> scope = List.of(learning.allowedDataScopes().get(0));

        assertThat(putConsent(token, "PERSONAL_LEARNING", "GRANTED",
                learning.policyVersion(), learning.statementDigest(), "auth-learn-1").status()).isEqualTo(200);

        String receiptId = jdbc.queryForObject("""
                SELECT current_receipt_id FROM v5_purpose_consent
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, String.class, userId);

        ConsentDecision ok = purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "authority-it");
        assertThat(ok.allowed()).isTrue();
        assertThat(ok.mode()).isEqualTo(ConsentEvaluationMode.CURRENT);

        // A — projection policyVersion ≠ receipt
        jdbc.update("""
                UPDATE v5_purpose_consent SET policy_version = 'forged-policy-v9'
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, userId);
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "A").denyReason())
                .isEqualTo(ConsentDenyReason.RECEIPT_BINDING_MISMATCH);
        jdbc.update("""
                UPDATE v5_purpose_consent SET policy_version = ?
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, learning.policyVersion(), userId);

        // B — projection statementDigest ≠ receipt
        jdbc.update("""
                UPDATE v5_purpose_consent SET statement_digest = ?
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, "a".repeat(64), userId);
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "B").denyReason())
                .isEqualTo(ConsentDenyReason.RECEIPT_BINDING_MISMATCH);
        jdbc.update("""
                UPDATE v5_purpose_consent SET statement_digest = ?
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, learning.statementDigest(), userId);

        // C — authority policy text+digest changed; cannot impersonate original confirmation
        String originalText = jdbc.queryForObject("""
                SELECT statement_text FROM v5_consent_policy
                WHERE purpose = 'PERSONAL_LEARNING' AND policy_version = ?
                """, String.class, learning.policyVersion());
        String originalDigest = learning.statementDigest();
        String forgedText = originalText + " FORGED";
        String forgedDigest = ConsentReceiptDigest.statementDigest(forgedText);
        jdbc.update("""
                UPDATE v5_consent_policy SET statement_text = ?, statement_digest = ?
                WHERE purpose = 'PERSONAL_LEARNING' AND policy_version = ?
                """, forgedText, forgedDigest, learning.policyVersion());
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "C").denyReason())
                .isEqualTo(ConsentDenyReason.POLICY_MISMATCH);
        jdbc.update("""
                UPDATE v5_consent_policy SET statement_text = ?, statement_digest = ?
                WHERE purpose = 'PERSONAL_LEARNING' AND policy_version = ?
                """, originalText, originalDigest, learning.policyVersion());

        // D — policy scopes shrink incompatibly
        jdbc.update("""
                UPDATE v5_consent_policy SET allowed_scopes = CAST(? AS JSONB)
                WHERE purpose = 'PERSONAL_LEARNING' AND policy_version = ?
                """, "[\"own_questionnaire\"]", learning.policyVersion());
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "D").denyReason())
                .isEqualTo(ConsentDenyReason.SCOPE_NOT_ALLOWED);
        jdbc.update("""
                UPDATE v5_consent_policy SET allowed_scopes = CAST(? AS JSONB)
                WHERE purpose = 'PERSONAL_LEARNING' AND policy_version = ?
                """, JsonScopes(learning.allowedDataScopes()), learning.policyVersion());

        // E — empty / missing policyVersion on projection
        jdbc.update("""
                UPDATE v5_purpose_consent SET policy_version = NULL
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, userId);
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "E").denyReason())
                .isEqualTo(ConsentDenyReason.POLICY_NOT_ALLOWED);
        jdbc.update("""
                UPDATE v5_purpose_consent SET policy_version = ?
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, learning.policyVersion(), userId);

        // F — stale receipt after re-grant
        assertThat(putConsent(token, "PERSONAL_LEARNING", "GRANTED",
                learning.policyVersion(), learning.statementDigest(), "auth-learn-2").status()).isEqualTo(200);
        assertThat(purposes.checkReceiptForNewConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, receiptId, Instant.parse("2026-03-02T12:00:00Z")))
                .contains(ConsentDenyReason.STALE_RECEIPT);
        assertThat(purposes.authorize(new ConsentConsumptionRequest(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, receiptId, null, null, "F",
                ConsentEvaluationMode.CURRENT, null)).denyReason())
                .isIn(ConsentDenyReason.STALE_RECEIPT, ConsentDenyReason.RECEIPT_BINDING_MISMATCH);

        // G — status / receipt helpers cannot bypass CURRENT
        assertThat(purposes.statusAllows(userId, ConsentPurpose.PERSONAL_LEARNING)).isTrue();
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, List.of(), "G-empty").denyReason())
                .isEqualTo(ConsentDenyReason.EMPTY_SCOPE);
        String currentReceipt = jdbc.queryForObject("""
                SELECT current_receipt_id FROM v5_purpose_consent
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, String.class, userId);
        assertThat(purposes.checkReceiptForNewConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, currentReceipt, Instant.now()))
                .contains(ConsentDenyReason.NOT_CONSUMPTION_GATE);
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "G-ok").allowed()).isTrue();

        // H — DEV policy grant + CURRENT consumption denied under forced production runtime
        catalog.overrideProductionRuntimeForTest(true);
        ConsentPolicyCatalog.Policy training = catalog.active(ConsentPurpose.GLOBAL_MODEL_TRAINING).orElseThrow();
        Resp prodGrant = putConsent(token, "GLOBAL_MODEL_TRAINING", "GRANTED",
                training.policyVersion(), training.statementDigest(), "auth-prod-grant");
        assertThat(prodGrant.status()).isEqualTo(409);
        assertThat(prodGrant.code()).isEqualTo("CONSENT_POLICY_MISMATCH");
        // Seed a grant while non-prod, then force prod for consumption.
        catalog.overrideProductionRuntimeForTest(false);
        assertThat(putConsent(token, "GLOBAL_MODEL_TRAINING", "GRANTED",
                training.policyVersion(), training.statementDigest(), "auth-train-seed").status()).isEqualTo(200);
        catalog.overrideProductionRuntimeForTest(true);
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.GLOBAL_MODEL_TRAINING,
                List.of(training.allowedDataScopes().get(0)), "H-consume").denyReason())
                .isEqualTo(ConsentDenyReason.DEV_POLICY_FORBIDDEN);
        catalog.overrideProductionRuntimeForTest(null);

        // I — inactive policy blocks new consumption; revoke still works
        jdbc.update("UPDATE v5_consent_policy SET active = FALSE WHERE purpose = 'GLOBAL_MODEL_TRAINING'");
        assertThat(purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.GLOBAL_MODEL_TRAINING,
                List.of(training.allowedDataScopes().get(0)), "I-consume").denyReason())
                .isEqualTo(ConsentDenyReason.POLICY_NOT_ALLOWED);
        assertThat(putConsent(token, "GLOBAL_MODEL_TRAINING", "REVOKED", null, null, "auth-train-revoke").status())
                .isEqualTo(200);
        jdbc.update("UPDATE v5_consent_policy SET active = TRUE WHERE purpose = 'GLOBAL_MODEL_TRAINING'");

        // J — HISTORICAL allow must not be treated as CURRENT
        Instant asOf = Instant.parse("2099-01-01T00:00:00Z");
        ConsentDecision historical = purposes.authorize(new ConsentConsumptionRequest(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, null, null, null, "J",
                ConsentEvaluationMode.HISTORICAL, asOf));
        assertThat(historical.mode()).isEqualTo(ConsentEvaluationMode.HISTORICAL);
        // Even if historical evaluates, CURRENT remains the only consumption contract.
        ConsentDecision current = purposes.authorizeCurrentConsumption(
                userId, ConsentPurpose.PERSONAL_LEARNING, scope, "J-current");
        assertThat(current.mode()).isEqualTo(ConsentEvaluationMode.CURRENT);
        assertThat(historical.mode()).isNotEqualTo(ConsentEvaluationMode.CURRENT);
        if (historical.allowed()) {
            assertThat(historical.mode()).isEqualTo(ConsentEvaluationMode.HISTORICAL);
        }
    }

    private static String JsonScopes(List<String> scopes) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < scopes.size(); i++) {
            if (i > 0) sb.append(',');
            sb.append('"').append(scopes.get(i)).append('"');
        }
        return sb.append(']').toString();
    }

    private long meId(String token) {
        return Long.parseLong(call("GET", "/api/me", null, token).body().get("id").asString());
    }

    private Resp putConsent(String token, String purpose, String status,
                            String policyVersion, String statementDigest, String idemKey) {
        try {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("status", status);
            if (policyVersion != null) body.put("policyVersion", policyVersion);
            if (statementDigest != null) body.put("statementDigest", statementDigest);
            byte[] payload = JSON.writeValueAsString(body).getBytes();
            HttpRequest.Builder b = HttpRequest.newBuilder(
                            URI.create("http://127.0.0.1:" + port + "/api/v5/me/consents/" + purpose))
                    .method("PUT", HttpRequest.BodyPublishers.ofByteArray(payload))
                    .header("Content-Type", "application/json")
                    .header("Idempotency-Key", idemKey);
            if (token != null) b.header("Authorization", "Bearer " + token);
            HttpResponse<byte[]> r = HTTP.send(b.build(), HttpResponse.BodyHandlers.ofByteArray());
            String type = r.headers().firstValue("Content-Type").orElse("");
            JsonNode json = r.body().length > 0 && type.contains("json") ? JSON.readTree(r.body()) : null;
            return new Resp(r.statusCode(), json, r.headers(), r.body());
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }
}
