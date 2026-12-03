package cn.aiditto.ditto;

import cn.aiditto.account.UserLock;
import cn.aiditto.admin.config.ExecutionConfigResolver;
import cn.aiditto.admin.config.ResolvedExecutionConfig;
import cn.aiditto.admin.config.RuntimeConfigResolver;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.ditto.ClarificationCatalog;
import cn.aiditto.domain.ditto.DittoOutputContract;
import cn.aiditto.domain.ditto.DittoToolPolicy;
import cn.aiditto.domain.ditto.LogicalTaskIdentity;
import cn.aiditto.domain.ditto.PromptQuarantine;
import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.domain.knowledge.OnboardingClaimMapping;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import cn.aiditto.knowledge.KnowledgeRevisionService;
import cn.aiditto.knowledge.KnowledgeStore;
import cn.aiditto.knowledge.MessageProposalService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.Clock;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

/**
 * Bounded Message Ditto workflow. Model output never confirms knowledge or publishes a match.
 * The model call, when a stub is explicitly enabled, runs outside the database transaction.
 */
@Service
public class DittoConversationFlow {
    static final String OPEN = "OPEN_DITTO_SESSION";
    static final String POST = "POST_DITTO_MESSAGE";
    static final String STOP = "STOP_DITTO_SESSION";
    static final String PURPOSE = "ONBOARDING_EXTEND";

    private final DittoSessionStore sessions;
    private final KnowledgeStore knowledge;
    private final MessageProposalService proposals;
    private final KnowledgeRevisionService revisions;
    private final BudgetLedger budget;
    private final DittoChatGateway gateway;
    private final DittoProperties properties;
    private final RuntimeConfigResolver runtimeConfig;
    private final ExecutionConfigResolver executionConfig;
    private final DittoRuntimeHooks hooks;
    private final UserLock userLock;
    private final TransactionTemplate tx;
    private final Clock clock;

    public DittoConversationFlow(DittoSessionStore sessions, KnowledgeStore knowledge,
                                 MessageProposalService proposals, KnowledgeRevisionService revisions,
                                 BudgetLedger budget, DittoChatGateway gateway, DittoProperties properties,
                                 RuntimeConfigResolver runtimeConfig, ExecutionConfigResolver executionConfig,
                                 DittoRuntimeHooks hooks, UserLock userLock,
                                 PlatformTransactionManager manager, Clock clock) {
        this.sessions = sessions;
        this.knowledge = knowledge;
        this.proposals = proposals;
        this.revisions = revisions;
        this.budget = budget;
        this.gateway = gateway;
        this.properties = properties;
        this.runtimeConfig = runtimeConfig;
        this.executionConfig = executionConfig;
        this.hooks = hooks;
        this.userLock = userLock;
        this.tx = new TransactionTemplate(manager);
        this.clock = clock;
    }

    public Map<String, Object> open(long userId, String purpose, String idempotencyKey) {
        requireKey(idempotencyKey);
        if (!PURPOSE.equals(purpose)) {
            throw DomainException.invalid("purpose", "首期只开放 ONBOARDING_EXTEND");
        }
        if (!runtimeConfig.newSessionsAllowed()) {
            throw new DomainException(ErrorCode.FORBIDDEN, "新会话已关闭");
        }
        String digest = KnowledgeDigests.sha256Hex(OPEN + "\n" + purpose);
        return tx.execute(status -> {
            lock(userId);
            var existing = sessions.findIdempotency(userId, OPEN, idempotencyKey);
            if (existing.isPresent()) {
                if (!existing.get().requestDigest().equalsIgnoreCase(digest)) {
                    throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
                }
                return Json.readMap(existing.get().responseJson());
            }
            Instant now = now();
            String sessionId = "ds_" + Long.toUnsignedString(
                    KnowledgeDigests.stableId(Long.toString(userId), "DITTO_SESSION", idempotencyKey), 16);
            String budgetKey = budgetKey(userId);
            Optional<ClarificationCatalog.Target> target = selectTarget(userId);
            String reply = opening(target.orElse(null));
            int maxTurns = runtimeConfig.maxTurns();
            sessions.insertSession(new DittoSessionStore.SessionRow(
                    sessionId, userId, PURPOSE, "OPEN", 1, now, now, null,
                    now.plus(properties.sessionTtlHours(), ChronoUnit.HOURS),
                    0, maxTurns, budgetKey, 0, target.map(ClarificationCatalog.Target::questionId).orElse(null)));
            // Do not freeze execution config at open. The first model turn captures the route
            // snapshot so tests and operators can still flip OFFLINE_STUB before the first message.
            long messageId = KnowledgeDigests.stableId(sessionId, "opening");
            sessions.insertMessage(assistant(messageId, sessionId, userId, 1, reply, "DETERMINISTIC", now));
            Map<String, Object> body = sessionBody(sessions.findSession(sessionId).orElseThrow(), false);
            body.put("reply", reply);
            body.put("notModelUnderstanding", true);
            body.put("executionMode", "DETERMINISTIC");
            body.put("clarificationTarget", target.map(ClarificationCatalog.Target::questionId).orElse(null));
            sessions.saveIdempotency(userId, OPEN, idempotencyKey, digest, Json.write(body), now);
            hooks.markDeterministic();
            return body;
        });
    }

    public Map<String, Object> get(long userId, String sessionId) {
        DittoSessionStore.SessionRow session = requireOwn(userId, sessionId);
        return sessionBody(session, true);
    }

    public Map<String, Object> latest(long userId) {
        return sessions.latestSession(userId, PURPOSE)
                .map(row -> {
                    Map<String, Object> body = new LinkedHashMap<>();
                    body.put("items", List.of(sessionBody(row, true)));
                    body.put("nextCursor", null);
                    return body;
                })
                .orElseGet(() -> {
                    Map<String, Object> body = new LinkedHashMap<>();
                    body.put("items", List.of());
                    body.put("nextCursor", null);
                    return body;
                });
    }

    public Map<String, Object> stop(long userId, String sessionId, String idempotencyKey) {
        requireKey(idempotencyKey);
        String digest = KnowledgeDigests.sha256Hex(STOP + "\n" + sessionId);
        return tx.execute(status -> {
            lock(userId);
            var existing = sessions.findIdempotency(userId, STOP, idempotencyKey);
            if (existing.isPresent()) {
                if (!existing.get().requestDigest().equalsIgnoreCase(digest)) {
                    throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
                }
                return Json.readMap(existing.get().responseJson());
            }
            DittoSessionStore.SessionRow session = requireOwn(userId, sessionId);
            Instant now = now();
            if (!"STOPPED".equals(session.state())) {
                sessions.updateSession(sessionId, "STOPPED", session.sessionVersion() + 1, now, now,
                        session.turnCount(), session.currentTarget());
            }
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("sessionId", sessionId);
            body.put("state", "STOPPED");
            sessions.saveIdempotency(userId, STOP, idempotencyKey, digest, Json.write(body), now);
            return body;
        });
    }

    public Map<String, Object> postMessage(long userId, String sessionId, String text, String clientMessageId,
                                           String idempotencyKey) {
        requireKey(idempotencyKey);
        requireKey(clientMessageId);
        String body = normalize(text);
        boolean quarantined = PromptQuarantine.hit(body);
        String digest = KnowledgeDigests.sha256Hex(POST + "\n" + sessionId + "\n" + clientMessageId + "\n" + body);
        Ticket ticket = tx.execute(status -> reserve(userId, sessionId, body, clientMessageId, idempotencyKey, digest, quarantined));
        if (ticket.replay() != null) return ticket.replay();
        try {
            Execution execution = execute(ticket, body);
            Map<String, Object> committed = tx.execute(status -> commit(ticket, execution, idempotencyKey, digest));
            if (Boolean.TRUE.equals(committed.get("unauthorized"))) {
                throw new DomainException(ErrorCode.CONSENT_REQUIRED, "授权已变化，未提交模型结果");
            }
            return committed;
        } catch (DomainException e) {
            tx.execute(status -> {
                failClaimInTx(ticket.session().ownerUserId(), ticket.turn().turnId(), ticket.turn().runId(),
                        ticket.turn().sessionVersion(), e.code().name());
                return null;
            });
            throw e;
        } catch (RuntimeException e) {
            tx.execute(status -> {
                failClaimInTx(ticket.session().ownerUserId(), ticket.turn().turnId(), ticket.turn().runId(),
                        ticket.turn().sessionVersion(), "FAILED_RECOVERABLE");
                return null;
            });
            throw e;
        }
    }

    private Ticket reserve(long userId, String sessionId, String text, String clientMessageId, String idempotencyKey,
                           String digest, boolean quarantined) {
        lock(userId);
        var existing = sessions.findIdempotency(userId, POST, idempotencyKey);
        if (existing.isPresent()) {
            if (!existing.get().requestDigest().equalsIgnoreCase(digest)) {
                throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
            }
            return Ticket.replay(Json.readMap(existing.get().responseJson()));
        }
        DittoSessionStore.SessionRow session = requireOwn(userId, sessionId);
        Instant now = now();
        if (session.expiresAt().isBefore(now) && "OPEN".equals(session.state())) {
            sessions.updateSession(sessionId, "COMPLETED", session.sessionVersion() + 1, now, session.stoppedAt(),
                    session.turnCount(), session.currentTarget());
            throw new DomainException(ErrorCode.SESSION_CLOSED, "会话已过期");
        }
        var byClient = sessions.findByClientId(sessionId, clientMessageId);
        if (byClient.isPresent()) {
            if (!byClient.get().contentDigest().equalsIgnoreCase(DittoSessionStore.contentDigest(text))) {
                throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT, "同 clientMessageId 正文冲突");
            }
            var turn = sessions.findTurnByMessageForUpdate(sessionId, byClient.get().messageId());
            if (turn.isPresent()) {
                return resumeOrReject(session, byClient.get(), turn.get(), digest, now);
            }
        }
        if (!"OPEN".equals(session.state())) {
            throw closed(session.state());
        }
        if (session.turnCount() >= session.maxTurns()) {
            sessions.updateSession(sessionId, "COMPLETED", session.sessionVersion() + 1, now, session.stoppedAt(),
                    session.turnCount(), session.currentTarget());
            throw new DomainException(ErrorCode.SESSION_CLOSED, "回合已达开发测试上限");
        }
        int sequence = sessions.nextSequence(sessionId);
        long messageId = KnowledgeDigests.stableId(sessionId, clientMessageId);
        var conflict = sessions.findMessage(messageId);
        if (conflict.isPresent() && !conflict.get().contentDigest().equalsIgnoreCase(DittoSessionStore.contentDigest(text))) {
            throw new DomainException(ErrorCode.EVIDENCE_CONTENT_CONFLICT, "同消息 ID 正文冲突");
        }
        if (conflict.isEmpty()) {
            sessions.insertMessage(new DittoSessionStore.MessageRow(
                    messageId, sessionId, userId, "USER", clientMessageId, sequence, text,
                    DittoSessionStore.contentDigest(text), "USER_MESSAGE", now, now, now,
                    DittoSessionStore.provenance("AUTH_USER", null), quarantined, null, null));
        }
        DittoSessionStore.MessageRow message = sessions.findMessage(messageId).orElseThrow();
        int version = session.sessionVersion() + 1;
        sessions.updateSession(sessionId, "PROCESSING", version, now, null, session.turnCount(), session.currentTarget());
        long turnId = KnowledgeDigests.stableId(sessionId, clientMessageId, "turn");
        String runId = newRunId();
        ClarificationCatalog.Target target = ClarificationCatalog.find(session.currentTarget()).orElse(null);
        BuiltContext context = quarantined
                ? new BuiltContext("[]", KnowledgeDigests.sha256Hex("[]"))
                : buildContext(session, message, turnId, target);
        // First turn freezes published route identity onto the session. Later turns reuse those
        // versions but rebind executionMode to the current process preference (never LIVE).
        // Retries reuse the turn row itself and never re-resolve the live route.
        var prior = sessions.findSessionFrozenConfig(sessionId);
        ResolvedExecutionConfig versions = prior
                .map(frozen -> executionConfig.resolveFrozen(frozen.configDigest(), frozen.executionConfigJson()))
                .orElseGet(() -> executionConfig.resolveForNewTask(LogicalTaskIdentity.TASK_TYPE));
        ResolvedExecutionConfig cfg = executionConfig.rebindMode(versions);
        if (prior.isEmpty()) {
            sessions.freezeSessionConfig(sessionId, versions.json(), versions.configDigest());
        }
        String logical = logicalTaskKey(userId, message.contentDigest(), context, session, target, cfg);
        String modelVersion = "OFFLINE_STUB".equals(cfg.executionMode()) ? cfg.modelVersion() : null;
        DittoSessionStore.TurnRow turn = new DittoSessionStore.TurnRow(
                turnId, sessionId, userId, messageId, version, logical, runId, cfg.executionMode(),
                context.digest(), context.json(), cfg.promptVersion(), modelVersion,
                "RUNNING", now, null, null, null, "[]", null, null, "[]",
                cfg.json(), cfg.configDigest());
        sessions.insertTurn(turn);
        return new Ticket(null, sessions.findSession(sessionId).orElseThrow(), message, turn, digest);
    }

    private Ticket resumeOrReject(DittoSessionStore.SessionRow session, DittoSessionStore.MessageRow message,
                                  DittoSessionStore.TurnRow turn, String digest, Instant now) {
        if ("COMMITTED".equals(turn.state()) || "REJECTED_STALE".equals(turn.state())) {
            return Ticket.replay(responseFromTurn(session, message, turn));
        }
        if ("RUNNING".equals(turn.state())) {
            throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "同一条消息正在处理");
        }
        if (!"FAILED_RECOVERABLE".equals(turn.state())) {
            throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "同一条消息不能重复执行");
        }
        if ("STOPPED".equals(session.state()) || "COMPLETED".equals(session.state())) {
            throw closed(session.state());
        }
        if ("BUDGET_EXHAUSTED".equals(session.state())) {
            throw new DomainException(ErrorCode.BUDGET_EXCEEDED, "预算已用尽");
        }
        // One session may have only one RUNNING turn. PROCESSING means another executor owns the session.
        if ("PROCESSING".equals(session.state()) || sessions.countRunningTurns(session.sessionId()) > 0) {
            throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "会话上还有执行中的回合");
        }
        if (!"OPEN".equals(session.state())) {
            throw closed(session.state());
        }
        ClarificationCatalog.Target target = ClarificationCatalog.find(session.currentTarget()).orElse(null);
        BuiltContext current = message.quarantined()
                ? new BuiltContext("[]", KnowledgeDigests.sha256Hex("[]"))
                : buildContext(session, message, turn.turnId(), target);
        // Retry keeps the turn's frozen config. Do not resolve the current route again.
        ResolvedExecutionConfig frozen = executionConfig.resolveFrozen(turn.configDigest(), turn.executionConfigJson());
        String currentLogical = logicalTaskKey(
                session.ownerUserId(), message.contentDigest(), current, session, target, frozen);
        // Same logical task retry reuses the frozen context. Context change is not silent retry.
        if (!turn.logicalTaskKey().equalsIgnoreCase(currentLogical)
                || !turn.contextDigest().equalsIgnoreCase(current.digest())) {
            throw new DomainException(ErrorCode.STALE_KNOWLEDGE, "上下文已变化，请发送新消息");
        }
        int version = session.sessionVersion() + 1;
        sessions.updateSession(session.sessionId(), "PROCESSING", version, now, null,
                session.turnCount(), session.currentTarget());
        String runId = newRunId();
        if (!sessions.reclaimFailedTurn(turn.turnId(), version, runId, turn.logicalTaskKey(),
                turn.contextDigest(), turn.contextJson(), now)) {
            DittoSessionStore.TurnRow latest = sessions.findTurn(turn.turnId()).orElseThrow();
            if ("COMMITTED".equals(latest.state()) || "REJECTED_STALE".equals(latest.state())) {
                return Ticket.replay(responseFromTurn(sessions.findSession(session.sessionId()).orElse(session),
                        message, latest));
            }
            throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "同一条消息正在处理");
        }
        DittoSessionStore.TurnRow claimed = sessions.findTurn(turn.turnId()).orElseThrow();
        return new Ticket(null, sessions.findSession(session.sessionId()).orElseThrow(), message, claimed, digest);
    }

    private Execution execute(Ticket ticket, String text) {
        DittoSessionStore.MessageRow message = ticket.message();
        ClarificationCatalog.Target target = ClarificationCatalog.find(
                ticket.session().currentTarget()).orElse(null);
        BuiltContext context = storedOrBuildContext(ticket, target);
        if (message.quarantined()) {
            hooks.markDeterministic();
            return Execution.deterministic(
                    fixedQuarantine(), PromptQuarantine.AUDIT_CODE, null, null, context.json(), context.digest());
        }
        // Frozen config is the route snapshot. PromptRegistry.SYSTEM and DittoToolPolicy stay the hard floor.
        ResolvedExecutionConfig frozen = executionConfig.resolveFrozen(
                ticket.turn().configDigest(), ticket.turn().executionConfigJson());
        String mode = frozen.executionMode();
        String reason = null;
        if ("LIVE".equals(gateway.mode())) {
            reason = gateway.paidCallsEnabled() ? "DECLARED_NOT_EXECUTED" : "KILL_SWITCH";
            mode = "DETERMINISTIC";
        } else if ("LIVE".equals(mode)) {
            mode = "DETERMINISTIC";
        }
        if ("OFFLINE_STUB".equals(mode)) {
            gateway.requireModelConsumption(ticket.session().ownerUserId());
            long epoch = gateway.exportEpoch(ticket.session().ownerUserId());
            BudgetLedger.Reservation reservation = reserveBudget(ticket, context, frozen);
            if (!sessions.bindReservationIfClaimed(
                    ticket.turn().turnId(), ticket.turn().runId(), reservation.reservationId())) {
                throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "回合声明已失效，不能绑定预算");
            }
            if (!reservation.reused() || "RESERVED".equals(reservation.state())) {
                budget.markDispatched(reservation.reservationId(), now());
            }
            hooks.checkpoint();
            hooks.markStub();
            return stubExecution(ticket, text, target, context, reservation, epoch);
        }
        hooks.markDeterministic();
        return r0(ticket, text, target, context, reason);
    }

    private Execution r0(Ticket ticket, String text, ClarificationCatalog.Target target, BuiltContext context, String reason) {
        if (target == null) {
            return Execution.deterministic("这不是模型理解。当前没有还需要澄清的问卷项。", null, null, null,
                    context.json(), context.digest()).withReason(reason);
        }
        if (ClarificationCatalog.explicitWithhold(text)) {
            return Execution.deterministic("这不是模型理解。已停止追问这一项。", null, target.questionId(), "WITHHOLD",
                    context.json(), context.digest());
        }
        if (ClarificationCatalog.skip(text)) {
            return Execution.deterministic("这不是模型理解。这一项先跳过。", null, target.questionId(), "SKIP",
                    context.json(), context.digest());
        }
        Optional<ClarificationCatalog.Option> option = ClarificationCatalog.exactOption(target, text);
        if (option.isEmpty()) {
            return Execution.deterministic(
                    "这不是模型理解。我还不能把这句话对应到一个明确选项。请回复选项编号，或回复“跳过”。",
                    null, null, null, context.json(), context.digest()).withReason(reason);
        }
        Object value = target.multi() ? List.of(option.get().id()) : option.get().id();
        return Execution.deterministic(
                "这不是模型理解。Ditto 想进一步确认你的想法。确认之前，不会写入可信资料。",
                null, target.questionId(), value, context.json(), context.digest()).withReason(reason);
    }

    private Execution stubExecution(Ticket ticket, String text, ClarificationCatalog.Target target,
                                    BuiltContext context, BudgetLedger.Reservation reservation, long exportEpoch) {
        String raw = hooks.consumeStubRawJson();
        DittoOutputContract.Parsed parsed;
        if (raw == null) {
            Optional<ClarificationCatalog.Option> option = target == null
                    ? Optional.empty() : ClarificationCatalog.exactOption(target, text);
            if (option.isEmpty()) {
                parsed = DittoOutputContract.parse(DittoOutputContract.fixture(
                        "离线测试没有对应到明确选项。这不是真实模型理解。",
                        target == null ? "" : target.questionId(), "", List.of(), List.of()));
            } else {
                OnboardingClaimMapping.MappingSpec spec = OnboardingClaimMapping.spec(target.questionId()).orElseThrow();
                Object value = target.multi() ? List.of(option.get().id()) : option.get().id();
                parsed = DittoOutputContract.parse(DittoOutputContract.fixture(
                        "离线测试回复。这不是真实模型理解。Ditto 想进一步确认你的想法。",
                        target.questionId(), target.promptZh(),
                        List.of(new DittoOutputContract.Draft(
                                spec.dimension().name(), spec.canonicalPredicate(), value, "KNOWN",
                                spec.ownerScope().name(), spec.targetScope(), "OBSERVED",
                                List.of(Long.toString(ticket.message().messageId())), null)),
                        List.of()));
            }
        } else {
            parsed = DittoOutputContract.parse(Json.readMap(raw));
        }
        List<Map<String, Object>> tools = runTools(ticket, parsed);
        if (!parsed.schemaValid()) {
            return Execution.stub(reservation.reservationId(), exportEpoch,
                    "暂时不能继续这段模型回复。这不是模型理解，也没有写入新的资料。",
                    "STRUCTURED_OUTPUT_INVALID", null, null, context, tools);
        }
        Object accepted = acceptDraft(ticket, text, target, parsed);
        String reply = "OFFLINE_STUB".equals("OFFLINE_STUB")
                ? "离线测试回复，不是真实模型理解。" + parsed.reply()
                : parsed.reply();
        return Execution.stub(reservation.reservationId(), exportEpoch, reply, null,
                target == null ? null : target.questionId(), accepted, context, tools);
    }

    private Object acceptDraft(Ticket ticket, String text, ClarificationCatalog.Target target,
                               DittoOutputContract.Parsed parsed) {
        if (target == null) return null;
        Optional<ClarificationCatalog.Option> option = ClarificationCatalog.exactOption(target, text);
        if (option.isEmpty() || parsed.proposalDrafts().isEmpty()) return null;
        OnboardingClaimMapping.MappingSpec spec = OnboardingClaimMapping.spec(target.questionId()).orElse(null);
        if (spec == null) return null;
        String messageId = Long.toString(ticket.message().messageId());
        for (DittoOutputContract.Draft draft : parsed.proposalDrafts()) {
            if (!spec.canonicalPredicate().equals(draft.canonicalPredicate())) return null;
            if (!spec.dimension().name().equals(draft.dimension())) return null;
            if (!"OBSERVED".equals(draft.epistemicState()) && !"INFERRED".equals(draft.epistemicState())) return null;
            if (!"KNOWN".equals(draft.valueStatus()) && !"NO_PREFERENCE".equals(draft.valueStatus())) return null;
            if (!option.get().id().equals(String.valueOf(draft.value()))
                    && !Json.write(List.of(option.get().id())).equals(Json.write(draft.value()))) {
                return null;
            }
            if (!draft.evidenceMessageRefs().equals(List.of(messageId))) return null;
        }
        if ("noPref".equals(option.get().id())) return "no_preference";
        return target.multi() ? List.of(option.get().id()) : option.get().id();
    }

    private List<Map<String, Object>> runTools(Ticket ticket, DittoOutputContract.Parsed parsed) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (!parsed.schemaValid()) return out;
        int used = 0;
        for (DittoOutputContract.ToolRequest request : parsed.toolRequests()) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("name", request.name());
            if (used >= runtimeConfig.maxToolCalls()) {
                row.put("outcome", "REJECTED");
                row.put("reason", "TOOL_LIMIT");
                out.add(row);
                continue;
            }
            used++;
            DittoToolPolicy.Decision decision = DittoToolPolicy.decide(
                    request.name(), request.arguments(), ticket.session().ownerUserId());
            if (!decision.allowed()) {
                row.put("outcome", "REJECTED");
                row.put("reason", decision.reasonCode());
                out.add(row);
                continue;
            }
            row.put("outcome", "ALLOWED");
            row.put("reason", "ALLOWED");
            if ("read_own_knowledge".equals(request.name())) {
                row.put("confirmedCount", knowledge.listTrustedActive(ticket.session().ownerUserId()).size());
            } else if ("read_own_session".equals(request.name())) {
                row.put("state", ticket.session().state());
            } else if ("read_own_proposals".equals(request.name())) {
                row.put("pendingCount", knowledge.listProposals(ticket.session().ownerUserId(), "PENDING").size());
            }
            out.add(row);
        }
        return out;
    }

    private Map<String, Object> commit(Ticket ticket, Execution execution, String idempotencyKey, String digest) {
        lock(ticket.session().ownerUserId());
        DittoSessionStore.TurnRow current = sessions.findTurnForUpdate(ticket.turn().turnId()).orElseThrow();
        DittoSessionStore.SessionRow session = sessions.findSession(ticket.session().sessionId()).orElseThrow();
        Instant now = now();
        if ("COMMITTED".equals(current.state()) || "REJECTED_STALE".equals(current.state())) {
            Map<String, Object> existing = sessions.findIdempotency(session.ownerUserId(), POST, idempotencyKey)
                    .map(row -> Json.readMap(row.responseJson()))
                    .orElseGet(() -> responseFromTurn(session, ticket.message(), current));
            return existing;
        }
        if (!"RUNNING".equals(current.state()) || !ticket.turn().runId().equals(current.runId())) {
            throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "回合声明已失效，不能提交");
        }
        boolean stopped = "STOPPED".equals(session.state()) || session.sessionVersion() != current.sessionVersion();
        boolean unauthorized = false;
        if (execution.modelPath()) {
            var consent = gateway.currentProcessing(session.ownerUserId());
            unauthorized = !consent.allowed()
                    || !gateway.exportGranted(session.ownerUserId())
                    || gateway.exportEpoch(session.ownerUserId()) != execution.exportEpoch();
        }
        if (execution.reservationId() != null) {
            BudgetLedger.Reservation reservation = budget.get(execution.reservationId());
            if (!reservation.reused() || !"SETTLED".equals(reservation.state())) {
                if (stopped || unauthorized) {
                    if ("DISPATCHED".equals(freshState(reservation.reservationId()))
                            || "RESERVED".equals(freshState(reservation.reservationId()))) {
                        budget.settle(reservation.reservationId(), 20, 20,
                                stopped ? "STOPPED_AFTER_DISPATCH" : "UNAUTHORIZED_AFTER_DISPATCH", now);
                    }
                } else if ("STRUCTURED_OUTPUT_INVALID".equals(execution.failureCode())) {
                    budget.settle(reservation.reservationId(), 20, 0, "STRUCTURED_OUTPUT_INVALID", now);
                } else {
                    budget.settle(reservation.reservationId(), 20, 20, "STUB_OK", now);
                }
            }
        }
        if (stopped || unauthorized) {
            DittoSessionStore.TurnRow rejected = copyTurn(current, "REJECTED_STALE", now,
                    stopped ? "STOPPED" : "CONSENT_REVOKED", null, List.of(), execution, "[]");
            if (!sessions.finishTurnIfClaimed(rejected, ticket.turn().runId())) {
                throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "迟到结果未能提交");
            }
            if (!stopped && "PROCESSING".equals(session.state())) {
                sessions.updateSession(session.sessionId(), "OPEN", session.sessionVersion(), now, null,
                        session.turnCount(), session.currentTarget());
            }
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("sessionId", session.sessionId());
            body.put("state", stopped ? "STOPPED" : "OPEN");
            body.put("turnId", ticket.turn().turnId());
            body.put("proposals", List.of());
            body.put("toolCalls", List.of());
            body.put("lateRejected", true);
            body.put("notModelUnderstanding", true);
            body.put("executionMode", execution.mode());
            if (unauthorized) body.put("unauthorized", true);
            sessions.saveIdempotency(session.ownerUserId(), POST, idempotencyKey, digest, Json.write(body), now);
            return body;
        }
        String question = execution.questionId();
        Object mapped = execution.mappedValue();
        List<Long> proposalIds = new ArrayList<>();
        String nextTarget = session.currentTarget();
        String reply = execution.reply();
        if ("WITHHOLD".equals(mapped)) {
            sessions.skip(session.ownerUserId(), question, "WITHHELD", now);
            if (knowledge.findActiveClaimByQuestion(session.ownerUserId(), question).isPresent()) {
                revisions.revise(session.ownerUserId(), question, "prefer_not_to_say", idempotencyKey, null);
            }
            nextTarget = selectTarget(session.ownerUserId()).map(ClarificationCatalog.Target::questionId).orElse(null);
            reply = "这不是模型理解。已按你的明确撤回处理这一项，旧的可信资料不会继续被当成当前事实。";
        } else if ("SKIP".equals(mapped)) {
            sessions.skip(session.ownerUserId(), question, "SKIPPED", now);
            nextTarget = selectTarget(session.ownerUserId()).map(ClarificationCatalog.Target::questionId).orElse(null);
            reply = reply + nextQuestion(nextTarget);
        } else if (mapped != null && question != null) {
            proposals.createUnconfirmed(session.ownerUserId(), session.sessionId(), ticket.message().messageId(),
                    ticket.message().sequence(), ticket.message().content(), question, mapped, now)
                    .ifPresent(proposalIds::add);
        }
        long replyId = KnowledgeDigests.stableId(Long.toString(ticket.turn().turnId()), "assistant");
        if (sessions.findMessage(replyId).isEmpty()) {
            int sequence = sessions.nextSequence(session.sessionId());
            sessions.insertMessage(assistant(replyId, session.sessionId(), session.ownerUserId(), sequence, reply,
                    execution.mode(), now));
        }
        for (Map<String, Object> tool : execution.toolCalls()) {
            sessions.auditTool(KnowledgeDigests.stableId(Long.toString(ticket.turn().turnId()), String.valueOf(tool.get("name")),
                            String.valueOf(tool.get("reason"))),
                    ticket.turn().turnId(), session.ownerUserId(), String.valueOf(tool.get("name")),
                    String.valueOf(tool.get("outcome")), String.valueOf(tool.get("reason")), now);
        }
        DittoSessionStore.TurnRow committed = copyTurn(current, "COMMITTED", now, execution.failureCode(),
                replyId, proposalIds, execution, Json.write(execution.toolCalls()));
        if (!sessions.finishTurnIfClaimed(committed, ticket.turn().runId())) {
            throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "回合已被其他执行提交");
        }
        int turns = session.turnCount() + 1;
        String state = turns >= session.maxTurns() || nextTarget == null && mapped != null ? "COMPLETED" : "OPEN";
        if (nextTarget == null && "SKIP".equals(mapped)) state = "COMPLETED";
        sessions.updateSession(session.sessionId(), state, session.sessionVersion(), now, null, turns, nextTarget);
        if (hooks.consumeFailCommit()) {
            throw new IllegalStateException("forced commit failure");
        }
        Map<String, Object> body = response(sessions.findSession(session.sessionId()).orElseThrow(), committed, reply, execution);
        sessions.saveIdempotency(session.ownerUserId(), POST, idempotencyKey, digest, Json.write(body), now);
        return body;
    }

    private String freshState(String reservationId) {
        return budget.get(reservationId).state();
    }

    /**
     * Authority-gated fail for IT probes. Losing the RUNNING+runId claim means no side effects.
     */
    public boolean failClaim(long userId, long turnId, String runId, int expectedSessionVersion, String code) {
        Boolean applied = tx.execute(status ->
                failClaimInTx(userId, turnId, runId, expectedSessionVersion, code));
        return Boolean.TRUE.equals(applied);
    }

    private boolean failClaimInTx(long userId, long turnId, String runId, int expectedSessionVersion, String code) {
        lock(userId);
        DittoSessionStore.TurnRow turn = sessions.findTurnForUpdate(turnId).orElse(null);
        if (turn == null) return false;
        if (!"RUNNING".equals(turn.state()) || runId == null || !runId.equals(turn.runId())) {
            return false;
        }
        DittoSessionStore.SessionRow session = sessions.findSession(turn.sessionId()).orElse(null);
        if (session == null) return false;
        Instant now = now();
        String reservationId = turn.reservationId();
        DittoSessionStore.TurnRow failed = copyTurn(turn, "FAILED_RECOVERABLE", now, code, null, List.of(),
                Execution.deterministic("", null, null, null, turn.contextJson(), turn.contextDigest()), "[]");
        if (!sessions.finishTurnIfClaimed(failed, runId)) {
            return false;
        }
        // Only the claim that owned this session version may reopen or exhaust the session.
        if ("PROCESSING".equals(session.state())
                && session.sessionVersion() == turn.sessionVersion()
                && session.sessionVersion() == expectedSessionVersion) {
            String next = "BUDGET_EXCEEDED".equals(code) ? "BUDGET_EXHAUSTED" : "OPEN";
            sessions.updateSession(session.sessionId(), next, session.sessionVersion(), now, session.stoppedAt(),
                    session.turnCount(), session.currentTarget());
        }
        if (reservationId != null) {
            BudgetLedger.Reservation reservation = budget.get(reservationId);
            if (!runId.equals(reservation.runId())) {
                return true;
            }
            if ("RESERVED".equals(reservation.state())) budget.cancelBeforeSend(reservationId, now);
            else if ("DISPATCHED".equals(reservation.state())) budget.markUnknownCharge(reservationId, now);
        }
        return true;
    }

    private BudgetLedger.Reservation reserveBudget(Ticket ticket, BuiltContext context, ResolvedExecutionConfig frozen) {
        return budget.reserve(new BudgetLedger.Reserve(
                "br_" + ticket.turn().runId(), ticket.turn().logicalTaskKey(), ticket.session().logicalBudgetKey(),
                ticket.turn().runId(), properties.reserveTokens(), LogicalTaskIdentity.TASK_TYPE,
                ticket.session().ownerUserId(), PURPOSE, ticket.message().contentDigest(), frozen.promptVersion(),
                frozen.routeVersion(), frozen.providerId(), frozen.modelVersion(), routeKey(frozen)), now());
    }

    private static String routeKey(ResolvedExecutionConfig frozen) {
        String key = frozen.promptKey();
        if (key == null || key.isBlank() || key.length() > 64) return PromptRegistry.KEY;
        return key;
    }

    private BuiltContext storedOrBuildContext(Ticket ticket, ClarificationCatalog.Target target) {
        DittoSessionStore.TurnRow turn = ticket.turn();
        if (turn.contextDigest() != null && turn.contextJson() != null
                && turn.contextDigest().matches("^[0-9a-f]{64}$")
                && !KnowledgeDigests.sha256Hex("pending").equalsIgnoreCase(turn.contextDigest())) {
            return new BuiltContext(turn.contextJson(), turn.contextDigest());
        }
        return ticket.message().quarantined()
                ? new BuiltContext("[]", KnowledgeDigests.sha256Hex("[]"))
                : buildContext(ticket.session(), ticket.message(), turn.turnId(), target);
    }

    private BuiltContext buildContext(DittoSessionStore.SessionRow session, DittoSessionStore.MessageRow currentMessage,
                                      long turnId, ClarificationCatalog.Target target) {
        List<Long> refs = new ArrayList<>();
        for (DittoSessionStore.MessageRow message : sessions.listMessages(session.sessionId())) {
            if (message.quarantined()) continue;
            if ("USER".equals(message.role()) && message.messageId() == currentMessage.messageId()) continue;
            refs.add(message.messageId());
        }
        if (refs.size() > 6) refs = refs.subList(refs.size() - 6, refs.size());
        List<Map<String, Object>> confirmed = new ArrayList<>();
        for (KnowledgeStore.ClaimRow claim : knowledge.listTrustedActive(session.ownerUserId())) {
            if (sensitive(claim.canonicalPredicate())) continue;
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("predicate", claim.canonicalPredicate());
            row.put("valueStatus", claim.valueStatus());
            row.put("revision", claim.revision());
            row.put("confirmationState", claim.confirmationState().name());
            confirmed.add(row);
        }
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("schemaVersion", "ditto-context-1");
        body.put("policyVersion", PromptRegistry.CONTEXT_POLICY);
        body.put("ownerUserId", session.ownerUserId());
        body.put("sessionId", session.sessionId());
        body.put("turnId", turnId);
        body.put("knowledgeRevision", knowledge.currentRevision(session.ownerUserId()));
        body.put("messageRefs", refs);
        body.put("dataScopes", List.of("own_profile_text", "own_questionnaire"));
        body.put("target", target == null ? null : target.questionId());
        body.put("confirmed", confirmed);
        String json = Json.write(body);
        return new BuiltContext(json, KnowledgeDigests.sha256Hex(json));
    }

    private Optional<ClarificationCatalog.Target> selectTarget(long userId) {
        for (ClarificationCatalog.Target target : ClarificationCatalog.targets()) {
            if (sessions.skipped(userId, target.questionId())) continue;
            if (knowledge.findActiveClaimByQuestion(userId, target.questionId()).isPresent()) continue;
            OnboardingClaimMapping.MappingSpec spec = OnboardingClaimMapping.spec(target.questionId()).orElse(null);
            if (spec == null || !spec.deterministicCandidate()) continue;
            String key = spec.dimension().name() + "|" + spec.canonicalPredicate();
            if (knowledge.findPendingByKey(userId, key).isPresent()) continue;
            return Optional.of(target);
        }
        return Optional.empty();
    }

    private Map<String, Object> sessionBody(DittoSessionStore.SessionRow session, boolean withMessages) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("sessionId", session.sessionId());
        body.put("state", session.state());
        body.put("purpose", session.purpose());
        body.put("turnCount", session.turnCount());
        body.put("maxTurns", session.maxTurns());
        body.put("sessionVersion", session.sessionVersion());
        body.put("currentTarget", session.currentTarget());
        body.put("notModelUnderstanding", true);
        if (!withMessages) return body;
        List<Map<String, Object>> messages = new ArrayList<>();
        for (DittoSessionStore.MessageRow message : sessions.listMessages(session.sessionId())) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("messageId", message.messageId());
            row.put("role", message.role());
            row.put("text", message.content());
            row.put("sequence", message.sequence());
            row.put("executionMode", message.executionMode());
            row.put("quarantined", message.quarantined());
            messages.add(row);
        }
        body.put("messages", messages);
        body.put("proposals", proposalViews(session.sessionId()));
        return body;
    }

    private List<Map<String, Object>> proposalViews(String sessionId) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (DittoSessionStore.TurnRow turn : sessions.listTurns(sessionId)) {
        for (Map<String, Object> item : Json.readList(turn.proposalIdsJson())) {
            Object raw = item.get("proposalId");
            if (!(raw instanceof Number number)) continue;
            long proposalId = number.longValue();
                knowledge.findProposal(proposalId).ifPresent(row -> {
                    if (row.userId() != turn.ownerUserId()) return;
                    Map<String, Object> view = new LinkedHashMap<>();
                    view.put("proposalId", row.proposalId());
                    view.put("proposalState", row.proposalState().name());
                    view.put("canonicalPredicate", row.canonicalPredicate());
                    view.put("proposalDigest", row.proposalDigest());
                    view.put("baseRevision", row.baseRevision());
                    view.put("confirmationState", "UNCONFIRMED");
                    out.add(view);
                });
            }
        }
        return out;
    }

    private Map<String, Object> response(DittoSessionStore.SessionRow session, DittoSessionStore.TurnRow turn,
                                         String reply, Execution execution) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("sessionId", session.sessionId());
        body.put("state", session.state());
        body.put("turnId", turn.turnId());
        body.put("executionMode", execution.mode());
        body.put("notModelUnderstanding", true);
        body.put("reply", reply);
        body.put("clarificationTarget", execution.questionId());
        body.put("proposals", proposalViews(session.sessionId()));
        body.put("toolCalls", execution.toolCalls());
        body.put("auditCode", execution.auditCode());
        body.put("failureCode", execution.failureCode());
        body.put("publishesMatch", false);
        return body;
    }

    private Map<String, Object> responseFromTurn(DittoSessionStore.SessionRow session,
                                                DittoSessionStore.MessageRow message,
                                                DittoSessionStore.TurnRow turn) {
        String reply = "";
        if (turn.replyMessageId() != null) {
            reply = sessions.findMessage(turn.replyMessageId()).map(DittoSessionStore.MessageRow::content).orElse("");
        }
        List<Map<String, Object>> tools = Json.readList(turn.toolCallsJson() == null ? "[]" : turn.toolCallsJson());
        Execution execution = new Execution(turn.executionMode(), reply, turn.auditCode(), session.currentTarget(), null,
                turn.failureCode(), turn.reservationId(), 0, turn.contextJson(), turn.contextDigest(), tools);
        return response(session, turn, reply, execution);
    }

    private static String proposalJson(List<Long> proposalIds) {
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Long id : proposalIds) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("proposalId", id);
            rows.add(row);
        }
        return Json.write(rows);
    }

    private DittoSessionStore.MessageRow assistant(long messageId, String sessionId, long userId, int sequence,
                                                   String text, String mode, Instant now) {
        return new DittoSessionStore.MessageRow(
                messageId, sessionId, userId, "ASSISTANT", null, sequence, text,
                DittoSessionStore.contentDigest(text), "DETERMINISTIC_TEMPLATE", now, now, now,
                DittoSessionStore.provenance("SERVER_TEMPLATE", mode), false, null, mode);
    }

    private DittoSessionStore.TurnRow copyTurn(DittoSessionStore.TurnRow turn, String state, Instant completed,
                                               String failure, Long replyId, List<Long> proposalIds, Execution execution,
                                               String toolsJson) {
        ResolvedExecutionConfig frozen = executionConfig.resolveFrozen(turn.configDigest(), turn.executionConfigJson());
        String modelVersion = "OFFLINE_STUB".equals(execution.mode())
                ? frozen.modelVersion() : PromptRegistry.MODEL_VERSION_NONE;
        return new DittoSessionStore.TurnRow(
                turn.turnId(), turn.sessionId(), turn.ownerUserId(), turn.userMessageId(), turn.sessionVersion(),
                turn.logicalTaskKey(), turn.runId(), execution.mode(), execution.contextDigest(), execution.contextJson(),
                frozen.promptVersion().isBlank() ? turn.promptVersion() : frozen.promptVersion(), modelVersion,
                state, turn.startedAt(), completed, failure, replyId, proposalJson(proposalIds), execution.auditCode(),
                execution.reservationId(), toolsJson, turn.executionConfigJson(), turn.configDigest());
    }

    private static String opening(ClarificationCatalog.Target target) {
        if (target == null) return "这不是模型理解。当前没有还需要澄清的问卷项。";
        return "这不是模型理解。" + question(target);
    }

    private static String nextQuestion(String questionId) {
        if (questionId == null) return " 没有下一项需要澄清了。";
        return " " + ClarificationCatalog.find(questionId).map(DittoConversationFlow::question).orElse("");
    }

    private static String question(ClarificationCatalog.Target target) {
        StringBuilder sb = new StringBuilder(target.promptZh());
        for (ClarificationCatalog.Option option : target.options()) {
            sb.append("\n").append(option.id()).append("：").append(option.zh());
        }
        return sb.toString();
    }

    private static String fixedQuarantine() {
        return "这不是模型理解。这条消息已单独收起，不会用来更新对你的理解。";
    }

    private static boolean sensitive(String predicate) {
        if (predicate == null) return true;
        String value = predicate.toLowerCase(java.util.Locale.ROOT);
        return value.startsWith("ops.") || value.contains("email") || value.contains("photo") || value.contains("birthday");
    }

    private static String budgetKey(long userId) {
        return "user:" + userId + ":purpose:ONBOARDING_EXTEND:task:ditto.chat";
    }

    private String logicalTaskKey(long userId, String inputDigest, BuiltContext context,
                                  DittoSessionStore.SessionRow session, ClarificationCatalog.Target target,
                                  ResolvedExecutionConfig config) {
        String promptVersion = config.promptVersion() == null || config.promptVersion().isBlank()
                ? PromptRegistry.VERSION : config.promptVersion();
        String routing = config.routeVersion() == null || config.routeVersion().isBlank()
                ? PromptRegistry.ROUTING : config.routeVersion();
        return LogicalTaskIdentity.key(
                userId,
                inputDigest,
                promptVersion,
                routing,
                context.digest(),
                knowledge.currentRevision(userId),
                target == null ? null : target.questionId(),
                session.sessionId());
    }

    private static String newRunId() {
        return "run_" + UUID.randomUUID().toString().replace("-", "");
    }

    private DittoSessionStore.SessionRow requireOwn(long userId, String sessionId) {
        DittoSessionStore.SessionRow session = sessions.findSession(sessionId)
                .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到会话"));
        if (session.ownerUserId() != userId) throw new DomainException(ErrorCode.NOT_FOUND, "找不到会话");
        return session;
    }

    private void lock(long userId) {
        if (userLock.lock(userId) == null) throw new DomainException(ErrorCode.NOT_FOUND, "用户不存在");
        knowledge.requireWritableAccount(userId);
    }

    private static DomainException closed(String state) {
        if ("BUDGET_EXHAUSTED".equals(state)) return new DomainException(ErrorCode.BUDGET_EXCEEDED, "预算已用尽");
        if ("STOPPED".equals(state)) return new DomainException(ErrorCode.SESSION_CLOSED, "会话已停止");
        if ("PROCESSING".equals(state)) return new DomainException(ErrorCode.RUN_IN_PROGRESS, "上一条还在处理");
        return new DomainException(ErrorCode.SESSION_CLOSED, "会话不能继续");
    }

    private static void requireKey(String key) {
        if (key == null || key.isBlank() || key.length() > 128 || key.chars().anyMatch(ch -> ch < 33 || ch > 126)) {
            throw DomainException.invalid("Idempotency-Key", "幂等键必填且为 1–128 位可见 ASCII");
        }
    }

    private static String normalize(String text) {
        if (text == null) throw DomainException.invalid("text", "消息不能为空");
        String trimmed = text.trim();
        if (trimmed.isEmpty() || trimmed.length() > 4000) throw DomainException.invalid("text", "消息长度需要在 1–4000");
        return trimmed;
    }

    private Instant now() {
        return Times.millis(clock.instant());
    }

    private record Ticket(Map<String, Object> replay, DittoSessionStore.SessionRow session,
                          DittoSessionStore.MessageRow message, DittoSessionStore.TurnRow turn, String digest) {
        static Ticket replay(Map<String, Object> body) {
            return new Ticket(body, null, null, null, null);
        }

        static Ticket resume(DittoSessionStore.SessionRow session, DittoSessionStore.MessageRow message,
                             DittoSessionStore.TurnRow turn, String digest) {
            return new Ticket(null, session, message, turn, digest);
        }
    }

    private record BuiltContext(String json, String digest) {}

    private record Execution(String mode, String reply, String auditCode, String questionId, Object mappedValue,
                             String failureCode, String reservationId, long exportEpoch, String contextJson,
                             String contextDigest, List<Map<String, Object>> toolCalls) {
        static Execution deterministic(String reply, String audit, String question, Object mapped, String json, String digest) {
            return new Execution("DETERMINISTIC", reply, audit, question, mapped, null, null, 0, json, digest, List.of());
        }

        Execution withReason(String reason) {
            return new Execution(mode, reply, auditCode, questionId, mappedValue, reason, reservationId, exportEpoch,
                    contextJson, contextDigest, toolCalls);
        }

        static Execution stub(String reservationId, long epoch, String reply, String failure, String question,
                              Object mapped, BuiltContext context, List<Map<String, Object>> tools) {
            return new Execution("OFFLINE_STUB", reply, null, question, mapped, failure, reservationId, epoch,
                    context.json(), context.digest(), tools);
        }

        boolean modelPath() {
            return "OFFLINE_STUB".equals(mode);
        }
    }
}
