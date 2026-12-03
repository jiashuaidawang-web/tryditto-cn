package cn.aiditto.admin.provider;

import cn.aiditto.admin.AdminProperties;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import org.springframework.stereotype.Component;

import java.net.InetAddress;
import java.net.URI;
import java.net.UnknownHostException;
import java.util.Locale;
import java.util.Set;

@Component
public class AdminUrlValidator {
    private final AdminProperties properties;

    public AdminUrlValidator(AdminProperties properties) {
        this.properties = properties;
    }

    public void validateProviderBaseUrl(String raw) {
        if (raw == null || raw.isBlank()) throw DomainException.invalid("baseUrl", "缺少 baseUrl");
        URI uri;
        try {
            uri = URI.create(raw.trim());
        } catch (Exception e) {
            throw new DomainException(ErrorCode.SSRF_DENIED, "地址无效");
        }
        if (!"https".equalsIgnoreCase(uri.getScheme())) {
            throw new DomainException(ErrorCode.SSRF_DENIED, "仅允许 https");
        }
        String host = uri.getHost();
        if (host == null || host.isBlank()) {
            throw new DomainException(ErrorCode.SSRF_DENIED, "缺少主机名");
        }
        String normalized = host.toLowerCase(Locale.ROOT);
        if (normalized.equals("localhost") || normalized.endsWith(".localhost")
                || normalized.equals("metadata.google.internal")) {
            throw new DomainException(ErrorCode.SSRF_DENIED, "禁止内网/元数据地址");
        }
        Set<String> allow = properties.allowedProviderHosts();
        if (allow.contains(normalized)) {
            return;
        }
        // Non-allowlisted hosts: reject after private-IP / metadata checks.
        if (looksLikeIp(normalized)) {
            rejectPrivateIp(normalized);
        }
        throw new DomainException(ErrorCode.SSRF_DENIED, "主机不在允许列表");
    }

    private static boolean looksLikeIp(String host) {
        return host.chars().filter(ch -> ch == '.').count() == 3
                && host.chars().allMatch(ch -> ch == '.' || Character.isDigit(ch));
    }

    private static void rejectPrivateIp(String host) {
        try {
            InetAddress addr = InetAddress.getByName(host);
            if (addr.isAnyLocalAddress() || addr.isLoopbackAddress() || addr.isLinkLocalAddress()
                    || addr.isSiteLocalAddress() || addr.isMulticastAddress()) {
                throw new DomainException(ErrorCode.SSRF_DENIED, "禁止私有地址");
            }
            byte[] bytes = addr.getAddress();
            if (bytes.length == 4) {
                int b0 = bytes[0] & 0xff;
                int b1 = bytes[1] & 0xff;
                if (b0 == 169 && b1 == 254) {
                    throw new DomainException(ErrorCode.SSRF_DENIED, "禁止链路本地地址");
                }
            }
        } catch (UnknownHostException e) {
            throw new DomainException(ErrorCode.SSRF_DENIED, "主机无法解析");
        }
    }

    public void validateCredentialRef(String ref) {
        if (ref == null || ref.isBlank() || !ref.startsWith("DITTO_")) {
            throw DomainException.invalid("credentialRef", "credential_ref 必须以 DITTO_ 开头");
        }
        if (!properties.allowedCredentialRefs().contains(ref)) {
            throw DomainException.invalid("credentialRef", "credential_ref 不在允许列表");
        }
    }
}
