package cn.aiditto.it;

import cn.aiditto.consent.ConsentPolicyCatalog;
import cn.aiditto.consent.PurposeConsentService;
import cn.aiditto.domain.consent.ConsentDenyReason;
import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentStatus;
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
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * R10-M1 purpose-consent scenarios A–V against disposable PostgreSQL.
 * MATCH authority stays on {@code /api/me/matching-consent}.
 */
class PurposeConsentIT extends ApiIT {
    private static final Instant AS_OF = Instant.parse("2026-03-02T12:00:00Z");
    private static final HttpClient HTTP = HttpClient.newHttpClient();

    @Autowired PurposeConsentService purposes;
    @Autowired ConsentPolicyCatalog catalog;
    @Autowired JdbcTemplate jdbc;

    @Test
    void scenarioMatrixAtoV() throws Exception {
        String tokenA = login(randomPhone());
        long userA = meId(tokenA);
        String tokenB = login(randomPhone());
        long userB = meId(tokenB);

        // A — defaults UNKNOWN
        JsonNode listA = call("GET", "/api/v5/me/consents", null, tokenA).body();
        assertThat(statusOf(listA, "MATCH")).isEqualTo("UNKNOWN");
        assertThat(statusOf(listA, "PERSONAL_LEARNING")).isEqualTo("UNKNOWN");
        assertThat(statusOf(listA, "GLOBAL_MODEL_TRAINING")).isEqualTo("UNKNOWN");
        assertThat(purposes.allows(userA, ConsentPurpose.PERSONAL_LEARNING, AS_OF)).isFalse();
        assertThat(purposes.allows(userA, ConsentPurpose.GLOBAL_MODEL_TRAINING, AS_OF)).isFalse();

        // K — unauthenticated rejected
        assertThat(call("GET", "/api/v5/me/consents", null, null).status()).isEqualTo(401);

        ConsentPolicyCatalog.Policy learning = catalog.active(ConsentPurpose.PERSONAL_LEARNING).orElseThrow();
        ConsentPolicyCatalog.Policy training = catalog.active(ConsentPurpose.GLOBAL_MODEL_TRAINING).orElseThrow();

        // U — MATCH not dual-written via V5
        Resp matchPut = putConsent(tokenA, "MATCH", "GRANTED", learning.policyVersion(), learning.statementDigest(), "match-key");
        assertThat(matchPut.status()).isEqualTo(409);
        assertThat(matchPut.code()).isEqualTo("MATCH_CONSENT_USE_LEGACY");
        assertThat(call("GET", "/api/me/matching-consent", null, tokenA).body().get("consentStatus").asString())
                .isEqualTo("UNKNOWN");

        // B — grant MATCH only via legacy; others unchanged
        assertThat(call("POST", "/api/me/matching-consent", null, tokenA).status()).isEqualTo(200);
        listA = call("GET", "/api/v5/me/consents", null, tokenA).body();
        assertThat(statusOf(listA, "MATCH")).isEqualTo("GRANTED");
        assertThat(statusOf(listA, "PERSONAL_LEARNING")).isEqualTo("UNKNOWN");
        assertThat(statusOf(listA, "GLOBAL_MODEL_TRAINING")).isEqualTo("UNKNOWN");
        assertThat(purposes.allows(userA, ConsentPurpose.MATCH, AS_OF)).isTrue();

        // R/S — bad policy / statement rejected
        Resp badPolicy = putConsent(tokenA, "PERSONAL_LEARNING", "GRANTED", "no-such-policy", learning.statementDigest(), "bad-pol");
        assertThat(badPolicy.status()).isEqualTo(409);
        assertThat(badPolicy.code()).isEqualTo("CONSENT_POLICY_MISMATCH");
        Resp badDigest = putConsent(tokenA, "PERSONAL_LEARNING", "GRANTED", learning.policyVersion(), "a".repeat(64), "bad-dig");
        assertThat(badDigest.status()).isEqualTo(409);
        assertThat(badDigest.code()).isEqualTo("CONSENT_POLICY_MISMATCH");
        assertThat(statusOf(call("GET", "/api/v5/me/consents", null, tokenA).body(), "PERSONAL_LEARNING"))
                .isEqualTo("UNKNOWN");

        // C — grant personal learning only
        Resp grantLearn = putConsent(tokenA, "PERSONAL_LEARNING", "GRANTED",
                learning.policyVersion(), learning.statementDigest(), "learn-1");
        assertThat(grantLearn.status()).isEqualTo(200);
        assertThat(grantLearn.body().get("status").asString()).isEqualTo("GRANTED");
        assertThat(grantLearn.body().get("receiptDigest").asString()).matches("[0-9a-f]{64}");
        listA = call("GET", "/api/v5/me/consents", null, tokenA).body();
        assertThat(statusOf(listA, "PERSONAL_LEARNING")).isEqualTo("GRANTED");
        assertThat(statusOf(listA, "GLOBAL_MODEL_TRAINING")).isEqualTo("UNKNOWN");
        assertThat(purposes.allows(userA, ConsentPurpose.PERSONAL_LEARNING, AS_OF)).isTrue();
        assertThat(purposes.allows(userA, ConsentPurpose.GLOBAL_MODEL_TRAINING, AS_OF)).isFalse();

        // D — independent global training grant
        Resp grantTrain = putConsent(tokenA, "GLOBAL_MODEL_TRAINING", "GRANTED",
                training.policyVersion(), training.statementDigest(), "train-1");
        assertThat(grantTrain.status()).isEqualTo(200);
        String trainReceipt = grantTrain.body().get("receiptId").asString();
        String trainDigest = grantTrain.body().get("receiptDigest").asString();
        assertThat(purposes.allows(userA, ConsentPurpose.GLOBAL_MODEL_TRAINING, AS_OF)).isTrue();

        // M — same idempotency key + body returns operation receipt (not a new write)
        int receiptsBefore = receiptCount(userA, "GLOBAL_MODEL_TRAINING");
        Resp replay = putConsent(tokenA, "GLOBAL_MODEL_TRAINING", "GRANTED",
                training.policyVersion(), training.statementDigest(), "train-1");
        assertThat(replay.status()).isEqualTo(200);
        assertThat(replay.body().get("replayed").asBoolean()).isTrue();
        assertThat(replay.body().get("operationReceipt").get("receiptId").asString()).isEqualTo(trainReceipt);
        assertThat(replay.body().get("currentConsent").get("receiptId").asString()).isEqualTo(trainReceipt);
        assertThat(receiptCount(userA, "GLOBAL_MODEL_TRAINING")).isEqualTo(receiptsBefore);

        // N — same key different body → 409
        Resp conflict = putConsent(tokenA, "GLOBAL_MODEL_TRAINING", "REVOKED",
                training.policyVersion(), training.statementDigest(), "train-1");
        assertThat(conflict.status()).isEqualTo(409);
        assertThat(conflict.code()).isEqualTo("IDEMPOTENCY_CONFLICT");

        // O — different users' keys isolated
        Resp bSameKey = putConsent(tokenB, "GLOBAL_MODEL_TRAINING", "GRANTED",
                training.policyVersion(), training.statementDigest(), "train-1");
        assertThat(bSameKey.status()).isEqualTo(200);
        assertThat(statusOf(call("GET", "/api/v5/me/consents", null, tokenB).body(), "GLOBAL_MODEL_TRAINING"))
                .isEqualTo("GRANTED");

        // E — revoke training; MATCH unchanged (revoke may omit policy fields)
        Resp revokeTrain = putConsent(tokenA, "GLOBAL_MODEL_TRAINING", "REVOKED",
                null, null, "train-revoke-1");
        assertThat(revokeTrain.status()).isEqualTo(200);
        assertThat(revokeTrain.body().get("status").asString()).isEqualTo("REVOKED");
        assertThat(statusOf(call("GET", "/api/v5/me/consents", null, tokenA).body(), "MATCH")).isEqualTo("GRANTED");
        assertThat(call("GET", "/api/me/matching-consent", null, tokenA).body().get("consentStatus").asString())
                .isEqualTo("GRANTED");
        assertThat(purposes.allows(userA, ConsentPurpose.GLOBAL_MODEL_TRAINING, AS_OF)).isFalse();
        assertThat(purposes.allows(userA, ConsentPurpose.PERSONAL_LEARNING, AS_OF)).isTrue();

        // I/T — old training receipt cannot authorize new consumption after revoke
        Optional<ConsentDenyReason> oldDenied =
                purposes.checkReceiptForNewConsumption(userA, ConsentPurpose.GLOBAL_MODEL_TRAINING, trainReceipt, AS_OF);
        assertThat(oldDenied).isPresent();
        assertThat(purposes.checkConsumable(userA, ConsentPurpose.GLOBAL_MODEL_TRAINING, AS_OF))
                .contains(ConsentDenyReason.REVOKED);

        // M1-FINAL — grant-revoke-replay of train-1 keeps V1 operation receipt; current stays REVOKED
        Resp replayAfterRevoke = putConsent(tokenA, "GLOBAL_MODEL_TRAINING", "GRANTED",
                training.policyVersion(), training.statementDigest(), "train-1");
        assertThat(replayAfterRevoke.status()).isEqualTo(200);
        assertThat(replayAfterRevoke.body().get("replayed").asBoolean()).isTrue();
        assertThat(replayAfterRevoke.body().get("operationReceipt").get("status").asString()).isEqualTo("GRANTED");
        assertThat(replayAfterRevoke.body().get("currentConsent").get("status").asString()).isEqualTo("REVOKED");
        assertThat(receiptCount(userA, "GLOBAL_MODEL_TRAINING")).isEqualTo(receiptsBefore + 1);

        // F — revoke personal learning; others unchanged
        assertThat(putConsent(tokenA, "PERSONAL_LEARNING", "REVOKED",
                learning.policyVersion(), learning.statementDigest(), "learn-revoke-1").status()).isEqualTo(200);
        listA = call("GET", "/api/v5/me/consents", null, tokenA).body();
        assertThat(statusOf(listA, "PERSONAL_LEARNING")).isEqualTo("REVOKED");
        assertThat(statusOf(listA, "MATCH")).isEqualTo("GRANTED");
        assertThat(statusOf(listA, "GLOBAL_MODEL_TRAINING")).isEqualTo("REVOKED");

        // H — re-grant learning produces new version
        Resp regrant = putConsent(tokenA, "PERSONAL_LEARNING", "GRANTED",
                learning.policyVersion(), learning.statementDigest(), "learn-2");
        assertThat(regrant.status()).isEqualTo(200);
        assertThat(regrant.body().get("consentVersion").asInt()).isGreaterThan(1);
        assertThat(regrant.body().get("receiptDigest").asString()).isNotEqualTo(trainDigest);

        // G — MATCH revoke blocks MATCH consumption
        assertThat(call("DELETE", "/api/me/matching-consent", null, tokenA).status()).isEqualTo(200);
        assertThat(purposes.allows(userA, ConsentPurpose.MATCH, AS_OF)).isFalse();
        assertThat(purposes.checkConsumable(userA, ConsentPurpose.MATCH, AS_OF)).isPresent();

        // V — without training, user can still manage matching consent
        assertThat(call("POST", "/api/me/matching-consent", null, tokenA).status()).isEqualTo(200);
        assertThat(call("GET", "/api/me/matching-consent", null, tokenA).body().get("consentStatus").asString())
                .isEqualTo("GRANTED");

        // J — user A cannot authorize user B (subject always from auth)
        assertThat(statusOf(call("GET", "/api/v5/me/consents", null, tokenB).body(), "PERSONAL_LEARNING"))
                .isEqualTo("UNKNOWN");
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_purpose_consent
                WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING' AND status = 'GRANTED'
                """, Integer.class, userB)).isZero();

        // L — deleting account refuses new consent ops
        assertThat(call("DELETE", "/api/account", null, tokenB).status()).isEqualTo(204);
        Resp afterDelete = putConsent(tokenB, "PERSONAL_LEARNING", "GRANTED",
                learning.policyVersion(), learning.statementDigest(), "after-delete");
        assertThat(afterDelete.status()).isIn(401, 403);
        if (afterDelete.status() == 403) {
            assertThat(afterDelete.code()).isEqualTo("ACCOUNT_INACTIVE");
        }

        // P — concurrent grant/revoke stay consistent
        String tokenC = login(randomPhone());
        long userC = meId(tokenC);
        CyclicBarrier barrier = new CyclicBarrier(2);
        ExecutorService pool = Executors.newFixedThreadPool(2);
        AtomicReference<Resp> grantResp = new AtomicReference<>();
        AtomicReference<Resp> revokeResp = new AtomicReference<>();
        Future<?> g = pool.submit(() -> {
            barrier.await(5, TimeUnit.SECONDS);
            grantResp.set(putConsent(tokenC, "MODEL_PROCESSING", "GRANTED",
                    catalog.active(ConsentPurpose.MODEL_PROCESSING).orElseThrow().policyVersion(),
                    catalog.active(ConsentPurpose.MODEL_PROCESSING).orElseThrow().statementDigest(),
                    "c-grant"));
            return null;
        });
        Future<?> r = pool.submit(() -> {
            barrier.await(5, TimeUnit.SECONDS);
            revokeResp.set(putConsent(tokenC, "MODEL_PROCESSING", "REVOKED",
                    catalog.active(ConsentPurpose.MODEL_PROCESSING).orElseThrow().policyVersion(),
                    catalog.active(ConsentPurpose.MODEL_PROCESSING).orElseThrow().statementDigest(),
                    "c-revoke"));
            return null;
        });
        g.get(10, TimeUnit.SECONDS);
        r.get(10, TimeUnit.SECONDS);
        pool.shutdownNow();
        assertThat(grantResp.get().status()).isEqualTo(200);
        assertThat(revokeResp.get().status()).isEqualTo(200);
        String finalStatus = jdbc.queryForObject("""
                SELECT status FROM v5_purpose_consent WHERE user_id = ? AND purpose = 'MODEL_PROCESSING'
                """, String.class, userC);
        assertThat(finalStatus).isIn("GRANTED", "REVOKED");
        Integer currentVersion = jdbc.queryForObject("""
                SELECT consent_version FROM v5_purpose_consent WHERE user_id = ? AND purpose = 'MODEL_PROCESSING'
                """, Integer.class, userC);
        Integer maxReceipt = jdbc.queryForObject("""
                SELECT MAX(consent_version) FROM v5_consent_receipt
                WHERE user_id = ? AND purpose = 'MODEL_PROCESSING'
                """, Integer.class, userC);
        assertThat(currentVersion).isEqualTo(maxReceipt);

        // Q — no half-written grant: current projection always points at an existing receipt
        String tokenD = login(randomPhone());
        long userD = meId(tokenD);
        ConsentPolicyCatalog.Policy processing = catalog.active(ConsentPurpose.MODEL_PROCESSING).orElseThrow();
        assertThat(putConsent(tokenD, "MODEL_PROCESSING", "GRANTED",
                processing.policyVersion(), processing.statementDigest(), "d-ok").status()).isEqualTo(200);
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_purpose_consent c
                WHERE c.user_id = ? AND c.purpose = 'MODEL_PROCESSING' AND c.status = 'GRANTED'
                  AND NOT EXISTS (
                    SELECT 1 FROM v5_consent_receipt r WHERE r.receipt_id = c.current_receipt_id
                  )
                """, Integer.class, userD)).isZero();

        // Consume gate refuse missing purpose for userA MODEL_PROCESSING
        assertThat(purposes.checkConsumable(userA, ConsentPurpose.MODEL_PROCESSING, AS_OF)).isPresent();
    }

    @Test
    void databaseEvidenceAndPolicyDigestsMatchServer() {
        String token = login(randomPhone());
        long userId = meId(token);
        ConsentPolicyCatalog.Policy learning = catalog.active(ConsentPurpose.PERSONAL_LEARNING).orElseThrow();
        assertThat(learning.markedDev()).isTrue();
        assertThat(putConsent(token, "PERSONAL_LEARNING", "GRANTED",
                learning.policyVersion(), learning.statementDigest(), "db-ev").status()).isEqualTo(200);
        Map<String, Object> row = jdbc.queryForMap("""
                SELECT status, consent_version, receipt_digest, current_receipt_id
                FROM v5_purpose_consent WHERE user_id = ? AND purpose = 'PERSONAL_LEARNING'
                """, userId);
        assertThat(row.get("status")).isEqualTo("GRANTED");
        Map<String, Object> receipt = jdbc.queryForMap("""
                SELECT receipt_digest, status, purpose FROM v5_consent_receipt WHERE receipt_id = ?
                """, row.get("current_receipt_id"));
        assertThat(receipt.get("receipt_digest")).isEqualTo(row.get("receipt_digest"));
        assertThat(receipt.get("purpose")).isEqualTo("PERSONAL_LEARNING");
    }

    private long meId(String token) {
        return Long.parseLong(call("GET", "/api/me", null, token).body().get("id").asString());
    }

    private static String statusOf(JsonNode page, String purpose) {
        for (JsonNode item : page.get("items")) {
            if (purpose.equals(item.get("purpose").asString())) {
                return item.get("status").asString();
            }
        }
        throw new AssertionError("missing purpose " + purpose);
    }

    private int receiptCount(long userId, String purpose) {
        Integer n = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_consent_receipt WHERE user_id = ? AND purpose = ?
                """, Integer.class, userId, purpose);
        return n == null ? 0 : n;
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
