package cn.aiditto.ditto;

import cn.aiditto.ai.LlmProperties;
import cn.aiditto.ai.LlmRequest;
import cn.aiditto.consent.PurposeConsentService;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.consent.ConsentDataScope;
import cn.aiditto.domain.consent.ConsentDecision;
import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.gateway.ModelGateway;
import cn.aiditto.gateway.ModelGatewayProperties;
import cn.aiditto.gateway.ModelTask;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

/**
 * V5 Message Ditto enters the model path only through this type.
 * Real provider sockets stay closed in R10-M3. The legacy {@code LlmGateway} path is not used here.
 */
@Service
public class DittoChatGateway {
    private final PurposeConsentService consents;
    private final ModelGateway gateway;
    private final ModelGatewayProperties modelProperties;
    private final LlmProperties llmProperties;
    private final DittoProperties dittoProperties;
    private final DittoRuntimeHooks hooks;
    private final JdbcTemplate jdbc;

    public DittoChatGateway(PurposeConsentService consents, ModelGateway gateway,
                            ModelGatewayProperties modelProperties, LlmProperties llmProperties,
                            DittoProperties dittoProperties, DittoRuntimeHooks hooks, JdbcTemplate jdbc) {
        this.consents = consents;
        this.gateway = gateway;
        this.modelProperties = modelProperties;
        this.llmProperties = llmProperties;
        this.dittoProperties = dittoProperties;
        this.hooks = hooks;
        this.jdbc = jdbc;
    }

    public String mode() {
        String configured = dittoProperties.executionMode();
        if ("OFFLINE_STUB".equalsIgnoreCase(configured)) return "OFFLINE_STUB";
        if ("LIVE".equalsIgnoreCase(configured)) return "LIVE";
        return "DETERMINISTIC";
    }

    /** Gates for a paid-shaped or live attempt. Deterministic mode does not call this. */
    public void requireModelConsumption(long userId) {
        ConsentDecision decision = consents.authorizeCurrentConsumption(
                userId, ConsentPurpose.MODEL_PROCESSING,
                List.of(ConsentDataScope.OWN_PROFILE_TEXT.wire(), ConsentDataScope.OWN_QUESTIONNAIRE.wire()),
                "ditto.chat");
        if (!decision.allowed()) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED, "缺少模型处理授权");
        }
        if (!exportGranted(userId)) {
            throw new DomainException(ErrorCode.CONSENT_REQUIRED, "缺少外部模型导出授权");
        }
        if (!modelProperties.allows(ModelTask.DITTO_CHAT)) {
            throw new DomainException(ErrorCode.FORBIDDEN, "任务路由未许可");
        }
    }

    public ConsentDecision currentProcessing(long userId) {
        return consents.authorizeCurrentConsumption(
                userId, ConsentPurpose.MODEL_PROCESSING,
                List.of(ConsentDataScope.OWN_PROFILE_TEXT.wire(), ConsentDataScope.OWN_QUESTIONNAIRE.wire()),
                "ditto.chat");
    }

    public boolean exportGranted(long userId) {
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT model_export_authorization AS granted, model_export_epoch AS epoch
                  FROM relationship_profile_lifecycle WHERE user_id = ?
                """, userId);
        if (rows.isEmpty()) return false;
        return "granted".equals(String.valueOf(rows.get(0).get("granted")));
    }

    public long exportEpoch(long userId) {
        List<Long> rows = jdbc.query("""
                SELECT model_export_epoch FROM relationship_profile_lifecycle WHERE user_id = ?
                """, (rs, n) -> rs.getLong(1), userId);
        return rows.isEmpty() ? 0L : rows.get(0);
    }

    /**
     * Live transmission is refused. Kill switch off never reaches {@link ModelGateway}.
     * A synthetic probe can touch the mock gateway only when explicitly enabled and the provider mode is not live.
     */
    public int probeSyntheticGateway() {
        if (!dittoProperties.isGatewayProbeEnabled()) return 0;
        if (!modelProperties.paidCallsEnabled() || llmProperties.live()) return 0;
        if (!modelProperties.allows(ModelTask.DITTO_CHAT)) return 0;
        hooks.markProviderTransportAttempt();
        gateway.call(ModelTask.DITTO_CHAT, new LlmRequest(
                "ditto.chat:probe", PromptRegistry.VERSION, PromptRegistry.SYSTEM, "PROBE",
                32, 0, true, true));
        return 1;
    }

    public boolean paidCallsEnabled() {
        return modelProperties.paidCallsEnabled();
    }

    public boolean liveTransportBlocked() {
        return !modelProperties.paidCallsEnabled() || llmProperties.live() || !dittoProperties.isGatewayProbeEnabled();
    }
}
