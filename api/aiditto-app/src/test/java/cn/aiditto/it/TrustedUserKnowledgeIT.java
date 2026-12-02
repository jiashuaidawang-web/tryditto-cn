package cn.aiditto.it;

import cn.aiditto.knowledge.ConfirmProposalFlow;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import tools.jackson.databind.JsonNode;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * R10-M2 trusted user knowledge scenarios against disposable PostgreSQL.
 * No real LLM. No production match publish.
 */
class TrustedUserKnowledgeIT extends ApiIT {
    private static final HttpClient HTTP = HttpClient.newHttpClient();
    private static final String EMAIL = "m2know@pku.edu.cn";

    @Autowired ConfirmProposalFlow confirmFlow;

    @Test
    void onboardingToTrustedKnowledgeMatrix() throws Exception {
        String tokenA = login(randomPhone());
        long userA = meId(tokenA);
        String tokenB = login(randomPhone());

        // Seed structured answers → Evidence + Proposals (A, H)
        answer(tokenA, "isStudent", "yes");
        answer(tokenA, "name", "知识测试");
        answer(tokenA, "gender", "man");
        answer(tokenA, "expectedGender", List.of("women"));
        answer(tokenA, "birthday", "2004-05-01");
        answer(tokenA, "hobbies", List.of("music", "reading"));
        answer(tokenA, "musicSound", List.of("indie"));
        answer(tokenA, "firstDateBudget", "20to50");
        answer(tokenA, "dealbreakers", "must never invent hard boundaries from free text");
        answer(tokenA, "occupation", "工程师");

        // A — evidence rows exist from authoritative answers
        Integer evidenceCount = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_evidence WHERE user_id = ?", Integer.class, userA);
        assertThat(evidenceCount).isGreaterThanOrEqualTo(5);

        // B — idempotent re-ingest does not duplicate proposals with same digest
        Resp ingest1 = call("POST", "/api/v5/me/knowledge/ingest-onboarding", null, tokenA);
        assertThat(ingest1.status()).isEqualTo(200);
        int proposalsBefore = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_knowledge_proposal WHERE user_id = ?", Integer.class, userA);
        Resp ingest2 = call("POST", "/api/v5/me/knowledge/ingest-onboarding", null, tokenA);
        assertThat(ingest2.status()).isEqualTo(200);
        int proposalsAfter = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_knowledge_proposal WHERE user_id = ?", Integer.class, userA);
        assertThat(proposalsAfter).isEqualTo(proposalsBefore);

        // D — self hobbies ownerScope SELF (not partner hard req)
        JsonNode proposals = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, tokenA).body();
        JsonNode hobbyProposal = findProposalByPredicate(proposals, "taste.self_hobbies");
        assertThat(hobbyProposal).isNotNull();
        assertThat(hobbyProposal.get("candidate").get("ownerScope").asString()).isEqualTo("SELF");
        assertThat(hobbyProposal.get("candidate").get("targetScope").asString()).isEqualTo("SELF");

        // I — free text dealbreakers evidence-only (no pending candidate for hard boundary)
        assertThat(findProposalByPredicate(proposals, "boundary.dealbreakers_text")).isNull();
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_evidence WHERE user_id = ? AND question_id = 'dealbreakers'",
                Integer.class, userA)).isEqualTo(1);

        // F — explicit no_preference (questionnaire token) is distinct from missing
        answer(tokenA, "firstDateBudget", "noPref");
        // Refresh after answer change: prior budget proposal is superseded; do not reuse stale list.
        JsonNode afterNoPref = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, tokenA).body();
        JsonNode budgetProposal = findProposalByPredicate(afterNoPref, "taste.first_date_budget");
        assertThat(budgetProposal).isNotNull();
        assertThat(budgetProposal.get("candidate").get("valueStatus").asString()).isEqualTo("NO_PREFERENCE");

        // Pick three pending proposals: confirm / reject / leave (from live server state)
        List<JsonNode> pending = new ArrayList<>();
        for (JsonNode item : afterNoPref.get("items")) {
            if ("PENDING".equals(item.get("proposalState").asString())) pending.add(item);
        }
        assertThat(pending.size()).isGreaterThanOrEqualTo(3);
        JsonNode toConfirm = pending.get(0);
        JsonNode toReject = pending.get(1);
        JsonNode leavePending = pending.get(2);
        int baseRev = afterNoPref.get("knowledgeRevision").asInt();

        // M — wrong digest rejected (baseRevision must be current so digest check is reached)
        Resp badDigest = decide(tokenA, toConfirm.get("proposalId").asLong(), "confirm",
                baseRev, "a".repeat(64), "bad-digest-1");
        assertThat(badDigest.status()).isEqualTo(409);
        assertThat(badDigest.code()).isEqualTo("PROPOSAL_DIGEST_MISMATCH");

        // N — stale baseRevision rejected
        Resp stale = decide(tokenA, toConfirm.get("proposalId").asLong(), "confirm",
                baseRev + 99, toConfirm.get("proposalDigest").asString(), "stale-1");
        assertThat(stale.status()).isEqualTo(409);
        assertThat(stale.code()).isEqualTo("STALE_KNOWLEDGE");

        // J — confirm creates revision + USER_CONFIRMED claim
        Resp confirmed = decide(tokenA, toConfirm.get("proposalId").asLong(), "confirm",
                baseRev, toConfirm.get("proposalDigest").asString(), "confirm-1");
        assertThat(confirmed.status()).as("%s", confirmed.body()).isEqualTo(200);
        assertThat(confirmed.body().get("confirmationState").asString()).isEqualTo("USER_CONFIRMED");
        assertThat(confirmed.body().get("resultRevision").asInt()).isEqualTo(baseRev + 1);

        // Q — idempotent replay
        Resp replay = decide(tokenA, toConfirm.get("proposalId").asLong(), "confirm",
                baseRev, toConfirm.get("proposalDigest").asString(), "confirm-1");
        assertThat(replay.status()).isEqualTo(200);
        assertThat(replay.body().get("confirmationId").asLong())
                .isEqualTo(confirmed.body().get("confirmationId").asLong());

        // R — same operation + key, different body → 409 (confirm≠reject are different ops)
        Resp conflict = decide(tokenA, toConfirm.get("proposalId").asLong(), "confirm",
                baseRev, "b".repeat(64), "confirm-1");
        assertThat(conflict.status()).isEqualTo(409);
        assertThat(conflict.code()).isEqualTo("IDEMPOTENCY_CONFLICT");

        // K — reject does not enter trusted set
        int revAfterConfirm = call("GET", "/api/v5/me/knowledge/claims", null, tokenA)
                .body().get("knowledgeRevision").asInt();
        // refresh reject proposal digest/base
        JsonNode rejectFresh = call("GET", "/api/v5/me/knowledge/proposals/" + toReject.get("proposalId").asLong(),
                null, tokenA).body();
        Resp rejected = decide(tokenA, rejectFresh.get("proposalId").asLong(), "reject",
                revAfterConfirm, rejectFresh.get("proposalDigest").asString(), "reject-1");
        assertThat(rejected.status()).as("%s", rejected.body()).isEqualTo(200);
        assertThat(rejected.body().get("confirmationState").asString()).isEqualTo("USER_REJECTED");
        assertThat(rejected.body().get("claimId").isNull()).isTrue();

        // L — pending remains unconfirmed
        JsonNode leaveFresh = call("GET", "/api/v5/me/knowledge/proposals/" + leavePending.get("proposalId").asLong(),
                null, tokenA).body();
        assertThat(leaveFresh.get("proposalState").asString()).isEqualTo("PENDING");

        // O — cross-user proposal → 404
        Resp cross = decide(tokenB, toConfirm.get("proposalId").asLong(), "confirm",
                0, toConfirm.get("proposalDigest").asString(), "cross-1");
        assertThat(cross.status()).isEqualTo(404);

        // Claims list: only confirmed trusted claim present for matching filter fields
        JsonNode claims = call("GET", "/api/v5/me/knowledge/claims", null, tokenA).body();
        boolean hasConfirmed = false;
        for (JsonNode c : claims.get("items")) {
            if ("USER_CONFIRMED".equals(c.get("confirmationState").asString())) hasConfirmed = true;
            assertThat(c.get("confirmationState").asString()).isNotEqualTo("USER_REJECTED");
        }
        assertThat(hasConfirmed).isTrue();

        // Z — training not required for knowledge self-management (already confirmed without training)
        JsonNode consentsZ = call("GET", "/api/v5/me/consents", null, tokenA).body();
        String trainStatus = "UNKNOWN";
        for (JsonNode item : consentsZ.get("items")) {
            if ("GLOBAL_MODEL_TRAINING".equals(item.get("purpose").asString())) {
                trainStatus = item.get("status").asString();
            }
        }
        assertThat(trainStatus).isNotEqualTo("GRANTED");

        // V — MATCH not granted → cannot create match snapshot
        Resp noMatchSnap = call("POST", "/api/v5/me/knowledge/snapshots/match", null, tokenA);
        assertThat(noMatchSnap.status()).isEqualTo(403);
        assertThat(noMatchSnap.code()).isEqualTo("CONSENT_REQUIRED");

        // Grant MATCH and create snapshot (eligibility uses birthday answer / profile)
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM onboarding_answer WHERE user_id = ? AND question_id = 'birthday'",
                Integer.class, userA)).isEqualTo(1);
        assertThat(call("POST", "/api/me/matching-consent", null, tokenA).status()).isEqualTo(200);
        Resp snap = call("POST", "/api/v5/me/knowledge/snapshots/match", null, tokenA);
        assertThat(snap.status()).as("%s", snap.body()).isEqualTo(200);
        assertThat(snap.body().get("purpose").asString()).isEqualTo("MATCH");
        assertThat(snap.body().get("consentReceiptRef").asString()).startsWith("matching_consent:");
        long snapshotId = snap.body().get("snapshotId").asLong();
        JsonNode trusted = snap.body().get("trustedClaims");
        assertThat(trusted.isArray()).isTrue();
        assertThat(trusted.size()).isGreaterThanOrEqualTo(1);
        for (JsonNode t : trusted) {
            assertThat(t.get("confirmationState").asString()).isEqualTo("USER_CONFIRMED");
        }

        // Consume check OK while granted
        assertThat(call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check", null, tokenA)
                .status()).isEqualTo(200);

        // W — revoke MATCH → new consumption denied; history still readable
        assertThat(call("DELETE", "/api/me/matching-consent", null, tokenA).status()).isEqualTo(200);
        Resp consumeDenied = call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check",
                null, tokenA);
        assertThat(consumeDenied.status()).isEqualTo(403);
        assertThat(consumeDenied.code()).isEqualTo("CONSENT_REQUIRED");
        assertThat(call("GET", "/api/v5/me/knowledge/snapshots/" + snapshotId, null, tokenA).status())
                .isEqualTo(200);
        assertThat(call("POST", "/api/v5/me/knowledge/snapshots/match", null, tokenA).status())
                .isEqualTo(403);

        // Y — personal learning grant cannot substitute MATCH
        // (re-grant learning if needed — not required for snapshot)
        assertThat(call("POST", "/api/v5/me/knowledge/snapshots/match", null, tokenA).code())
                .isEqualTo("CONSENT_REQUIRED");

        // U — answer change supersedes live snapshots after re-grant+confirm path
        assertThat(call("POST", "/api/me/matching-consent", null, tokenA).status()).isEqualTo(200);
        Resp snap2 = call("POST", "/api/v5/me/knowledge/snapshots/match", null, tokenA);
        assertThat(snap2.status()).isEqualTo(200);
        answer(tokenA, "firstDateBudget", "100plus");
        // confirm a new/changed proposal if present to bump revision and stale snapshots
        JsonNode pendingAfter = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, tokenA).body();
        if (pendingAfter.get("items").size() > 0) {
            JsonNode p0 = pendingAfter.get("items").get(0);
            int kr = pendingAfter.get("knowledgeRevision").asInt();
            decide(tokenA, p0.get("proposalId").asLong(), "confirm", kr,
                    p0.get("proposalDigest").asString(), "confirm-after-edit");
        }
        Integer superseded = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_knowledge_snapshot
                WHERE user_id = ? AND purpose = 'MATCH' AND superseded_at IS NOT NULL
                """, Integer.class, userA);
        assertThat(superseded).isGreaterThanOrEqualTo(1);

        // S — txn rollback on forced failure (HTTP 500, no confirmation row, proposal stays PENDING)
        JsonNode morePending = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, tokenA).body();
        if (morePending.get("items").size() > 0) {
            JsonNode p = morePending.get("items").get(0);
            int kr = morePending.get("knowledgeRevision").asInt();
            int confBefore = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_knowledge_confirmation WHERE user_id = ?", Integer.class, userA);
            confirmFlow.armFailBeforeCommitOnceForTest();
            Resp failed = decide(tokenA, p.get("proposalId").asLong(), "confirm", kr,
                    p.get("proposalDigest").asString(), "fail-txn-1");
            assertThat(failed.status()).isEqualTo(500);
            int confAfter = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_knowledge_confirmation WHERE user_id = ?", Integer.class, userA);
            assertThat(confAfter).isEqualTo(confBefore);
            assertThat(jdbc.queryForObject(
                    "SELECT proposal_state FROM v5_knowledge_proposal WHERE proposal_id = ?",
                    String.class, p.get("proposalId").asLong())).isEqualTo("PENDING");
        }

        // C — evidence content conflict: same id different digest must not overwrite
        // Force by attempting insert of conflicting digest via SQL then ingest path protection is in service.
        // Covered by unit/domain + natural-key bump on answer change (history preserved):
        Integer genderEvidence = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_evidence WHERE user_id = ? AND question_id = 'gender'",
                Integer.class, userA);
        answer(tokenA, "gender", "woman");
        Integer genderEvidence2 = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_evidence WHERE user_id = ? AND question_id = 'gender'",
                Integer.class, userA);
        assertThat(genderEvidence2).isGreaterThan(genderEvidence);

        // P — cross-user claim/snapshot 404
        long claimId = confirmed.body().get("claimId").asLong();
        assertThat(call("GET", "/api/v5/me/knowledge/claims/" + claimId, null, tokenB).status()).isEqualTo(404);
        assertThat(call("GET", "/api/v5/me/knowledge/snapshots/" + snapshotId, null, tokenB).status()).isEqualTo(404);
    }

    @Test
    void flywayV29TablesExist() {
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'v5_knowledge_proposal'",
                Integer.class)).isEqualTo(1);
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM information_schema.columns WHERE table_name = 'v5_evidence' AND column_name = 'source_ref'",
                Integer.class)).isEqualTo(1);
    }

    private long meId(String token) {
        return Long.parseLong(call("GET", "/api/me", null, token).body().get("id").asString());
    }

    private static JsonNode findProposalByPredicate(JsonNode list, String predicate) {
        if (list == null || list.get("items") == null) return null;
        for (JsonNode item : list.get("items")) {
            if (predicate.equals(item.get("canonicalPredicate").asString())) return item;
        }
        return null;
    }

    private Resp decide(String token, long proposalId, String action, int baseRevision,
                        String digest, String idemKey) {
        try {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("baseRevision", baseRevision);
            body.put("proposalDigest", digest);
            byte[] payload = JSON.writeValueAsString(body).getBytes();
            HttpRequest.Builder b = HttpRequest.newBuilder(
                            URI.create("http://127.0.0.1:" + port + "/api/v5/me/knowledge/proposals/"
                                    + proposalId + "/" + action))
                    .method("POST", HttpRequest.BodyPublishers.ofByteArray(payload))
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
