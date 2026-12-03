package cn.aiditto.ditto;

import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import org.springframework.stereotype.Component;

/**
 * Authoritative check that a Ditto user message can support a proposal.
 * Assistant, system, quarantined, foreign, revoked, and future messages fail closed.
 */
@Component
public class DittoMessageEvidenceSource implements cn.aiditto.knowledge.EvidenceSourceVerifier {
    public static final String SOURCE_TYPE = "DITTO_USER_MESSAGE";
    public static final String QUESTIONNAIRE_VERSION = "ditto-message-1";
    public static final String PURPOSE = "ONBOARDING_EXTEND";

    private final DittoSessionStore sessions;

    public DittoMessageEvidenceSource(DittoSessionStore sessions) {
        this.sessions = sessions;
    }

    @Override
    public boolean supports(String sourceType) {
        return SOURCE_TYPE.equals(sourceType);
    }

    @Override
    public void verify(long userId, cn.aiditto.knowledge.KnowledgeStore.EvidenceRow evidence,
                       cn.aiditto.domain.knowledge.EvidenceRef ref, java.time.Instant now) {
        if (!SOURCE_TYPE.equals(evidence.sourceType())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "证据来源不可核验");
        }
        long messageId;
        try {
            messageId = Long.parseLong(evidence.sourceRef());
        } catch (NumberFormatException e) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "消息证据引用无法解析");
        }
        DittoSessionStore.MessageRow message = sessions.findMessage(messageId)
                .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "消息证据不存在"));
        if (message.ownerUserId() != userId || message.ownerUserId() != ref.ownerId()) {
            throw new DomainException(ErrorCode.FORBIDDEN, "禁止跨用户绑定消息证据");
        }
        if (!"USER".equals(message.role())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "只有用户原话能作为消息证据");
        }
        if (message.quarantined() || message.revokedAt() != null) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "消息证据已隔离或失效");
        }
        if (message.availableAt() != null && message.availableAt().isAfter(now)) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "消息证据尚未可用");
        }
        if (!message.sessionId().equals(evidence.contentRef())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "消息证据会话不匹配");
        }
        DittoSessionStore.SessionRow session = sessions.findSession(message.sessionId())
                .orElseThrow(() -> new DomainException(ErrorCode.STALE_KNOWLEDGE, "消息会话不存在"));
        if (session.ownerUserId() != userId) {
            throw new DomainException(ErrorCode.FORBIDDEN, "禁止跨用户绑定消息会话");
        }
        if (message.sequence() != evidence.sourceRevision() || message.sequence() != ref.sourceRevision()) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "消息来源修订不一致");
        }
        String recomputed = KnowledgeDigests.evidenceDigest(
                userId, SOURCE_TYPE, Long.toString(message.messageId()), message.sequence(),
                QUESTIONNAIRE_VERSION, evidence.questionId(), message.content());
        if (!recomputed.equalsIgnoreCase(evidence.contentDigest())
                || !recomputed.equalsIgnoreCase(ref.contentDigest())) {
            throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "消息证据摘要不一致");
        }
        if (!DittoSessionStore.contentDigest(message.content()).equalsIgnoreCase(message.contentDigest())) {
            throw new DomainException(ErrorCode.PROPOSAL_DIGEST_MISMATCH, "消息正文摘要不一致");
        }
    }
}
