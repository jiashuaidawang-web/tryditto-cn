package cn.aiditto.domain.common;

/** Stable error codes (技术方案 §6.7). The frontend branches on {@link #name()}. */
public enum ErrorCode {
    BAD_REQUEST(400, "请求格式不对"),
    INVALID_PHONE(400, "手机号格式不对"),
    INVALID_CODE_FORMAT(400, "验证码格式不对"),
    INVALID_EMAIL(400, "邮箱格式不对"),
    SSRF_DENIED(400, "不允许的地址"),
    UNAUTHENTICATED(401, "请先登录"),
    AUTH_CODE_WRONG(401, "验证码错误"),
    FORBIDDEN(403, "没有权限"),
    HARD_BAN(403, "该操作被硬性禁止"),
    ONBOARDING_REQUIRED(403, "请先完成入驻问卷"),
    PHOTO_ISSUE(403, "照片需要更换"),
    ACCOUNT_INACTIVE(403, "账号已停用或正在注销"),
    NOT_FOUND(404, "找不到"),
    MATCH_NOT_FOUND(404, "找不到这场匹配"),
    REASON_INDEX(404, "没有这条理由"),
    FIELD_LOCKED(409, "这一项不能再修改"),
    PHOTO_LIMIT(409, "最多 6 张照片"),
    PHOTO_MIN(409, "至少保留 2 张照片"),
    BLOCK_LIMIT(409, "屏蔽名单最多 20 条"),
    EMAIL_NOT_VERIFIED(409, "邮箱还没验证"),
    MATCH_STATE(409, "现在不能做这个操作"),
    CHECKIN_WINDOW(409, "现在还不能签到"),
    FEEDBACK_EXISTS(409, "反馈已经提交过了"),
    RUN_IN_PROGRESS(409, "这一池还有没跑完的批次"),
    UPLOAD_STATE(409, "上传地址已失效"),
    IDEMPOTENCY_CONFLICT(409, "幂等键已用于不同请求"),
    CONFIG_VERSION_CONFLICT(409, "配置版本冲突"),
    STALE_KNOWLEDGE(409, "知识修订已过期，请重新加载"),
    PROPOSAL_DIGEST_MISMATCH(409, "提案摘要与服务端不一致"),
    EVIDENCE_CONTENT_CONFLICT(409, "同证据 ID 内容冲突"),
    MATCH_CONSENT_USE_LEGACY(409, "匹配授权请使用既有接口"),
    CONSENT_POLICY_MISMATCH(409, "授权政策版本或声明摘要不匹配"),
    PHOTO_TOO_LARGE(413, "照片太大"),
    PHOTO_TYPE(415, "不支持的图片格式"),
    VALIDATION(422, "填写的内容不对"),
    ONBOARDING_INCOMPLETE(422, "入驻问卷还没填完"),
    UNDER_AGE(422, "年满 18 周岁才能加入"),
    BLOCK_NEEDS_CONTACT(422, "至少填一个邮箱或手机号"),
    SLOTS_EMPTY(422, "至少选一个时段"),
    SLOT_UNKNOWN(422, "没有这个时段"),
    REASON_UNKNOWN(422, "不认识这个拒绝理由"),
    CATEGORY_UNKNOWN(422, "不认识这个举报类型"),
    CONSENT_REQUIRED(403, "该用途未授予授权"),
    CONSENT_PURPOSE_MISMATCH(403, "授权用途不匹配"),
    TRAINING_NOT_AUTHORIZED(403, "缺少全局训练授权"),
    SESSION_CLOSED(409, "会话已停止"),
    BUDGET_EXCEEDED(429, "模型预算已用尽"),
    SMS_TOO_FREQUENT(429, "发送太频繁"),
    EMAIL_TOO_FREQUENT(429, "发送太频繁"),
    AUTH_CODE_LOCKED(429, "错误次数太多，请稍后再试"),
    ADMIN_LOCKED(429, "管理员账号已锁定，请稍后再试"),
    RATE_LIMITED(429, "请求太频繁"),
    NOT_IMPLEMENTED(501, "尚未实现"),
    INTERNAL(500, "服务器开小差了"),
    SMS_UNAVAILABLE(503, "短信服务未开通");

    private final int status;
    private final String title;

    ErrorCode(int status, String title) {
        this.status = status;
        this.title = title;
    }

    public int status() {
        return status;
    }

    public String title() {
        return title;
    }
}
