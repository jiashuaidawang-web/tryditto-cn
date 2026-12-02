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
    /** v2: body+evidence only — knowledge head CAS uses confirm baseRevision separately. */
    public static final String PROPOSAL_DIGEST_VERSION = "v5-proposal-digest-2";
    public static final String SNAPSHOT_DIGEST_VERSION = "v5-snapshot-digest-1";
    public static final String CLAIM_DIGEST_VERSION = "v5-claim-digest-1";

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
            List<Long> evidenceIds,
            List<String> evidenceDigests,
            String mappingVersion) {
        String canonical = String.join("\n",
                PROPOSAL_DIGEST_VERSION,
                Long.toString(proposalId),
                Long.toString(subjectUserId),
                nullToEmpty(targetClaimKey),
                nullToEmpty(dimension),
                nullToEmpty(canonicalPredicate),
                nullToEmpty(candidateCanonical),
                longsCanonical(evidenceIds),
                stringsCanonical(evidenceDigests),
                nullToEmpty(mappingVersion));
        return sha256Hex(canonical);
    }

    public static String snapshotDigest(
            long snapshotId,
            long ownerId,
            String purpose,
            int knowledgeRevision,
            List<Long> claimIds,
            List<String> claimRevisionRefs,
            List<Long> evidenceIds,
            List<Long> confirmationIds,
            int consentVersion,
            String consentReceiptRef,
            String policyVersion,
            String mappingVersion,
            String schemaVersion,
            String dictionaryVersion,
            String asOfIso,
            String claimsBodyCanonical) {
        String canonical = String.join("\n",
                SNAPSHOT_DIGEST_VERSION,
                Long.toString(snapshotId),
                Long.toString(ownerId),
                nullToEmpty(purpose),
                Integer.toString(knowledgeRevision),
                longsCanonical(claimIds),
                stringsCanonical(claimRevisionRefs),
                longsCanonical(evidenceIds),
                longsCanonical(confirmationIds),
                Integer.toString(consentVersion),
                nullToEmpty(consentReceiptRef),
                nullToEmpty(policyVersion),
                nullToEmpty(mappingVersion),
                nullToEmpty(schemaVersion),
                nullToEmpty(dictionaryVersion),
                nullToEmpty(asOfIso),
                nullToEmpty(claimsBodyCanonical));
        return sha256Hex(canonical);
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
