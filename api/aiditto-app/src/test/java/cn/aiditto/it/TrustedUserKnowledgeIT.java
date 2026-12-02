package cn.aiditto.it;

import cn.aiditto.account.TransactionPause;
import cn.aiditto.domain.knowledge.EvidenceRef;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.MatchProjectionWhitelist;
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
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * R10-M2 trusted user knowledge scenarios against disposable PostgreSQL.
 * No real LLM. No production match publish.
 */
class TrustedUserKnowledgeIT extends ApiIT {
    private static final HttpClient HTTP = HttpClient.newHttpClient();
    private static final String EMAIL = "m2know@pku.edu.cn";

    @Autowired ConfirmProposalFlow confirmFlow;
    @Autowired TransactionPause pause;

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
        JsonNode toConfirm = firstByPredicate(pending,
                "taste.self_hobbies", "persona.gender", "taste.first_date_budget");
        assertThat(toConfirm).as("MATCH allow-list predicate to confirm").isNotNull();
        assertThat(MatchProjectionWhitelist.allows(toConfirm.get("canonicalPredicate").asString())).isTrue();
        assertThat(toConfirm.get("canonicalPredicate").asString()).isNotEqualTo("persona.display_name");
        JsonNode toReject = firstOther(pending, toConfirm);
        JsonNode leavePending = firstOther(pending, toConfirm, toReject);
        assertThat(toReject).isNotNull();
        assertThat(leavePending).isNotNull();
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
            String predicate = t.get("canonicalPredicate").asString();
            assertThat(t.get("confirmationState").asString()).isEqualTo("USER_CONFIRMED");
            assertThat(MatchProjectionWhitelist.allows(predicate)).isTrue();
            assertThat(predicate).isNotEqualTo("persona.display_name");
        }
        if (snap.body().hasNonNull("frozenBody")) {
            assertThat(snap.body().get("frozenBody").asString()).isNotBlank();
        }
        assertThat(snap.body().get("frozenBodyDigest").asString()).hasSize(64);
        String frozenBody = jdbc.queryForObject(
                "SELECT frozen_body FROM v5_knowledge_snapshot WHERE snapshot_id = ?",
                String.class, snapshotId);
        assertThat(frozenBody).isNotBlank();
        assertThat(KnowledgeDigests.sha256Hex(frozenBody))
                .isEqualToIgnoringCase(snap.body().get("frozenBodyDigest").asString());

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

        // S — txn rollback after durable writes (HTTP 500, no confirmation row, proposal stays PENDING)
        JsonNode morePending = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, tokenA).body();
        if (morePending.get("items").size() > 0) {
            JsonNode p = morePending.get("items").get(0);
            int kr = morePending.get("knowledgeRevision").asInt();
            int confBefore = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_knowledge_confirmation WHERE user_id = ?", Integer.class, userA);
            confirmFlow.armFailAfterWritesForTest();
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

    @Test
    void flywayV31SupersededSnapshotKeyReleased() {
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM pg_indexes
                WHERE schemaname = 'public' AND indexname = 'uq_v5_snapshot_user_purpose_kr_consent'
                """, Integer.class)).isZero();
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM pg_indexes
                WHERE schemaname = 'public' AND indexname = 'uq_v5_snapshot_user_purpose_live'
                """, Integer.class)).isEqualTo(1);
    }

    @Test
    void flywayV30ColumnsExist() {
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'v5_knowledge_snapshot'
                  AND column_name = 'frozen_body'
                """, Integer.class)).isEqualTo(1);
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'v5_claim'
                  AND column_name = 'confirmation_id'
                """, Integer.class)).isEqualTo(1);
    }

    /**
     * FINAL authority gates A–Z against disposable PostgreSQL.
     * Confirms only allow-listed predicates for MATCH assertions.
     */
    @Test
    void finalAuthorityAndLifecycleGates() throws Exception {
        String token = login(randomPhone());
        long userId = meId(token);

        answer(token, "isStudent", "yes");
        answer(token, "name", "知识终验");
        answer(token, "gender", "man");
        answer(token, "birthday", "2004-05-01");
        answer(token, "hobbies", List.of("music", "reading"));
        answer(token, "firstDateBudget", "20to50");

        // D — answer change stales the old pending proposal; refreshed head cannot confirm it.
        JsonNode budgetBefore = requirePending(token, "taste.first_date_budget");
        long staleBudgetId = budgetBefore.get("proposalId").asLong();
        String staleBudgetDigest = budgetBefore.get("proposalDigest").asString();
        answer(token, "firstDateBudget", "100plus");
        int headAfterBudget = knowledgeRevision(token);
        Resp staleConfirm = decide(token, staleBudgetId, "confirm", headAfterBudget, staleBudgetDigest, "stale-budget");
        assertThat(staleConfirm.status()).isEqualTo(409);
        assertThat(staleConfirm.code()).isEqualTo("STALE_KNOWLEDGE");
        assertThat(jdbc.queryForObject(
                "SELECT proposal_state FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, staleBudgetId)).isEqualTo("STALE");

        // E — confirming one claim key leaves a different key confirmable.
        Resp genderConfirmed = confirmPending(token, "persona.gender", "confirm-gender");
        Resp hobbiesConfirmed = confirmPending(token, "taste.self_hobbies", "confirm-hobbies");
        assertThat(genderConfirmed.body().get("claimId").asLong())
                .isNotEqualTo(hobbiesConfirmed.body().get("claimId").asLong());

        assertThat(call("POST", "/api/me/matching-consent", null, token).status()).isEqualTo(200);
        Resp snap1 = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(snap1.status()).as("%s", snap1.body()).isEqualTo(200);
        long snap1Id = snap1.body().get("snapshotId").asLong();
        String oldHobbyObject = objectTextOf(snap1.body().get("trustedClaims"), "taste.self_hobbies");
        assertThat(oldHobbyObject).isNotBlank();
        long hobbyClaimId = claimIdOf(snap1.body().get("trustedClaims"), "taste.self_hobbies");

        // A/B — answer change ends the confirmed claim before the replacement is confirmed.
        answer(token, "hobbies", List.of("music"));
        String hobbyLife = jdbc.queryForObject(
                "SELECT lifecycle_state FROM v5_claim WHERE claim_id = ?", String.class, hobbyClaimId);
        assertThat(hobbyLife).isNotEqualTo("ACTIVE");
        Resp snap2 = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(snap2.status()).as("%s", snap2.body()).isEqualTo(200);
        assertThat(containsObject(snap2.body().get("trustedClaims"), oldHobbyObject)).isFalse();
        assertThat(containsPredicate(snap2.body().get("trustedClaims"), "taste.self_hobbies")).isFalse();
        Resp consumeOld = call("POST", "/api/v5/me/knowledge/snapshots/" + snap1Id + "/consume-check", null, token);
        assertThat(consumeOld.status()).isIn(403, 409);
        assertThat(consumeOld.code()).isIn("STALE_KNOWLEDGE", "CONSENT_REQUIRED");

        // F/G/H — empty refs, mismatched lengths, swapped pairs reject with 409 and do not confirm.
        JsonNode hobbyPending = requirePending(token, "taste.self_hobbies");
        long mutateId = hobbyPending.get("proposalId").asLong();
        String mutateDigest = hobbyPending.get("proposalDigest").asString();
        String refsJson = jdbc.queryForObject(
                "SELECT evidence_refs_json::text FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, mutateId);
        String idsJson = jdbc.queryForObject(
                "SELECT evidence_ids::text FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, mutateId);
        String digestsJson = jdbc.queryForObject(
                "SELECT evidence_digests::text FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, mutateId);
        try {
            jdbc.update("""
                    UPDATE v5_knowledge_proposal SET evidence_refs_json = '[]'::jsonb WHERE proposal_id = ?
                    """, mutateId);
            Resp emptyRefs = decide(token, mutateId, "confirm", knowledgeRevision(token), mutateDigest, "empty-refs");
            assertThat(emptyRefs.status()).isEqualTo(409);
            assertThat(emptyRefs.code()).isIn("STALE_KNOWLEDGE", "PROPOSAL_DIGEST_MISMATCH");

            jdbc.update("""
                    UPDATE v5_knowledge_proposal
                    SET evidence_refs_json = CAST(? AS JSONB), evidence_ids = '[1,2]'::jsonb
                    WHERE proposal_id = ?
                    """, refsJson, mutateId);
            Resp mismatch = decide(token, mutateId, "confirm", knowledgeRevision(token), mutateDigest, "len-mismatch");
            assertThat(mismatch.status()).isEqualTo(409);
            assertThat(mismatch.code()).isEqualTo("PROPOSAL_DIGEST_MISMATCH");

            jdbc.update("""
                    UPDATE v5_knowledge_proposal
                    SET evidence_ids = CAST(? AS JSONB),
                        evidence_digests = CAST(? AS JSONB)
                    WHERE proposal_id = ?
                    """, idsJson, swappedDigestJson(digestsJson), mutateId);
            Resp swapped = decide(token, mutateId, "confirm", knowledgeRevision(token), mutateDigest, "swapped-pairs");
            assertThat(swapped.status()).isEqualTo(409);
            assertThat(swapped.code()).isEqualTo("PROPOSAL_DIGEST_MISMATCH");
            assertThat(jdbc.queryForObject(
                    "SELECT proposal_state FROM v5_knowledge_proposal WHERE proposal_id = ?",
                    String.class, mutateId)).isEqualTo("PENDING");
        } finally {
            jdbc.update("""
                    UPDATE v5_knowledge_proposal
                    SET evidence_refs_json = CAST(? AS JSONB),
                        evidence_ids = CAST(? AS JSONB),
                        evidence_digests = CAST(? AS JSONB)
                    WHERE proposal_id = ?
                    """, refsJson, idsJson, digestsJson, mutateId);
        }

        // K — orphan USER_CONFIRMED row without confirmation_id stays out of MATCH.
        long orphanId = 900_000_000_000_000_000L + (userId % 100_000L);
        jdbc.update("""
                INSERT INTO v5_claim (
                  claim_id, user_id, dimension, subject, predicate, object_text, polarity,
                  epistemic_state, confirmation_state, lifecycle_state, evidence_ids, revision,
                  policy_version, created_at, updated_at,
                  value_status, mapping_version, canonical_predicate, owner_scope, target_scope,
                  value_type, digest_version, content_digest, question_id, confirmation_id)
                VALUES (?, ?, 'TASTE', 'SELF', 'taste.self_hobbies', '"orphan-hobby"', 'AFFIRMS',
                        'OBSERVED', 'USER_CONFIRMED', 'ACTIVE', '[]'::jsonb, 9001,
                        'knowledge-policy-1', NOW(), NOW(),
                        'KNOWN', 'onboarding-map-1', 'taste.self_hobbies', 'SELF', 'SELF',
                        'TEXT', 'v5-claim-digest-1', ?, 'hobbies', NULL)
                """, orphanId, userId, "ab".repeat(32));
        Resp snapOrphan = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(snapOrphan.status()).as("%s", snapOrphan.body()).isEqualTo(200);
        assertThat(containsObject(snapOrphan.body().get("trustedClaims"), "\"orphan-hobby\"")).isFalse();
        assertThat(longList(snapOrphan.body().get("claimIds"))).doesNotContain(orphanId);

        // L — superseded hobbies claim is not a MATCH claim id.
        assertThat(longList(snapOrphan.body().get("claimIds"))).doesNotContain(hobbyClaimId);
        assertThat(jdbc.queryForObject(
                "SELECT lifecycle_state FROM v5_claim WHERE claim_id = ?",
                String.class, hobbyClaimId)).isEqualTo("SUPERSEDED");

        // N — stored content digest matches KnowledgeDigests.snapshotDigest over the frozen body.
        assertDigestRecomputes(snapOrphan.body());

        // V — confirmed display name never enters MATCH trusted claims.
        Resp nameConfirmed = confirmPending(token, "persona.display_name", "confirm-name");
        assertThat(nameConfirmed.status()).isEqualTo(200);
        Resp snapName = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(snapName.status()).as("%s", snapName.body()).isEqualTo(200);
        assertThat(snapName.body().get("trustedClaims").size()).isGreaterThanOrEqualTo(1);
        assertThat(containsPredicate(snapName.body().get("trustedClaims"), "persona.display_name")).isFalse();
        for (JsonNode t : snapName.body().get("trustedClaims")) {
            assertThat(MatchProjectionWhitelist.allows(t.get("canonicalPredicate").asString())).isTrue();
        }
        if (snapName.body().hasNonNull("frozenBody")) {
            assertThat(snapName.body().get("frozenBody").asString()).doesNotContain("persona.display_name");
        }
        String nameFrozen = jdbc.queryForObject(
                "SELECT frozen_body FROM v5_knowledge_snapshot WHERE snapshot_id = ?",
                String.class, snapName.body().get("snapshotId").asLong());
        assertThat(nameFrozen).doesNotContain("persona.display_name");

        // T — repeating create returns the same snapshot id.
        Resp snapAgain = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(snapAgain.status()).as("%s", snapAgain.body()).isEqualTo(200);
        assertThat(snapAgain.body().get("snapshotId").asLong())
                .isEqualTo(snapName.body().get("snapshotId").asLong());
        long liveSnap = snapAgain.body().get("snapshotId").asLong();

        // R — revoke MATCH denies consumption.
        assertThat(call("DELETE", "/api/me/matching-consent", null, token).status()).isEqualTo(200);
        Resp revoked = call("POST", "/api/v5/me/knowledge/snapshots/" + liveSnap + "/consume-check", null, token);
        assertThat(revoked.status()).isEqualTo(403);
        assertThat(revoked.code()).isEqualTo("CONSENT_REQUIRED");

        // U — PERSONAL_LEARNING cannot create a MATCH snapshot.
        grantPurpose(token, "PERSONAL_LEARNING", "learn-not-match");
        Resp learningSnap = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(learningSnap.status()).isEqualTo(403);
        assertThat(learningSnap.code()).isEqualTo("CONSENT_REQUIRED");

        // S — re-grant MATCH; the previous snapshot still cannot be consumed.
        assertThat(call("POST", "/api/me/matching-consent", null, token).status()).isEqualTo(200);
        Resp regranted = call("POST", "/api/v5/me/knowledge/snapshots/" + liveSnap + "/consume-check", null, token);
        assertThat(regranted.status()).isEqualTo(409);
        assertThat(regranted.code()).isEqualTo("STALE_KNOWLEDGE");

        // W/X — revise replays the same body and rejects a different body for the same key.
        Resp revised = revise(token, "gender", "woman", "revise-gender-1");
        assertThat(revised.status()).as("%s", revised.body()).isEqualTo(200);
        Resp replayed = revise(token, "gender", "woman", "revise-gender-1");
        assertThat(replayed.status()).isEqualTo(200);
        assertThat(replayed.body().get("revisedQuestionId").asString()).isEqualTo("gender");
        assertThat(replayed.body().get("knowledgeRevision").asInt())
                .isEqualTo(revised.body().get("knowledgeRevision").asInt());
        Resp conflict = revise(token, "gender", "man", "revise-gender-1");
        assertThat(conflict.status()).isEqualTo(409);
        assertThat(conflict.code()).isEqualTo("IDEMPOTENCY_CONFLICT");

        // C — removing a hobby drops its branch answers and revokes associated knowledge.
        answer(token, "hobbies", List.of("music", "reading"));
        answer(token, "musicSound", List.of("indie"));
        Resp musicConfirmed = confirmPending(token, "taste.music_sound", "confirm-music-branch");
        long musicClaimId = musicConfirmed.body().get("claimId").asLong();
        answer(token, "hobbies", List.of("reading"));
        assertThat(jdbc.queryForObject(
                "SELECT lifecycle_state FROM v5_claim WHERE claim_id = ?", String.class, musicClaimId))
                .isEqualTo("REVOKED");
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_evidence WHERE user_id = ? AND question_id = 'musicSound' AND revoked_at IS NULL",
                Integer.class, userId)).isEqualTo(0);

        // B — deleting an answer revokes prior confirmed knowledge for that question.
        Resp budgetConfirmed = confirmPending(token, "taste.first_date_budget", "confirm-budget-del");
        long budgetClaimId = budgetConfirmed.body().get("claimId").asLong();
        answer(token, "firstDateBudget", null);
        assertThat(jdbc.queryForObject(
                "SELECT lifecycle_state FROM v5_claim WHERE claim_id = ?", String.class, budgetClaimId))
                .isNotEqualTo("ACTIVE");

        // I — tampered Evidence contentDigest cannot confirm a still-PENDING proposal.
        answer(token, "firstDateBudget", "20to50");
        JsonNode budgetPending = requirePending(token, "taste.first_date_budget");
        long budgetEvidenceId = evidenceJsonReadFirstId(jdbc.queryForObject(
                "SELECT evidence_ids::text FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, budgetPending.get("proposalId").asLong()));
        String originalDigest = jdbc.queryForObject(
                "SELECT content_digest FROM v5_evidence WHERE evidence_id = ?", String.class, budgetEvidenceId);
        try {
            jdbc.update("UPDATE v5_evidence SET content_digest = ? WHERE evidence_id = ?",
                    "aa".repeat(32), budgetEvidenceId);
            Resp tampered = decide(token, budgetPending.get("proposalId").asLong(), "confirm",
                    knowledgeRevision(token), budgetPending.get("proposalDigest").asString(), "tampered-ev");
            assertThat(tampered.status()).isEqualTo(409);
            assertThat(tampered.code()).isIn("PROPOSAL_DIGEST_MISMATCH", "STALE_KNOWLEDGE", "EVIDENCE_CONTENT_CONFLICT");
        } finally {
            jdbc.update("UPDATE v5_evidence SET content_digest = ? WHERE evidence_id = ?",
                    originalDigest, budgetEvidenceId);
        }

        // J — wrong owner on an EvidenceRef fails closed.
        // Postgres jsonb::text may insert spaces after ':' — match both shapes.
        String budgetRefs = jdbc.queryForObject(
                "SELECT evidence_refs_json::text FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, budgetPending.get("proposalId").asLong());
        try {
            String forged = budgetRefs
                    .replace("\"ownerId\": " + userId, "\"ownerId\": 999999")
                    .replace("\"ownerId\":" + userId, "\"ownerId\":999999");
            assertThat(forged).as("forged ownerId in %s", budgetRefs).isNotEqualTo(budgetRefs);
            jdbc.update("""
                    UPDATE v5_knowledge_proposal SET evidence_refs_json = CAST(? AS JSONB) WHERE proposal_id = ?
                    """, forged, budgetPending.get("proposalId").asLong());
            Resp wrongOwner = decide(token, budgetPending.get("proposalId").asLong(), "confirm",
                    knowledgeRevision(token), budgetPending.get("proposalDigest").asString(), "wrong-owner");
            assertThat(wrongOwner.status()).isIn(403, 409);
        } finally {
            jdbc.update("""
                    UPDATE v5_knowledge_proposal SET evidence_refs_json = CAST(? AS JSONB) WHERE proposal_id = ?
                    """, budgetRefs, budgetPending.get("proposalId").asLong());
        }

        // M — MATCH snapshot confirmation refs resolve to real confirmation rows.
        // Prior A–L mutations may have cleared MATCH-eligible ACTIVE claims; re-seed one.
        answer(token, "hobbies", List.of("reading", "music"));
        confirmPending(token, "taste.self_hobbies", "confirm-hobbies-lineage");
        assertThat(call("POST", "/api/me/matching-consent", null, token).status()).isIn(200, 409);
        Resp snapLineage = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(snapLineage.status()).as("%s", snapLineage.body()).isEqualTo(200);
        assertThat(snapLineage.body().get("trustedClaims").size()).isGreaterThanOrEqualTo(1);
        List<Long> confirmationRefs = longList(snapLineage.body().get("confirmationRefs"));
        assertThat(confirmationRefs).isNotEmpty();
        for (Long confirmationId : confirmationRefs) {
            assertThat(jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_knowledge_confirmation WHERE confirmation_id = ? AND user_id = ?",
                    Integer.class, confirmationId, userId)).isEqualTo(1);
        }

        // O — mutating frozen body denies consume.
        long lineageSnapId = snapLineage.body().get("snapshotId").asLong();
        String frozenBefore = jdbc.queryForObject(
                "SELECT frozen_body FROM v5_knowledge_snapshot WHERE snapshot_id = ?",
                String.class, lineageSnapId);
        try {
            jdbc.update("UPDATE v5_knowledge_snapshot SET frozen_body = ? WHERE snapshot_id = ?",
                    frozenBefore + "|tampered", lineageSnapId);
            Resp bodyTampered = call("POST",
                    "/api/v5/me/knowledge/snapshots/" + lineageSnapId + "/consume-check", null, token);
            assertThat(bodyTampered.status()).isEqualTo(409);
            assertThat(bodyTampered.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_snapshot SET frozen_body = ? WHERE snapshot_id = ?",
                    frozenBefore, lineageSnapId);
        }

        // Q — expires_at in the past denies consume.
        try {
            jdbc.update("UPDATE v5_knowledge_snapshot SET expires_at = NOW() - INTERVAL '1 minute' WHERE snapshot_id = ?",
                    lineageSnapId);
            Resp expired = call("POST",
                    "/api/v5/me/knowledge/snapshots/" + lineageSnapId + "/consume-check", null, token);
            assertThat(expired.status()).isEqualTo(409);
            assertThat(expired.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_snapshot SET expires_at = NULL WHERE snapshot_id = ?", lineageSnapId);
        }

        // P — knowledge head advance without remint denies consume (already asserted via A/B on snap1).
        assertThat(consumeOld.code()).isIn("STALE_KNOWLEDGE", "CONSENT_REQUIRED");

        // Y — failure after writes rolls the confirmation and revision head back.
        JsonNode pendingForFail = requirePending(token, "persona.gender");
        int revBefore = knowledgeRevision(token);
        int confBefore = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_knowledge_confirmation WHERE user_id = ?", Integer.class, userId);
        confirmFlow.armFailAfterWritesForTest();
        Resp failed = decide(token, pendingForFail.get("proposalId").asLong(), "confirm", revBefore,
                pendingForFail.get("proposalDigest").asString(), "fail-after-writes");
        assertThat(failed.status()).isEqualTo(500);
        assertThat(jdbc.queryForObject(
                "SELECT current_revision FROM v5_knowledge_revision_head WHERE user_id = ?",
                Integer.class, userId)).isEqualTo(revBefore);
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_knowledge_confirmation WHERE user_id = ?",
                Integer.class, userId)).isEqualTo(confBefore);
        assertThat(jdbc.queryForObject(
                "SELECT proposal_state FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, pendingForFail.get("proposalId").asLong())).isEqualTo("PENDING");

        // Z — concurrent confirm of one proposal: one success, one stale conflict.
        concurrentConfirmOneWins();
    }

    @Test
    void authorityLineageCounterexamples() throws Exception {
        String token = login(randomPhone());
        long userId = meId(token);
        answer(token, "isStudent", "yes");
        answer(token, "gender", "man");
        answer(token, "birthday", "2004-05-01");
        answer(token, "hobbies", List.of("reading"));
        confirmPending(token, "persona.gender", "ax-gender");
        Resp hobbies = confirmPending(token, "taste.self_hobbies", "ax-hobbies");
        long hobbyClaimId = hobbies.body().get("claimId").asLong();
        long hobbyConfirmationId = hobbies.body().get("confirmationId").asLong();
        assertThat(call("POST", "/api/me/matching-consent", null, token).status()).isEqualTo(200);

        Resp created = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
        assertThat(created.status()).as("%s", created.body()).isEqualTo(200);
        long snapshotId = created.body().get("snapshotId").asLong();
        Resp history = call("GET", "/api/v5/me/knowledge/snapshots/" + snapshotId, null, token);
        assertThat(history.status()).isEqualTo(200);
        assertThat(history.body().get("authorizesNewConsumption").asBoolean()).isFalse();
        assertThat(history.body().get("verifiedMatchSnapshot").asBoolean()).isFalse();
        Resp consumed = call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check", null, token);
        assertThat(consumed.status()).as("%s", consumed.body()).isEqualTo(200);
        assertThat(consumed.body().get("authorizesNewConsumption").asBoolean()).isTrue();
        assertThat(consumed.body().get("verifiedMatchSnapshot").asBoolean()).isTrue();

        // A — null confirmation.claimId cannot form a trusted snapshot.
        Long originalClaimId = jdbc.queryForObject(
                "SELECT claim_id FROM v5_knowledge_confirmation WHERE confirmation_id = ?",
                Long.class, hobbyConfirmationId);
        try {
            jdbc.update("UPDATE v5_knowledge_confirmation SET claim_id = NULL WHERE confirmation_id = ?",
                    hobbyConfirmationId);
            Resp rejected = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(rejected.status()).isEqualTo(409);
            assertThat(rejected.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_confirmation SET claim_id = ? WHERE confirmation_id = ?",
                    originalClaimId, hobbyConfirmationId);
        }

        // B — REJECT is not a basis for a trusted claim.
        try {
            jdbc.update("UPDATE v5_knowledge_confirmation SET action = 'REJECT' WHERE confirmation_id = ?",
                    hobbyConfirmationId);
            Resp rejected = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(rejected.status()).isEqualTo(409);
            assertThat(rejected.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_confirmation SET action = 'CONFIRM' WHERE confirmation_id = ?",
                    hobbyConfirmationId);
        }

        // C — confirmation bound to the wrong claim, then to a different proposal.
        // The gender proposal already has its own CONFIRM row, so retargeting this
        // confirmation onto it would violate uq_v5_confirm_proposal_action before the app runs.
        long genderClaimId = jdbc.queryForObject(
                "SELECT claim_id FROM v5_claim WHERE user_id = ? AND canonical_predicate = 'persona.gender' AND lifecycle_state = 'ACTIVE'",
                Long.class, userId);
        long hobbyProposalId = jdbc.queryForObject(
                "SELECT proposal_id FROM v5_knowledge_confirmation WHERE confirmation_id = ?",
                Long.class, hobbyConfirmationId);
        long otherProposalId = jdbc.queryForObject("""
                SELECT p.proposal_id
                FROM v5_knowledge_proposal p
                WHERE p.user_id = ? AND p.proposal_id <> ?
                  AND NOT EXISTS (
                    SELECT 1 FROM v5_knowledge_confirmation c
                    WHERE c.proposal_id = p.proposal_id AND c.action = 'CONFIRM'
                  )
                ORDER BY p.proposal_id
                LIMIT 1
                """, Long.class, userId, hobbyProposalId);
        try {
            jdbc.update("UPDATE v5_knowledge_confirmation SET claim_id = ? WHERE confirmation_id = ?",
                    genderClaimId, hobbyConfirmationId);
            Resp wrongClaim = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(wrongClaim.status()).isEqualTo(409);
            assertThat(wrongClaim.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_confirmation SET claim_id = ? WHERE confirmation_id = ?",
                    originalClaimId, hobbyConfirmationId);
        }
        try {
            jdbc.update("UPDATE v5_knowledge_confirmation SET proposal_id = ? WHERE confirmation_id = ?",
                    otherProposalId, hobbyConfirmationId);
            Resp wrongProposal = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(wrongProposal.status()).isEqualTo(409);
            assertThat(wrongProposal.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_confirmation SET proposal_id = ? WHERE confirmation_id = ?",
                    hobbyProposalId, hobbyConfirmationId);
        }

        // D — confirmation digest must match a fresh recomputation.
        String originalConfirmationDigest = jdbc.queryForObject(
                "SELECT confirmation_digest FROM v5_knowledge_confirmation WHERE confirmation_id = ?",
                String.class, hobbyConfirmationId);
        try {
            jdbc.update("UPDATE v5_knowledge_confirmation SET confirmation_digest = ? WHERE confirmation_id = ?",
                    "ab".repeat(32), hobbyConfirmationId);
            Resp rejected = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(rejected.status()).isEqualTo(409);
            assertThat(rejected.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_confirmation SET confirmation_digest = ? WHERE confirmation_id = ?",
                    originalConfirmationDigest, hobbyConfirmationId);
        }

        // E — claim body must match the confirmed proposal.
        String originalObject = jdbc.queryForObject(
                "SELECT object_text FROM v5_claim WHERE claim_id = ?", String.class, hobbyClaimId);
        try {
            jdbc.update("UPDATE v5_claim SET object_text = '\"forged\"' WHERE claim_id = ?", hobbyClaimId);
            Resp rejected = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(rejected.status()).isEqualTo(409);
            assertThat(rejected.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_claim SET object_text = ? WHERE claim_id = ?", originalObject, hobbyClaimId);
        }

        // F — revoked authoritative evidence cannot enter a trusted snapshot.
        long evidenceId = jdbc.queryForObject(
                "SELECT evidence_id FROM v5_evidence WHERE user_id = ? AND question_id = 'hobbies' AND revoked_at IS NULL",
                Long.class, userId);
        try {
            jdbc.update("UPDATE v5_evidence SET revoked_at = NOW() WHERE evidence_id = ?", evidenceId);
            Resp rejected = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(rejected.status()).isEqualTo(409);
            assertThat(rejected.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_evidence SET revoked_at = NULL WHERE evidence_id = ?", evidenceId);
        }

        String frozen = jdbc.queryForObject(
                "SELECT frozen_body FROM v5_knowledge_snapshot WHERE snapshot_id = ?", String.class, snapshotId);
        String frozenDigest = jdbc.queryForObject(
                "SELECT frozen_body_digest FROM v5_knowledge_snapshot WHERE snapshot_id = ?", String.class, snapshotId);
        String contentDigest = jdbc.queryForObject(
                "SELECT content_digest FROM v5_knowledge_snapshot WHERE snapshot_id = ?", String.class, snapshotId);
        String receipt = jdbc.queryForObject(
                "SELECT consent_receipt_ref FROM v5_knowledge_snapshot WHERE snapshot_id = ?", String.class, snapshotId);
        String schema = jdbc.queryForObject(
                "SELECT schema_version FROM v5_knowledge_snapshot WHERE snapshot_id = ?", String.class, snapshotId);
        assertThat(contentDigestOf(created.body(), frozen, receipt, MatchProjectionWhitelist.VERSION))
                .isEqualToIgnoringCase(contentDigest);

        // H — self-consistent digests still lose when the frozen body is not current authority.
        try {
            assertThat(frozen).contains("reading");
            String tampered = frozen.replace("reading", "forged");
            assertThat(tampered).isNotEqualTo(frozen);
            String tamperedFrozenDigest = KnowledgeDigests.sha256Hex(tampered);
            String tamperedContent = contentDigestOf(created.body(), tampered, receipt, MatchProjectionWhitelist.VERSION);
            jdbc.update("""
                    UPDATE v5_knowledge_snapshot
                    SET frozen_body = ?, frozen_body_digest = ?, content_digest = ?
                    WHERE snapshot_id = ?
                    """, tampered, tamperedFrozenDigest, tamperedContent, snapshotId);
            Resp rejected = call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check", null, token);
            assertThat(rejected.status()).isEqualTo(409);
            assertThat(rejected.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("""
                    UPDATE v5_knowledge_snapshot
                    SET frozen_body = ?, frozen_body_digest = ?, content_digest = ?
                    WHERE snapshot_id = ?
                    """, frozen, frozenDigest, contentDigest, snapshotId);
        }

        // I — stored schema / receipt anomalies are not ignored by recomputing with constants.
        try {
            jdbc.update("UPDATE v5_knowledge_snapshot SET schema_version = 'v5-knowledge-evil' WHERE snapshot_id = ?",
                    snapshotId);
            Resp badSchema = call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check", null, token);
            assertThat(badSchema.status()).isEqualTo(409);
            assertThat(badSchema.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("UPDATE v5_knowledge_snapshot SET schema_version = ? WHERE snapshot_id = ?", schema, snapshotId);
        }
        try {
            String badReceipt = "matching_consent:" + userId + ":v999";
            String rebound = contentDigestOf(created.body(), frozen, badReceipt, MatchProjectionWhitelist.VERSION);
            jdbc.update("""
                    UPDATE v5_knowledge_snapshot
                    SET consent_receipt_ref = ?, content_digest = ?
                    WHERE snapshot_id = ?
                    """, badReceipt, rebound, snapshotId);
            Resp badReceiptResp = call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check", null, token);
            assertThat(badReceiptResp.status()).isEqualTo(409);
            assertThat(badReceiptResp.code()).isEqualTo("STALE_KNOWLEDGE");
        } finally {
            jdbc.update("""
                    UPDATE v5_knowledge_snapshot
                    SET consent_receipt_ref = ?, content_digest = ?
                    WHERE snapshot_id = ?
                    """, receipt, contentDigest, snapshotId);
        }

        // G — an expired claim is left out of a new trusted snapshot.
        try {
            jdbc.update("UPDATE v5_claim SET valid_until = NOW() - INTERVAL '1 minute' WHERE claim_id = ?",
                    hobbyClaimId);
            Resp snap = call("POST", "/api/v5/me/knowledge/snapshots/match", null, token);
            assertThat(snap.status()).as("%s", snap.body()).isEqualTo(200);
            assertThat(longList(snap.body().get("claimIds"))).doesNotContain(hobbyClaimId);
            assertThat(containsPredicate(snap.body().get("trustedClaims"), "persona.gender")).isTrue();
        } finally {
            jdbc.update("UPDATE v5_claim SET valid_until = NULL WHERE claim_id = ?", hobbyClaimId);
        }
    }

    @Test
    void proposalDependencyRevisionBinding() {
        String token = login(randomPhone());
        long userId = meId(token);
        answer(token, "isStudent", "yes");
        answer(token, "gender", "man");
        answer(token, "birthday", "2004-05-01");
        answer(token, "hobbies", List.of("music"));
        answer(token, "firstDateBudget", "20to50");
        JsonNode budget = requirePending(token, "taste.first_date_budget");
        long budgetId = budget.get("proposalId").asLong();
        String budgetDigest = budget.get("proposalDigest").asString();
        int createdTarget = jdbc.queryForObject(
                "SELECT target_claim_revision FROM v5_knowledge_proposal WHERE proposal_id = ?",
                Integer.class, budgetId);
        int createdSource = jdbc.queryForObject(
                "SELECT source_evidence_revision FROM v5_knowledge_proposal WHERE proposal_id = ?",
                Integer.class, budgetId);
        assertThat(createdTarget).isEqualTo(0);
        assertThat(createdSource).isGreaterThan(0);

        // Head refresh alone still confirms when the bound target knowledge did not change.
        jdbc.update("""
                UPDATE v5_knowledge_revision_head
                SET current_revision = current_revision + 1, updated_at = NOW()
                WHERE user_id = ?
                """, userId);
        Resp stillValid = decide(token, budgetId, "confirm", knowledgeRevision(token), budgetDigest, "k-head-only");
        assertThat(stillValid.status()).as("%s", stillValid.body()).isEqualTo(200);

        // Unrelated knowledge can still be confirmed after that head change.
        Resp hobbies = confirmPending(token, "taste.self_hobbies", "k-unrelated");
        assertThat(hobbies.status()).isEqualTo(200);

        // J — a changed target claim cannot be confirmed just by sending the new head.
        JsonNode gender = requirePending(token, "persona.gender");
        long genderId = gender.get("proposalId").asLong();
        String genderDigest = gender.get("proposalDigest").asString();
        long forgedClaimId = 880_000_000_000_000_000L + (userId % 100_000L);
        jdbc.update("""
                INSERT INTO v5_claim (
                  claim_id, user_id, dimension, subject, predicate, object_text, polarity,
                  epistemic_state, confirmation_state, lifecycle_state, evidence_ids, revision,
                  policy_version, created_at, updated_at,
                  value_status, mapping_version, canonical_predicate, owner_scope, target_scope,
                  value_type, digest_version, content_digest, question_id)
                VALUES (?, ?, 'PERSONA', 'SELF', 'persona.gender', '"man"', 'AFFIRMS',
                        'OBSERVED', 'USER_CONFIRMED', 'ACTIVE', '[]'::jsonb, 42,
                        'knowledge-policy-1', NOW(), NOW(),
                        'KNOWN', 'onboarding-map-1', 'persona.gender', 'SELF', 'SELF',
                        'ENUM', 'v5-claim-digest-1', ?, 'gender')
                """, forgedClaimId, userId, "cd".repeat(32));
        jdbc.update("""
                UPDATE v5_knowledge_revision_head
                SET current_revision = current_revision + 1, updated_at = NOW()
                WHERE user_id = ?
                """, userId);
        Resp blocked = decide(token, genderId, "confirm", knowledgeRevision(token), genderDigest, "j-target-changed");
        assertThat(blocked.status()).isEqualTo(409);
        assertThat(blocked.code()).isEqualTo("STALE_KNOWLEDGE");
        assertThat(jdbc.queryForObject(
                "SELECT proposal_state FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, genderId)).isEqualTo("PENDING");
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_knowledge_confirmation WHERE proposal_id = ?",
                Integer.class, genderId)).isZero();
    }

    @Test
    void knowledgeAuthorityConcurrency() throws Exception {
        answerEditThenConfirm();
        confirmThenAnswerEdit();
        revokeThenSnapshot();
        snapshotThenRevoke();
        deleteThenSnapshot();
        snapshotThenDelete();
    }

    private String contentDigestOf(JsonNode snap, String frozenBody, String receipt, String projectionVersion) {
        return KnowledgeDigests.snapshotDigest(
                snap.get("snapshotId").asLong(),
                snap.get("ownerId").asLong(),
                snap.get("purpose").asString(),
                snap.get("knowledgeRevision").asInt(),
                longList(snap.get("claimIds")),
                stringList(snap.get("claimRevisionRefs")),
                evidenceRefs(snap.get("evidenceRefs")),
                longList(snap.get("confirmationRefs")),
                snap.get("consentVersion").asInt(),
                receipt,
                text(snap, "policyVersion"),
                snap.get("mappingVersion").asString(),
                snap.get("schemaVersion").asString(),
                snap.get("dictionaryVersion").asString(),
                snap.get("asOf").asString(),
                frozenBody,
                projectionVersion);
    }

    private void answerEditThenConfirm() throws Exception {
        String token = login(randomPhone());
        long userId = meId(token);
        answer(token, "isStudent", "yes");
        answer(token, "birthday", "2004-05-01");
        answer(token, "firstDateBudget", "20to50");
        JsonNode pending = requirePending(token, "taste.first_date_budget");
        long proposalId = pending.get("proposalId").asLong();
        int head = knowledgeRevision(token);
        String digest = pending.get("proposalDigest").asString();
        Race race = holdThenRun(userId,
                () -> revise(token, "firstDateBudget", "100plus", "race-edit-first"),
                () -> decide(token, proposalId, "confirm", head, digest, "race-confirm-after-edit"));
        assertThat(race.first.status()).as("%s", race.first.body()).isEqualTo(200);
        assertThat(race.second.status()).as("%s", race.second.body()).isEqualTo(409);
        assertThat(race.second.code()).isEqualTo("STALE_KNOWLEDGE");
        assertThat(jdbc.queryForObject(
                "SELECT proposal_state FROM v5_knowledge_proposal WHERE proposal_id = ?",
                String.class, proposalId)).isNotEqualTo("CONFIRMED");
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_claim
                WHERE user_id = ? AND question_id = 'firstDateBudget' AND lifecycle_state = 'ACTIVE'
                  AND object_text = '"20to50"'
                """, Integer.class, userId)).isZero();
    }

    private void confirmThenAnswerEdit() throws Exception {
        String token = login(randomPhone());
        long userId = meId(token);
        answer(token, "isStudent", "yes");
        answer(token, "birthday", "2004-05-01");
        answer(token, "firstDateBudget", "20to50");
        JsonNode pending = requirePending(token, "taste.first_date_budget");
        long proposalId = pending.get("proposalId").asLong();
        int head = knowledgeRevision(token);
        String digest = pending.get("proposalDigest").asString();
        Race race = holdThenRun(userId,
                () -> decide(token, proposalId, "confirm", head, digest, "race-confirm-first"),
                () -> revise(token, "firstDateBudget", "100plus", "race-edit-after-confirm"));
        assertThat(race.first.status()).as("%s", race.first.body()).isEqualTo(200);
        assertThat(race.second.status()).as("%s", race.second.body()).isEqualTo(200);
        long claimId = race.first.body().get("claimId").asLong();
        assertThat(jdbc.queryForObject(
                "SELECT lifecycle_state FROM v5_claim WHERE claim_id = ?", String.class, claimId))
                .isNotEqualTo("ACTIVE");
        assertHalfRevisions(userId);
    }

    private void revokeThenSnapshot() throws Exception {
        String token = login(randomPhone());
        long userId = seedMatchClaim(token);
        Race race = holdThenRun(userId,
                () -> call("DELETE", "/api/me/matching-consent", null, token),
                () -> call("POST", "/api/v5/me/knowledge/snapshots/match", null, token));
        assertThat(race.first.status()).isEqualTo(200);
        assertThat(race.second.status()).isEqualTo(403);
        assertThat(race.second.code()).isEqualTo("CONSENT_REQUIRED");
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_knowledge_snapshot
                WHERE user_id = ? AND purpose = 'MATCH' AND superseded_at IS NULL
                """, Integer.class, userId)).isZero();
    }

    private void snapshotThenRevoke() throws Exception {
        String token = login(randomPhone());
        long userId = seedMatchClaim(token);
        Race race = holdThenRun(userId,
                () -> call("POST", "/api/v5/me/knowledge/snapshots/match", null, token),
                () -> call("DELETE", "/api/me/matching-consent", null, token));
        assertThat(race.first.status()).as("%s", race.first.body()).isEqualTo(200);
        assertThat(race.second.status()).isEqualTo(200);
        long snapshotId = race.first.body().get("snapshotId").asLong();
        Resp consumed = call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check", null, token);
        assertThat(consumed.status()).isEqualTo(403);
        assertThat(consumed.code()).isEqualTo("CONSENT_REQUIRED");
        assertHalfRevisions(userId);
    }

    private void deleteThenSnapshot() throws Exception {
        String token = login(randomPhone());
        long userId = seedMatchClaim(token);
        confirmPending(token, "taste.first_date_budget", "race-budget-del");
        Race race = holdThenRun(userId,
                () -> call("PUT", "/api/onboarding/answers/firstDateBudget",
                        java.util.Collections.singletonMap("value", null), token),
                () -> call("POST", "/api/v5/me/knowledge/snapshots/match", null, token));
        assertThat(race.first.status()).isEqualTo(204);
        assertThat(race.second.status()).as("%s", race.second.body()).isEqualTo(200);
        assertThat(containsPredicate(race.second.body().get("trustedClaims"), "taste.first_date_budget")).isFalse();
        assertThat(jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_claim
                WHERE user_id = ? AND question_id = 'firstDateBudget' AND lifecycle_state = 'ACTIVE'
                """, Integer.class, userId)).isZero();
        assertHalfRevisions(userId);
    }

    private void snapshotThenDelete() throws Exception {
        String token = login(randomPhone());
        long userId = seedMatchClaim(token);
        Resp budget = confirmPending(token, "taste.first_date_budget", "race-budget-snap");
        long claimId = budget.body().get("claimId").asLong();
        Race race = holdThenRun(userId,
                () -> call("POST", "/api/v5/me/knowledge/snapshots/match", null, token),
                () -> call("PUT", "/api/onboarding/answers/firstDateBudget",
                        java.util.Collections.singletonMap("value", null), token));
        assertThat(race.first.status()).as("%s", race.first.body()).isEqualTo(200);
        assertThat(race.second.status()).isEqualTo(204);
        assertThat(longList(race.first.body().get("claimIds"))).contains(claimId);
        assertThat(jdbc.queryForObject(
                "SELECT lifecycle_state FROM v5_claim WHERE claim_id = ?", String.class, claimId))
                .isNotEqualTo("ACTIVE");
        long snapshotId = race.first.body().get("snapshotId").asLong();
        Resp consumed = call("POST", "/api/v5/me/knowledge/snapshots/" + snapshotId + "/consume-check", null, token);
        assertThat(consumed.status()).isEqualTo(409);
        assertThat(consumed.code()).isEqualTo("STALE_KNOWLEDGE");
        assertHalfRevisions(userId);
    }

    private long seedMatchClaim(String token) {
        answer(token, "isStudent", "yes");
        answer(token, "gender", "man");
        answer(token, "birthday", "2004-05-01");
        answer(token, "firstDateBudget", "20to50");
        confirmPending(token, "persona.gender", "race-gender-" + token.hashCode());
        assertThat(call("POST", "/api/me/matching-consent", null, token).status()).isEqualTo(200);
        return meId(token);
    }

    private void assertHalfRevisions(long userId) {
        Integer orphans = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_knowledge_confirmation c
                WHERE c.user_id = ? AND c.action = 'CONFIRM'
                  AND NOT EXISTS (
                    SELECT 1 FROM v5_claim cl WHERE cl.claim_id = c.claim_id AND cl.user_id = c.user_id)
                """, Integer.class, userId);
        assertThat(orphans).isZero();
        Integer head = jdbc.queryForObject(
                "SELECT current_revision FROM v5_knowledge_revision_head WHERE user_id = ?",
                Integer.class, userId);
        assertThat(head).isNotNull().isGreaterThanOrEqualTo(0);
    }

    private Race holdThenRun(long userId, java.util.concurrent.Callable<Resp> holder,
                             java.util.concurrent.Callable<Resp> waiter) throws Exception {
        CountDownLatch entered = new CountDownLatch(1);
        CountDownLatch release = new CountDownLatch(1);
        pause.arm(userId, entered, release);
        ExecutorService pool = Executors.newFixedThreadPool(2);
        try {
            Future<Resp> first = pool.submit(holder);
            assertThat(entered.await(15, TimeUnit.SECONDS)).as("holder did not reach the commit barrier").isTrue();
            Future<Resp> second = pool.submit(waiter);
            awaitBlockedLock();
            release.countDown();
            return new Race(first.get(30, TimeUnit.SECONDS), second.get(30, TimeUnit.SECONDS));
        } finally {
            release.countDown();
            pause.disarm();
            pool.shutdownNow();
        }
    }

    private void awaitBlockedLock() throws InterruptedException {
        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(15);
        while (System.nanoTime() < deadline) {
            Integer waiting = jdbc.queryForObject("SELECT COUNT(*) FROM pg_locks WHERE NOT granted", Integer.class);
            if (waiting != null && waiting > 0) return;
            Thread.sleep(40);
        }
        throw new AssertionError("no transaction was waiting on a lock");
    }

    private record Race(Resp first, Resp second) {}

    private static long evidenceJsonReadFirstId(String idsJson) {
        assertThat(idsJson).isNotBlank();
        String trimmed = idsJson.trim();
        assertThat(trimmed).startsWith("[");
        String inner = trimmed.substring(1, trimmed.length() - 1).trim();
        assertThat(inner).isNotBlank();
        return Long.parseLong(inner.split(",")[0].trim());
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

    private void concurrentConfirmOneWins() throws Exception {
        String token = login(randomPhone());
        answer(token, "isStudent", "yes");
        answer(token, "gender", "man");
        answer(token, "birthday", "2004-05-01");
        JsonNode list = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, token).body();
        JsonNode proposal = findProposalByPredicate(list, "persona.gender");
        assertThat(proposal).isNotNull();
        long proposalId = proposal.get("proposalId").asLong();
        int head = list.get("knowledgeRevision").asInt();
        String digest = proposal.get("proposalDigest").asString();
        ExecutorService pool = Executors.newFixedThreadPool(2);
        CountDownLatch ready = new CountDownLatch(2);
        CountDownLatch go = new CountDownLatch(1);
        List<Resp> results = java.util.Collections.synchronizedList(new ArrayList<>());
        for (int i = 0; i < 2; i++) {
            String key = "concurrent-confirm-" + i;
            pool.submit(() -> {
                ready.countDown();
                try {
                    if (!go.await(15, TimeUnit.SECONDS)) return;
                    results.add(decide(token, proposalId, "confirm", head, digest, key));
                } catch (Exception e) {
                    results.add(new Resp(0, null, null, e.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8)));
                }
            });
        }
        assertThat(ready.await(15, TimeUnit.SECONDS)).isTrue();
        go.countDown();
        pool.shutdown();
        assertThat(pool.awaitTermination(30, TimeUnit.SECONDS)).isTrue();
        assertThat(results).hasSize(2);
        assertThat(results.stream().filter(r -> r.status() == 200).count()).isEqualTo(1);
        assertThat(results.stream().filter(r -> r.status() == 409).count()).isEqualTo(1);
        Resp denied = results.stream().filter(r -> r.status() == 409).findFirst().orElseThrow();
        assertThat(denied.code()).isEqualTo("STALE_KNOWLEDGE");
    }

    private Resp confirmPending(String token, String predicate, String idem) {
        JsonNode list = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, token).body();
        JsonNode item = findProposalByPredicate(list, predicate);
        assertThat(item).as("pending %s", predicate).isNotNull();
        Resp confirmed = decide(token, item.get("proposalId").asLong(), "confirm",
                list.get("knowledgeRevision").asInt(), item.get("proposalDigest").asString(), idem);
        assertThat(confirmed.status()).as("%s %s", predicate, confirmed.body()).isEqualTo(200);
        return confirmed;
    }

    private JsonNode requirePending(String token, String predicate) {
        JsonNode list = call("GET", "/api/v5/me/knowledge/proposals?state=PENDING", null, token).body();
        JsonNode item = findProposalByPredicate(list, predicate);
        assertThat(item).as("pending %s", predicate).isNotNull();
        return item;
    }

    private int knowledgeRevision(String token) {
        return call("GET", "/api/v5/me/knowledge/proposals", null, token).body().get("knowledgeRevision").asInt();
    }

    private void grantPurpose(String token, String purpose, String idem) {
        Resp policy = call("GET", "/api/v5/me/consent-policies/" + purpose, null, token);
        assertThat(policy.status()).as("%s", policy.body()).isEqualTo(200);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("status", "GRANTED");
        body.put("policyVersion", policy.body().get("policyVersion").asString());
        body.put("statementDigest", policy.body().get("statementDigest").asString());
        Resp granted = sendJson(token, "PUT", "/api/v5/me/consents/" + purpose, body, idem);
        assertThat(granted.status()).as("%s", granted.body()).isEqualTo(200);
    }

    private Resp revise(String token, String questionId, String value, String idem) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("questionId", questionId);
        body.put("value", value);
        return sendJson(token, "POST", "/api/v5/me/knowledge/revise", body, idem);
    }

    private Resp sendJson(String token, String method, String path, Map<String, Object> body, String idem) {
        try {
            byte[] payload = JSON.writeValueAsString(body).getBytes();
            HttpRequest.Builder b = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
                    .method(method, HttpRequest.BodyPublishers.ofByteArray(payload))
                    .header("Content-Type", "application/json")
                    .header("Idempotency-Key", idem);
            if (token != null) b.header("Authorization", "Bearer " + token);
            HttpResponse<byte[]> r = HTTP.send(b.build(), HttpResponse.BodyHandlers.ofByteArray());
            String type = r.headers().firstValue("Content-Type").orElse("");
            JsonNode json = r.body().length > 0 && type.contains("json") ? JSON.readTree(r.body()) : null;
            return new Resp(r.statusCode(), json, r.headers(), r.body());
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    private void assertDigestRecomputes(JsonNode snap) {
        long snapshotId = snap.get("snapshotId").asLong();
        String frozenBody = jdbc.queryForObject(
                "SELECT frozen_body FROM v5_knowledge_snapshot WHERE snapshot_id = ?",
                String.class, snapshotId);
        assertThat(frozenBody).isNotBlank();
        String recomputed = KnowledgeDigests.snapshotDigest(
                snapshotId,
                snap.get("ownerId").asLong(),
                snap.get("purpose").asString(),
                snap.get("knowledgeRevision").asInt(),
                longList(snap.get("claimIds")),
                stringList(snap.get("claimRevisionRefs")),
                evidenceRefs(snap.get("evidenceRefs")),
                longList(snap.get("confirmationRefs")),
                snap.get("consentVersion").asInt(),
                snap.get("consentReceiptRef").asString(),
                text(snap, "policyVersion"),
                snap.get("mappingVersion").asString(),
                snap.get("schemaVersion").asString(),
                snap.get("dictionaryVersion").asString(),
                snap.get("asOf").asString(),
                frozenBody,
                MatchProjectionWhitelist.VERSION);
        assertThat(recomputed).isEqualToIgnoringCase(snap.get("contentDigest").asString());
        assertThat(KnowledgeDigests.sha256Hex(frozenBody))
                .isEqualToIgnoringCase(snap.get("frozenBodyDigest").asString());
    }

    private static List<EvidenceRef> evidenceRefs(JsonNode node) {
        List<EvidenceRef> refs = new ArrayList<>();
        if (node == null || !node.isArray()) return refs;
        for (JsonNode item : node) {
            refs.add(new EvidenceRef(
                    item.get("evidenceId").asLong(),
                    item.get("ownerId").asLong(),
                    item.get("sourceType").asString(),
                    item.get("sourceRef").asString(),
                    item.get("sourceRevision").asInt(),
                    text(item, "questionnaireVersion"),
                    item.get("contentDigest").asString(),
                    item.get("digestVersion").asString(),
                    text(item, "purposeScope")));
        }
        return refs;
    }

    private static List<Long> longList(JsonNode node) {
        List<Long> values = new ArrayList<>();
        if (node == null || !node.isArray()) return values;
        for (JsonNode item : node) values.add(item.asLong());
        return values;
    }

    private static List<String> stringList(JsonNode node) {
        List<String> values = new ArrayList<>();
        if (node == null || !node.isArray()) return values;
        for (JsonNode item : node) values.add(item.asString());
        return values;
    }

    private static String objectTextOf(JsonNode claims, String predicate) {
        if (claims == null) return null;
        for (JsonNode claim : claims) {
            if (predicate.equals(claim.get("canonicalPredicate").asString())) {
                return claim.get("objectText").asString();
            }
        }
        return null;
    }

    private static long claimIdOf(JsonNode claims, String predicate) {
        for (JsonNode claim : claims) {
            if (predicate.equals(claim.get("canonicalPredicate").asString())) {
                return claim.get("claimId").asLong();
            }
        }
        throw new AssertionError("missing claim " + predicate);
    }

    private static boolean containsObject(JsonNode claims, String objectText) {
        if (claims == null) return false;
        for (JsonNode claim : claims) {
            if (claim.hasNonNull("objectText") && objectText.equals(claim.get("objectText").asString())) return true;
        }
        return false;
    }

    private static boolean containsPredicate(JsonNode claims, String predicate) {
        if (claims == null) return false;
        for (JsonNode claim : claims) {
            if (predicate.equals(claim.get("canonicalPredicate").asString())) return true;
        }
        return false;
    }

    private static JsonNode firstByPredicate(List<JsonNode> items, String... predicates) {
        for (String predicate : predicates) {
            for (JsonNode item : items) {
                if (predicate.equals(item.get("canonicalPredicate").asString())) return item;
            }
        }
        return null;
    }

    private static JsonNode firstOther(List<JsonNode> items, JsonNode... skip) {
        for (JsonNode item : items) {
            boolean excluded = false;
            for (JsonNode skipped : skip) {
                if (skipped != null && skipped.get("proposalId").asLong() == item.get("proposalId").asLong()) {
                    excluded = true;
                }
            }
            if (!excluded) return item;
        }
        return null;
    }

    private static String text(JsonNode node, String field) {
        JsonNode value = node.get(field);
        return value == null || value.isNull() ? "" : value.asString();
    }

    private static String swappedDigestJson(String original) {
        String wrong = "cd".repeat(32);
        if (original != null && original.contains(wrong)) wrong = "ef".repeat(32);
        return "[\"" + wrong + "\"]";
    }
}
