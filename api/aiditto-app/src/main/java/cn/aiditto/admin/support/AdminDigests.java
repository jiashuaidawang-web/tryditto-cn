package cn.aiditto.admin.support;

import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.infra.json.Json;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

public final class AdminDigests {
    private AdminDigests() {}

    public static String sha256Hex(String utf8) {
        return KnowledgeDigests.sha256Hex(utf8 == null ? "" : utf8);
    }

    public static String sha256OfBytes(byte[] bytes) {
        try {
            byte[] dig = MessageDigest.getInstance("SHA-256").digest(bytes == null ? new byte[0] : bytes);
            return HexFormat.of().formatHex(dig);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    public static String tokenHash(String token) {
        return sha256OfBytes(token.getBytes(StandardCharsets.UTF_8));
    }

    public static String requestDigest(Object body) {
        return sha256Hex(Json.canonicalWrite(body));
    }
}
