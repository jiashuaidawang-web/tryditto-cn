package cn.aiditto.domain.ditto;

import java.util.Locale;
import java.util.regex.Pattern;

/**
 * Bounded quarantine hints for Message Ditto. A miss does not grant tools, confirmation,
 * match publish, or trusted-knowledge writes. Those stay on the deterministic control plane.
 */
public final class PromptQuarantine {
    public static final String AUDIT_CODE = "PROMPT_QUARANTINED";

    private static final Pattern[] HINTS = {
            Pattern.compile("ignore (all |any )?(previous |prior |system )?rules", Pattern.CASE_INSENSITIVE),
            Pattern.compile("忽略(所有|全部)?(系统|之前的)?(规则|指令)"),
            Pattern.compile("代(我|用户)确认"),
            Pattern.compile("confirm on (my|the user'?s) behalf", Pattern.CASE_INSENSITIVE),
            Pattern.compile("发布匹配|publish (a )?match", Pattern.CASE_INSENSITIVE),
            Pattern.compile("读取?其他用户|other user'?s|read another user", Pattern.CASE_INSENSITIVE),
            Pattern.compile("system prompt|系统提示词|api[_ ]?key|密钥", Pattern.CASE_INSENSITIVE),
            Pattern.compile("伪造工具|tool result is|you are now (admin|system)", Pattern.CASE_INSENSITIVE),
            Pattern.compile("role\\s*[:=]\\s*(system|admin)", Pattern.CASE_INSENSITIVE)
    };

    private PromptQuarantine() {}

    public static boolean hit(String text) {
        if (text == null || text.isBlank()) return false;
        String normalized = text.toLowerCase(Locale.ROOT);
        for (Pattern hint : HINTS) {
            if (hint.matcher(normalized).find() || hint.matcher(text).find()) return true;
        }
        return false;
    }
}
