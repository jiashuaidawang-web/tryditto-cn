package cn.aiditto.domain.ditto;

import java.util.List;
import java.util.Locale;
import java.util.Optional;

/**
 * Versioned development catalog for the first ONBOARDING_EXTEND slice.
 * Option identity is exact. This is not a claim that the order is optimal,
 * and it is not a production budget or questioning policy.
 */
public final class ClarificationCatalog {
    public static final String VERSION = "ditto-clarify-dev-1";

    public record Option(String id, String zh, String en) {}

    public record Target(String questionId, int priority, boolean multi, String promptZh, List<Option> options) {}

    private static final List<Target> TARGETS = List.of(
            target("relationshipLooking", 10, true, "你在找什么样的关系？请选择一个选项编号。",
                    opt("lifePartner", "人生伴侣", "Life partner"),
                    opt("serious", "认真谈恋爱", "Serious relationship"),
                    opt("casual", "轻松约会", "Casual dates"),
                    opt("friends", "交新朋友", "New friends"),
                    opt("notSure", "还没想好", "Not sure yet")),
            target("matchingStyle", 20, false, "你希望见一面现在怎么帮你匹配？请选择一个选项编号。",
                    opt("faster", "多约几次，快一点", "More dates, faster"),
                    opt("steady", "稳稳的节奏", "A steady mix"),
                    opt("fewer", "少而精", "Fewer, better matches"),
                    opt("theOne", "等那个对的人", "Wait for the one")),
            target("firstDateBudget", 30, false, "第一次约会的人均预算大概是？请选择一个选项编号。",
                    opt("under20", "100 元以内", "under $20"),
                    opt("20to50", "100–200 元", "$20–50"),
                    opt("50to100", "200–400 元", "$50–100"),
                    opt("100plus", "400 元以上", "$100+"),
                    opt("noPref", "都可以", "no preference")),
            target("educationLevel", 40, false, "你的最高学历是？请选择一个选项编号。",
                    opt("highSchool", "高中及以下", "high school"),
                    opt("college", "本科 / 大专", "college degree"),
                    opt("graduate", "硕士及以上", "graduate degree"),
                    opt("preferNot", "不想说", "prefer not to say")),
            target("schoolYear", 50, false, "这学期你读几年级？请选择一个选项编号。",
                    opt("freshman", "大一", "Freshman"),
                    opt("sophomore", "大二", "Sophomore"),
                    opt("junior", "大三", "Junior"),
                    opt("senior", "大四", "Senior"),
                    opt("master", "硕士", "Master"),
                    opt("phd", "博士", "PhD"),
                    opt("other", "其他", "Other")));

    private ClarificationCatalog() {}

    public static List<Target> targets() {
        return TARGETS;
    }

    public static Optional<Target> find(String questionId) {
        return TARGETS.stream().filter(t -> t.questionId().equals(questionId)).findFirst();
    }

    /** Exact option id or exact label. Substring and keyword guesses return empty. */
    public static Optional<Option> exactOption(Target target, String text) {
        if (target == null || text == null) return Optional.empty();
        String trimmed = text.trim();
        String folded = trimmed.toLowerCase(Locale.ROOT);
        for (Option option : target.options()) {
            if (option.id().equals(trimmed)
                    || option.id().equalsIgnoreCase(trimmed)
                    || option.zh().equals(trimmed)
                    || option.en().equalsIgnoreCase(folded)) {
                return Optional.of(option);
            }
        }
        return Optional.empty();
    }

    public static boolean skip(String text) {
        if (text == null) return false;
        String t = text.trim().toLowerCase(Locale.ROOT);
        return t.equals("跳过") || t.equals("不想回答") || t.equals("skip");
    }

    public static boolean explicitWithhold(String text) {
        if (text == null) return false;
        String t = text.trim().toLowerCase(Locale.ROOT);
        return t.equals("暂不披露") || t.equals("撤回") || t.equals("prefer_not_to_say") || t.equals("withheld");
    }

    private static Target target(String id, int priority, boolean multi, String prompt, Option... options) {
        return new Target(id, priority, multi, prompt, List.of(options));
    }

    private static Option opt(String id, String zh, String en) {
        return new Option(id, zh, en);
    }
}
