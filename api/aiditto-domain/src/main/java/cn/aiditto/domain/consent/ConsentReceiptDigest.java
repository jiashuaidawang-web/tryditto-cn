package cn.aiditto.domain.consent;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.stream.Collectors;

/**
 * Server-side SHA-256 over a canonical receipt serialization.
 * Caller-supplied digests are never treated as authority (R09-32).
 */
public final class ConsentReceiptDigest {
    private ConsentReceiptDigest() {}

    public static String sha256Hex(String utf8) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] dig = md.digest(utf8.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(dig);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256", e);
        }
    }

    public static String statementDigest(String statementText) {
        if (statementText == null) throw new IllegalArgumentException("statementText");
        return sha256Hex(statementText);
    }

    public static String scopesCanonical(List<String> scopes) {
        if (scopes == null || scopes.isEmpty()) return "[]";
        return scopes.stream()
                .sorted()
                .map(s -> "\"" + s.replace("\"", "") + "\"")
                .collect(Collectors.joining(",", "[", "]"));
    }

    public static String receiptDigest(
            String receiptId,
            long userId,
            ConsentPurpose purpose,
            ConsentStatus status,
            int consentVersion,
            String policyVersion,
            String statementDigest,
            List<String> allowedDataScopes,
            String source,
            Instant issuedAt,
            Instant effectiveAt,
            Instant expiresAt,
            Instant revokedAt) {
        String canonical = String.join("\n",
                nullToEmpty(receiptId),
                Long.toString(userId),
                purpose.name(),
                status.name(),
                Integer.toString(consentVersion),
                nullToEmpty(policyVersion),
                nullToEmpty(statementDigest).toLowerCase(Locale.ROOT),
                scopesCanonical(allowedDataScopes),
                nullToEmpty(source),
                instant(issuedAt),
                instant(effectiveAt),
                instant(expiresAt),
                instant(revokedAt));
        return sha256Hex(canonical);
    }

    public static String requestDigest(ConsentStatus status, String policyVersion, String statementDigest) {
        return sha256Hex(status.name() + "\n" + nullToEmpty(policyVersion) + "\n"
                + nullToEmpty(statementDigest).toLowerCase(Locale.ROOT));
    }

    private static String instant(Instant value) {
        return value == null ? "" : value.toString();
    }

    private static String nullToEmpty(String value) {
        return value == null ? "" : value;
    }
}
