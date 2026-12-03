package cn.aiditto.domain.knowledge;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.stream.Collectors;

/**
 * Server-side digests for evidence, proposals, and purpose-scoped snapshots.
 * Caller-supplied digests are never authority.
 */
public final class KnowledgeDigests {
    public static final String EVIDENCE_DIGEST_VERSION = "v5-evidence-digest-1";
    /**
     * v4 binds the immutable source-evidence revision and the post-invalidation target claim revision.
     * v3 proposals fail closed and cannot be confirmed or newly consumed.
     */
    public static final String PROPOSAL_DIGEST_VERSION = "v5-proposal-digest-4";
    /**
     * v5 binds each evidence ref's own source revision. It does not require every ref to share
     * one {@code sourceEvidenceRevision}. v4 remains valid and is not recomputed into v5.
     */
    public static final String PROPOSAL_DIGEST_VERSION_V5 = "v5-proposal-digest-5";
    /** v2: includes frozen body + confirmation refs. */
    public static final String SNAPSHOT_DIGEST_VERSION = "v5-snapshot-digest-2";
    public static final String CLAIM_DIGEST_VERSION = "v5-claim-digest-1";
    public static final String CONFIRMATION_DIGEST_VERSION = "v5-confirmation-digest-1";

    private KnowledgeDigests() {}

    public static String sha256Hex(String utf8) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(md.digest(utf8.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256", e);
        }
    }

    public static String evidenceDigest(
            long subjectUserId,
            String sourceType,
            String sourceRef,
            int sourceRevision,
            String questionnaireVersion,
            String questionId,
            String contentCanonical) {
        String canonical = String.join("\n",
                EVIDENCE_DIGEST_VERSION,
                Long.toString(subjectUserId),
                nullToEmpty(sourceType),
                nullToEmpty(sourceRef),
                Integer.toString(sourceRevision),
                nullToEmpty(questionnaireVersion),
                nullToEmpty(questionId),
                nullToEmpty(contentCanonical));
        return sha256Hex(canonical);
    }

    public static String proposalDigest(
            long proposalId,
            long subjectUserId,
            String targetClaimKey,
            String dimension,
            String canonicalPredicate,
            String candidateCanonical,
            List<EvidenceRef> evidenceRefs,
            String mappingVersion,
            int sourceEvidenceRevision,
            int targetClaimRevision) {
        if (evidenceRefs == null || evidenceRefs.isEmpty()) {
            throw new IllegalArgumentException("evidenceRefs required");
        }
        String canonical = String.join("\n",
                PROPOSAL_DIGEST_VERSION,
                Long.toString(proposalId),
                Long.toString(subjectUserId),
                nullToEmpty(targetClaimKey),
                nullToEmpty(dimension),
                nullToEmpty(canonicalPredicate),
                nullToEmpty(candidateCanonical),
                EvidenceRef.canonicalList(evidenceRefs),
                nullToEmpty(mappingVersion),
                Integer.toString(sourceEvidenceRevision),
                Integer.toString(targetClaimRevision));
        return sha256Hex(canonical);
    }

    /**
     * Forward digest for proposals whose evidence refs may carry different source revisions.
     * The canonical form uses {@code PER_REF} instead of a single shared source revision.
     * v4 bytes are unchanged.
     */
    public static String proposalDigestPerEvidence(
            long proposalId,
            long subjectUserId,
            String targetClaimKey,
            String dimension,
            String canonicalPredicate,
            String candidateCanonical,
            List<EvidenceRef> evidenceRefs,
            String mappingVersion,
            int targetClaimRevision) {
        if (evidenceRefs == null || evidenceRefs.isEmpty()) {
            throw new IllegalArgumentException("evidenceRefs required");
        }
        String canonical = String.join("\n",
                PROPOSAL_DIGEST_VERSION_V5,
                Long.toString(proposalId),
                Long.toString(subjectUserId),
                nullToEmpty(targetClaimKey),
                nullToEmpty(dimension),
                nullToEmpty(canonicalPredicate),
                nullToEmpty(candidateCanonical),
                EvidenceRef.canonicalList(evidenceRefs),
                nullToEmpty(mappingVersion),
                "PER_REF",
                Integer.toString(targetClaimRevision));
        return sha256Hex(canonical);
    }

    public static String snapshotDigest(
            long snapshotId,
            long ownerId,
            String purpose,
            int knowledgeRevision,
            List<Long> claimIds,
            List<String> claimRevisionRefs,
            List<EvidenceRef> evidenceRefs,
            List<Long> confirmationIds,
            int consentVersion,
            String consentReceiptRef,
            String policyVersion,
            String mappingVersion,
            String schemaVersion,
            String dictionaryVersion,
            String asOfIso,
            String frozenBodyCanonical,
            String matchProjectionVersion) {
        String canonical = String.join("\n",
                SNAPSHOT_DIGEST_VERSION,
                Long.toString(snapshotId),
                Long.toString(ownerId),
                nullToEmpty(purpose),
                Integer.toString(knowledgeRevision),
                longsCanonical(claimIds),
                stringsCanonical(claimRevisionRefs),
                EvidenceRef.canonicalList(evidenceRefs),
                longsCanonical(confirmationIds),
                Integer.toString(consentVersion),
                nullToEmpty(consentReceiptRef),
                nullToEmpty(policyVersion),
                nullToEmpty(mappingVersion),
                nullToEmpty(schemaVersion),
                nullToEmpty(dictionaryVersion),
                nullToEmpty(asOfIso),
                nullToEmpty(matchProjectionVersion),
                nullToEmpty(frozenBodyCanonical));
        return sha256Hex(canonical);
    }

    public static String confirmationDigest(
            long confirmationId,
            long userId,
            long proposalId,
            String action,
            int baseRevision,
            Integer resultRevision,
            String proposalDigest,
            Long claimId,
            List<EvidenceRef> evidenceRefs) {
        return sha256Hex(String.join("\n",
                CONFIRMATION_DIGEST_VERSION,
                Long.toString(confirmationId),
                Long.toString(userId),
                Long.toString(proposalId),
                nullToEmpty(action).toUpperCase(Locale.ROOT),
                Integer.toString(baseRevision),
                resultRevision == null ? "" : Integer.toString(resultRevision),
                nullToEmpty(proposalDigest).toLowerCase(Locale.ROOT),
                claimId == null ? "" : Long.toString(claimId),
                EvidenceRef.canonicalList(evidenceRefs)));
    }

    public static String confirmRequestDigest(
            String action,
            long proposalId,
            int baseRevision,
            String proposalDigest) {
        return sha256Hex(String.join("\n",
                nullToEmpty(action).toUpperCase(Locale.ROOT),
                Long.toString(proposalId),
                Integer.toString(baseRevision),
                nullToEmpty(proposalDigest).toLowerCase(Locale.ROOT)));
    }

    public static String reviseRequestDigest(String questionId, String valueCanonical, Integer expectedHead) {
        return sha256Hex(String.join("\n",
                "REVISE",
                nullToEmpty(questionId),
                nullToEmpty(valueCanonical),
                expectedHead == null ? "" : Integer.toString(expectedHead)));
    }

    /** Stable 63-bit positive id from natural key bytes (R09-22 conflict surface). */
    public static long stableId(String... parts) {
        String joined = String.join("\u0001", parts == null ? new String[0] : parts);
        byte[] dig;
        try {
            dig = MessageDigest.getInstance("SHA-256").digest(joined.getBytes(StandardCharsets.UTF_8));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256", e);
        }
        long v = 0;
        for (int i = 0; i < 8; i++) {
            v = (v << 8) | (dig[i] & 0xffL);
        }
        v &= Long.MAX_VALUE;
        return v == 0 ? 1L : v;
    }

    private static String longsCanonical(List<Long> values) {
        if (values == null || values.isEmpty()) return "[]";
        return values.stream().sorted().map(String::valueOf).collect(Collectors.joining(",", "[", "]"));
    }

    private static String stringsCanonical(List<String> values) {
        if (values == null || values.isEmpty()) return "[]";
        return values.stream()
                .map(s -> s == null ? "" : s.toLowerCase(Locale.ROOT))
                .sorted()
                .map(s -> "\"" + s + "\"")
                .collect(Collectors.joining(",", "[", "]"));
    }

    private static String nullToEmpty(String value) {
        return value == null ? "" : value;
    }
}
