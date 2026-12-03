# ADMIN-MENU-AND-PAGE-MAP

**Product owner L1 lock:** exactly these **12** Chinese labels — do not rename, merge, or invent a 13th.  
Forbidden as L1 replacements: `总览` / `用户运营` / `知识运营` / `匹配运营` / `学习运营` / `审计中心` / `安全门禁` / `管理员与权限` (those may appear only as role copy or legacy notes).

**Status vocab (page `status`):** `NOT_IMPLEMENTED` | `DESIGN_ONLY` | `READ_ONLY` | `IMPLEMENTED`  
**Phase vocab:** `ADMIN-01` | `ADMIN-02` | `ADMIN-03` | `ADMIN-04` | `M11+`  
**Honesty rule:** ADMIN-01 claims only what the slice wires to real `/api/v5/admin` (or documented READ_ONLY). Fake growth / fake match success / unpaid ¥0 are forbidden. Engines without control-plane APIs stay `NOT_IMPLEMENTED` with honest future-nav copy.

**Login (not an L1 menu):** `/admin/login` — ADMIN-01 `IMPLEMENTED` (admin principal session; demo code ≠ admin auth).

---

## L1 index

| # | menuId | Label | Default route | Phase focus |
| --- | --- | --- | --- | --- |
| 1 | `MENU_OPS_OVERVIEW` | 运营总览 | `/admin/overview` | ADMIN-01 (basic real metrics only) |
| 2 | `MENU_USERS` | 用户管理 | `/admin/users` | ADMIN-01 READ_ONLY list + consent; depth ADMIN-02 |
| 3 | `MENU_USER_INTEL` | 用户智能管理 | `/admin/user-intel` | ADMIN-02+ / M5+ |
| 4 | `MENU_RELATION_INTEL` | 关系智能管理 | `/admin/relation-intel` | ADMIN-03 / M4–M5 |
| 5 | `MENU_MATCH_DECISION` | 匹配决策管理 | `/admin/match-decision` | ADMIN-03 / M6+ |
| 6 | `MENU_DATE_OPS` | 约会运营管理 | `/admin/date-ops` | M7+ |
| 7 | `MENU_LEARNING_INTEL` | 学习智能管理 | `/admin/learning-intel` | ADMIN-04 / M9+ |
| 8 | `MENU_AI_MODEL` | AI 模型中心 | `/admin/models` | ADMIN-01 |
| 9 | `MENU_MODEL_BUDGET` | 模型预算中心 | `/admin/budget` | ADMIN-01 |
| 10 | `MENU_AGENT_TASK` | Agent 与任务中心 | `/admin/agents` | ADMIN-01 Message Ditto READ_ONLY |
| 11 | `MENU_SYS_CONFIG` | 系统配置中心 | `/admin/configs` | ADMIN-01 |
| 12 | `MENU_SECURITY_AUDIT` | 安全与审计中心 | `/admin/security` | ADMIN-01 |

Secondary navigation may use **tabs** within a page. Sidebar must show these 12 labels verbatim.

---

## 1. MENU_OPS_OVERVIEW — 运营总览

### PAGE_OPS_PLATFORM

| Field | Value |
| --- | --- |
| menuId | `MENU_OPS_OVERVIEW` |
| pageId | `PAGE_OPS_PLATFORM` |
| route | `/admin/overview/platform` |
| business responsibility | Platform run strip: env, integration mode, Production NO-GO, paid kill switch, budget ledger forced?, Semantic Accuracy=UNRESOLVED, open Ditto session count (aggregate), recent admin audit count |
| data authority | `ProductIntegrationSettings`, gate beans, BudgetLedger health, `v5_admin_audit_event` aggregates, `v5_ditto_session` count |
| permission code | `overview.read` |
| actions | Refresh; deep-link to 安全与审计 / 模型预算 / Agent |
| phase | `ADMIN-01` |
| acceptance criteria | Banner shows `LEGACY_ONLY` + `NO-GO`; never shows `publishesMatch=true`; unpaid/unavailable cost not rendered as ¥0 |
| status | `IMPLEMENTED` |

### PAGE_OPS_USER_GROWTH

| Field | Value |
| --- | --- |
| menuId | `MENU_OPS_OVERVIEW` |
| pageId | `PAGE_OPS_USER_GROWTH` |
| route | `/admin/overview/user-growth` |
| business responsibility | User growth charts/funnels (future analytics) |
| data authority | Future analytics warehouse — **no synthetic series in ADMIN-01** |
| permission code | `overview.read` |
| actions | None |
| phase | `ADMIN-02` / `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED`; no fake growth curves |
| status | `NOT_IMPLEMENTED` |

### PAGE_OPS_USER_ACTIVE

| Field | Value |
| --- | --- |
| menuId | `MENU_OPS_OVERVIEW` |
| pageId | `PAGE_OPS_USER_ACTIVE` |
| route | `/admin/overview/user-active` |
| business responsibility | DAU/WAU/retention style active-user views |
| data authority | Future activity aggregates |
| permission code | `overview.read` |
| actions | None |
| phase | `ADMIN-02` / `M11+` |
| acceptance criteria | No placeholder “active” numbers; honest empty/not-implemented copy |
| status | `NOT_IMPLEMENTED` |

### PAGE_OPS_MATCH_EFFECT

| Field | Value |
| --- | --- |
| menuId | `MENU_OPS_OVERVIEW` |
| pageId | `PAGE_OPS_MATCH_EFFECT` |
| route | `/admin/overview/match-effect` |
| business responsibility | Match quality / success-rate ops view |
| data authority | Future match outcome metrics — **not** synth success |
| permission code | `overview.read` |
| actions | None |
| phase | `ADMIN-03` / `M11+` |
| acceptance criteria | Fake match-success KPIs forbidden; page stays `NOT_IMPLEMENTED` until evidence-backed metrics exist |
| status | `NOT_IMPLEMENTED` |

### PAGE_OPS_AI_COST

| Field | Value |
| --- | --- |
| menuId | `MENU_OPS_OVERVIEW` |
| pageId | `PAGE_OPS_AI_COST` |
| route | `/admin/overview/ai-cost` |
| business responsibility | Aggregate AI cost strip from real ledger (`price_status` honest) |
| data authority | `v5_cost_ledger` / BudgetLedger aggregates |
| permission code | `overview.read` (+ `budget.cost.read` for detail drill) |
| actions | Refresh; link to 模型预算中心 |
| phase | `ADMIN-01` |
| acceptance criteria | `UNAVAILABLE`/`UNKNOWN_CHARGE` never coerced to ¥0; synthetic rows labeled |
| status | `IMPLEMENTED` |

### PAGE_OPS_SYSTEM_HEALTH

| Field | Value |
| --- | --- |
| menuId | `MENU_OPS_OVERVIEW` |
| pageId | `PAGE_OPS_SYSTEM_HEALTH` |
| route | `/admin/overview/system-health` |
| business responsibility | Basic health: API reachability for admin, ledger forced flag, config pointer present, unpaid kill switch |
| data authority | Health endpoints + gate/config pointers |
| permission code | `overview.read` |
| actions | Refresh |
| phase | `ADMIN-01` |
| acceptance criteria | Only real probe/config signals; no invented green SLOs |
| status | `IMPLEMENTED` |

Default landing `/admin/overview` → `PAGE_OPS_PLATFORM`.

---

## 2. MENU_USERS — 用户管理

### PAGE_USERS_LIST

| Field | Value |
| --- | --- |
| menuId | `MENU_USERS` |
| pageId | `PAGE_USERS_LIST` |
| route | `/admin/users` |
| business responsibility | Minimal desensitized user list (id, masked phone, coarse account flags) |
| data authority | `user` table projections — no full PII dump |
| permission code | `users.read` |
| actions | Search; open detail shell |
| phase | `ADMIN-01` |
| acceptance criteria | Phone masked; no consent proxy; no message bodies |
| status | `READ_ONLY` |

### PAGE_USERS_ACCOUNT_STATUS

| Field | Value |
| --- | --- |
| menuId | `MENU_USERS` |
| pageId | `PAGE_USERS_ACCOUNT_STATUS` |
| route | `/admin/users/account-status` |
| business responsibility | Account state board (active/disabled/locked) |
| data authority | Account status columns |
| permission code | `users.read` |
| actions | View; disable/enable later (not ADMIN-01) |
| phase | `ADMIN-02` |
| acceptance criteria | ADMIN-01 may show status columns on list only; dedicated mutations stay off |
| status | `NOT_IMPLEMENTED` |

### PAGE_USERS_ELIGIBILITY

| Field | Value |
| --- | --- |
| menuId | `MENU_USERS` |
| pageId | `PAGE_USERS_ELIGIBILITY` |
| route | `/admin/users/eligibility` |
| business responsibility | Match/date participation eligibility |
| data authority | Future eligibility / hard-filter profile |
| permission code | `users.read` |
| actions | View |
| phase | `ADMIN-03` |
| acceptance criteria | Honest future-nav; no fake “eligible” toggles that write product state |
| status | `NOT_IMPLEMENTED` |

### PAGE_USERS_PURPOSE_AUTH

| Field | Value |
| --- | --- |
| menuId | `MENU_USERS` |
| pageId | `PAGE_USERS_PURPOSE_AUTH` |
| route | `/admin/users/purpose-consent` |
| business responsibility | Purpose consent / 用途授权 status summary (CURRENT flags only) |
| data authority | `PurposeConsentService` read APIs |
| permission code | `users.read` |
| actions | View only |
| phase | `ADMIN-01` |
| acceptance criteria | No grant/revoke; no proxy confirm |
| status | `READ_ONLY` |

### PAGE_USERS_DEREGISTER

| Field | Value |
| --- | --- |
| menuId | `MENU_USERS` |
| pageId | `PAGE_USERS_DEREGISTER` |
| route | `/admin/users/deregister` |
| business responsibility | Account注销 / deletion request queue |
| data authority | Future deregister workflow tables |
| permission code | `users.moderate` |
| actions | Triage (future) |
| phase | `M11+` |
| acceptance criteria | Fail-closed; cannot bypass consent/match gates |
| status | `NOT_IMPLEMENTED` |

### PAGE_USERS_ANOMALY

| Field | Value |
| --- | --- |
| menuId | `MENU_USERS` |
| pageId | `PAGE_USERS_ANOMALY` |
| route | `/admin/users/anomalies` |
| business responsibility | User-side anomaly / abuse signal records |
| data authority | Future anomaly tables |
| permission code | `users.moderate` |
| actions | View / triage (future) |
| phase | `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

---

## 3. MENU_USER_INTEL — 用户智能管理

Honest future-nav for knowledge engines. ADMIN-01 does **not** implement this L1 beyond sidebar placeholder.

### PAGE_USER_INTEL_SIX_DIM

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_SIX_DIM` |
| route | `/admin/user-intel/six-dim` |
| business responsibility | 六维用户知识 governance view |
| data authority | Knowledge profile / six-dim stores |
| permission code | `knowledge.profile.read` |
| actions | View metadata |
| phase | `ADMIN-02` |
| acceptance criteria | No admin overwrite of user knowledge as “truth” |
| status | `NOT_IMPLEMENTED` |

### PAGE_USER_INTEL_EVIDENCE

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_EVIDENCE` |
| route | `/admin/user-intel/evidence` |
| business responsibility | Evidence inventory / audit |
| data authority | Evidence tables |
| permission code | `knowledge.evidence.read` |
| actions | View |
| phase | `ADMIN-02` |
| acceptance criteria | No fabricate/delete evidence as product truth |
| status | `NOT_IMPLEMENTED` |

### PAGE_USER_INTEL_CLAIM

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_CLAIM` |
| route | `/admin/user-intel/claims` |
| business responsibility | Claim graph / claim status |
| data authority | Claim tables |
| permission code | `knowledge.claims.read` |
| actions | View |
| phase | `ADMIN-02` |
| acceptance criteria | No proxy confirm |
| status | `NOT_IMPLEMENTED` |

### PAGE_USER_INTEL_PROPOSALS

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_PROPOSALS` |
| route | `/admin/user-intel/proposals` |
| business responsibility | 知识提案及确认 audit (operator view) |
| data authority | Proposal tables |
| permission code | `knowledge.proposals.read` |
| actions | View |
| phase | `ADMIN-02` |
| acceptance criteria | Admin cannot proxy user confirm |
| status | `NOT_IMPLEMENTED` |

### PAGE_USER_INTEL_VERSIONS

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_VERSIONS` |
| route | `/admin/user-intel/versions` |
| business responsibility | 知识版本与快照 metadata / digests |
| data authority | V29–V31 knowledge version/snapshot tables |
| permission code | `knowledge.snapshots.read` |
| actions | View digests |
| phase | `ADMIN-02` |
| acceptance criteria | No admin consume snapshot for MATCH |
| status | `NOT_IMPLEMENTED` |

### PAGE_USER_INTEL_MESSAGE_DITTO

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_MESSAGE_DITTO` |
| route | `/admin/user-intel/message-ditto` |
| business responsibility | Message Ditto knowledge UX / conversation intelligence ops (product brief L2). Runtime task query lives under **Agent 与任务中心** |
| data authority | Future knowledge UX + cross-link to Agent task APIs |
| permission code | `knowledge.ditto.read` |
| actions | Future nav; link to Agent Message Ditto task query |
| phase | `ADMIN-02` |
| acceptance criteria | ADMIN-01 does not fake this page as live; deep-link copy points to Agent READ_ONLY task query |
| status | `NOT_IMPLEMENTED` |

### PAGE_USER_INTEL_CLARIFY

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_CLARIFY` |
| route | `/admin/user-intel/clarify-tasks` |
| business responsibility | 澄清任务 queue |
| data authority | Future clarify-task tables |
| permission code | `knowledge.clarify.read` |
| actions | View |
| phase | `ADMIN-02` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_USER_INTEL_QUALITY

| Field | Value |
| --- | --- |
| menuId | `MENU_USER_INTEL` |
| pageId | `PAGE_USER_INTEL_QUALITY` |
| route | `/admin/user-intel/quality` |
| business responsibility | 知识质量 metrics / review |
| data authority | Future quality scores — not synth as Semantic Accuracy |
| permission code | `knowledge.quality.read` |
| actions | View |
| phase | `ADMIN-02` / `M11+` |
| acceptance criteria | Does not claim Semantic Accuracy resolved |
| status | `NOT_IMPLEMENTED` |

---

## 4. MENU_RELATION_INTEL — 关系智能管理

### PAGE_RELATION_CANDIDATE_DISCOVERY

| Field | Value |
| --- | --- |
| menuId | `MENU_RELATION_INTEL` |
| pageId | `PAGE_RELATION_CANDIDATE_DISCOVERY` |
| route | `/admin/relation-intel/discovery` |
| business responsibility | 候选发现 ops / dry-run visibility |
| data authority | Future discovery run tables |
| permission code | `relation.discovery.read` |
| actions | View dry-run (future) |
| phase | `ADMIN-03` / M4 |
| acceptance criteria | No production publish from Admin |
| status | `NOT_IMPLEMENTED` |

### PAGE_RELATION_RECALL_CHANNELS

| Field | Value |
| --- | --- |
| menuId | `MENU_RELATION_INTEL` |
| pageId | `PAGE_RELATION_RECALL_CHANNELS` |
| route | `/admin/relation-intel/recall-channels` |
| business responsibility | 召回渠道 configuration / health |
| data authority | Future channel registry |
| permission code | `relation.recall.read` |
| actions | View |
| phase | `ADMIN-03` / M4 |
| acceptance criteria | Honest future-nav |
| status | `NOT_IMPLEMENTED` |

### PAGE_RELATION_CANDIDATE_POOL

| Field | Value |
| --- | --- |
| menuId | `MENU_RELATION_INTEL` |
| pageId | `PAGE_RELATION_CANDIDATE_POOL` |
| route | `/admin/relation-intel/candidate-pool` |
| business responsibility | 候选关系池 inspection |
| data authority | Future candidate-pool stores |
| permission code | `relation.pool.read` |
| actions | View |
| phase | `ADMIN-03` |
| acceptance criteria | Read-only when first shipped; no silent re-rank writes |
| status | `NOT_IMPLEMENTED` |

### PAGE_RELATION_BIDIR_REASONING

| Field | Value |
| --- | --- |
| menuId | `MENU_RELATION_INTEL` |
| pageId | `PAGE_RELATION_BIDIR_REASONING` |
| route | `/admin/relation-intel/bidirectional` |
| business responsibility | 双向关系推理 run visibility |
| data authority | Future reasoning traces (metadata) |
| permission code | `relation.reasoning.read` |
| actions | View |
| phase | `ADMIN-03` / M5 |
| acceptance criteria | Synth scores not labeled production probability |
| status | `NOT_IMPLEMENTED` |

### PAGE_RELATION_FEATURES

| Field | Value |
| --- | --- |
| menuId | `MENU_RELATION_INTEL` |
| pageId | `PAGE_RELATION_FEATURES` |
| route | `/admin/relation-intel/features` |
| business responsibility | 关系特征 catalog |
| data authority | Future feature registry |
| permission code | `relation.features.read` |
| actions | View |
| phase | `ADMIN-03` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_RELATION_EMBEDDING

| Field | Value |
| --- | --- |
| menuId | `MENU_RELATION_INTEL` |
| pageId | `PAGE_RELATION_EMBEDDING` |
| route | `/admin/relation-intel/embeddings` |
| business responsibility | Embedding 模型及索引 ops (non-prod / isolated only when live) |
| data authority | Future embedding model + index metadata — **not** production Qdrant |
| permission code | `relation.embeddings.read` |
| actions | View |
| phase | `ADMIN-03` / M4 |
| acceptance criteria | No production Qdrant writes; isolated env only when implemented |
| status | `NOT_IMPLEMENTED` |

### PAGE_RELATION_QUALITY

| Field | Value |
| --- | --- |
| menuId | `MENU_RELATION_INTEL` |
| pageId | `PAGE_RELATION_QUALITY` |
| route | `/admin/relation-intel/quality` |
| business responsibility | 关系质量评估 |
| data authority | Future eval / quality tables |
| permission code | `relation.quality.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Research/synth not labeled real relationship quality |
| status | `NOT_IMPLEMENTED` |

---

## 5. MENU_MATCH_DECISION — 匹配决策管理

### PAGE_MATCH_BATCHES

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_BATCHES` |
| route | `/admin/match-decision/batches` |
| business responsibility | 匹配批次 list / dry-run |
| data authority | Future V5 match batch tables; legacy weeks clearly labeled if linked |
| permission code | `match.batches.read` |
| actions | View dry-run |
| phase | `ADMIN-03` / M6 |
| acceptance criteria | `publish=true` always rejected |
| status | `NOT_IMPLEMENTED` |

### PAGE_MATCH_ELIGIBILITY_FILTER

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_ELIGIBILITY_FILTER` |
| route | `/admin/match-decision/eligibility` |
| business responsibility | 资格及硬过滤 policy view |
| data authority | Future hard-filter configs |
| permission code | `match.filters.read` |
| actions | View |
| phase | `ADMIN-03` |
| acceptance criteria | Cannot lower S01 safety threshold via Admin |
| status | `NOT_IMPLEMENTED` |

### PAGE_MATCH_PERSONAL_STRATEGY

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_PERSONAL_STRATEGY` |
| route | `/admin/match-decision/personal-strategy` |
| business responsibility | 个人策略 inspection |
| data authority | Future personal strategy stores |
| permission code | `match.strategy.read` |
| actions | View |
| phase | `ADMIN-03` / M9 |
| acceptance criteria | No silent overwrite of user strategy as production truth |
| status | `NOT_IMPLEMENTED` |

### PAGE_MATCH_UTILITY_WEIGHTS

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_UTILITY_WEIGHTS` |
| route | `/admin/match-decision/utility-weights` |
| business responsibility | 双向效用权重 view |
| data authority | Future weight configs |
| permission code | `match.weights.read` |
| actions | View |
| phase | `ADMIN-03` |
| acceptance criteria | Uncalibrated score/100 not shown as production probability |
| status | `NOT_IMPLEMENTED` |

### PAGE_MATCH_FUNNEL

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_FUNNEL` |
| route | `/admin/match-decision/funnel` |
| business responsibility | 多阶段筛选漏斗 observability |
| data authority | Future funnel stage metrics |
| permission code | `match.funnel.read` |
| actions | View |
| phase | `ADMIN-03` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` until real stage counters exist |
| status | `NOT_IMPLEMENTED` |

### PAGE_MATCH_GLOBAL_SOLVE

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_GLOBAL_SOLVE` |
| route | `/admin/match-decision/global-solve` |
| business responsibility | 全局匹配求解 dry-run visibility |
| data authority | Future solver run metadata — **do not edit** WeekRunner/Scorer/MatchingSolver/Blossom |
| permission code | `match.solve.read` |
| actions | View dry-run |
| phase | `ADMIN-03` / M6 |
| acceptance criteria | No production V4/V5 matching enable; no solver source edits |
| status | `NOT_IMPLEMENTED` |

### PAGE_MATCH_RESULTS_REASONS

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_RESULTS_REASONS` |
| route | `/admin/match-decision/results` |
| business responsibility | 匹配结果及原因 |
| data authority | Future result + reason tables / shadow tables only when isolated |
| permission code | `match.results.read` |
| actions | View |
| phase | `ADMIN-03` |
| acceptance criteria | Shadow pairs never enter publish/notify/production `match` |
| status | `NOT_IMPLEMENTED` |

### PAGE_MATCH_HISTORY_REPLAY

| Field | Value |
| --- | --- |
| menuId | `MENU_MATCH_DECISION` |
| pageId | `PAGE_MATCH_HISTORY_REPLAY` |
| route | `/admin/match-decision/replay` |
| business responsibility | 历史回放 |
| data authority | Future replay artifacts |
| permission code | `match.replay.read` |
| actions | View |
| phase | `ADMIN-03` / `M11+` |
| acceptance criteria | Model replay not labeled as live production output |
| status | `NOT_IMPLEMENTED` |

---

## 6. MENU_DATE_OPS — 约会运营管理

### PAGE_DATE_INVITES

| Field | Value |
| --- | --- |
| menuId | `MENU_DATE_OPS` |
| pageId | `PAGE_DATE_INVITES` |
| route | `/admin/date-ops/invites` |
| business responsibility | 匹配邀请 ops |
| data authority | Future invite tables |
| permission code | `date.invites.read` |
| actions | View |
| phase | `M7+` |
| acceptance criteria | Honest future-nav |
| status | `NOT_IMPLEMENTED` |

### PAGE_DATE_CONFIRM

| Field | Value |
| --- | --- |
| menuId | `MENU_DATE_OPS` |
| pageId | `PAGE_DATE_CONFIRM` |
| route | `/admin/date-ops/confirm` |
| business responsibility | 双方确认 state board |
| data authority | Future mutual-confirm tables |
| permission code | `date.confirm.read` |
| actions | View |
| phase | `M7+` |
| acceptance criteria | Admin cannot proxy user confirm |
| status | `NOT_IMPLEMENTED` |

### PAGE_DATE_PLAN

| Field | Value |
| --- | --- |
| menuId | `MENU_DATE_OPS` |
| pageId | `PAGE_DATE_PLAN` |
| route | `/admin/date-ops/plans` |
| business responsibility | 约会计划 |
| data authority | Future date-plan tables |
| permission code | `date.plans.read` |
| actions | View |
| phase | `M7+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_DATE_STATUS

| Field | Value |
| --- | --- |
| menuId | `MENU_DATE_OPS` |
| pageId | `PAGE_DATE_STATUS` |
| route | `/admin/date-ops/status` |
| business responsibility | 约会状态 |
| data authority | Future date status machine |
| permission code | `date.status.read` |
| actions | View |
| phase | `M7+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_DATE_FEEDBACK

| Field | Value |
| --- | --- |
| menuId | `MENU_DATE_OPS` |
| pageId | `PAGE_DATE_FEEDBACK` |
| route | `/admin/date-ops/feedback` |
| business responsibility | 约会反馈 |
| data authority | Future feedback tables — **no real feedback learning in ADMIN-01** |
| permission code | `date.feedback.read` |
| actions | View |
| phase | `M7+` / M9 |
| acceptance criteria | Feedback not auto-fed into production learning |
| status | `NOT_IMPLEMENTED` |

### PAGE_DATE_EXCEPTIONS

| Field | Value |
| --- | --- |
| menuId | `MENU_DATE_OPS` |
| pageId | `PAGE_DATE_EXCEPTIONS` |
| route | `/admin/date-ops/exceptions` |
| business responsibility | 异常处理 queue |
| data authority | Future exception / escalation tables |
| permission code | `date.exceptions.read` |
| actions | Triage (future) |
| phase | `M7+` |
| acceptance criteria | Fail-closed moderation |
| status | `NOT_IMPLEMENTED` |

---

## 7. MENU_LEARNING_INTEL — 学习智能管理

### PAGE_LEARN_PERSONAL_RECORDS

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_PERSONAL_RECORDS` |
| route | `/admin/learning-intel/personal-records` |
| business responsibility | 个人学习记录 |
| data authority | Future personal learning event stores |
| permission code | `learning.personal.read` |
| actions | View |
| phase | `ADMIN-04` / M9 |
| acceptance criteria | Research/synth not labeled training-ready |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_PROPOSALS

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_PROPOSALS` |
| route | `/admin/learning-intel/proposals` |
| business responsibility | 学习提案 |
| data authority | Future learning proposal tables |
| permission code | `learning.proposals.read` |
| actions | View |
| phase | `ADMIN-04` |
| acceptance criteria | No proxy accept into production learning |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_STRATEGY_EVOLUTION

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_STRATEGY_EVOLUTION` |
| route | `/admin/learning-intel/strategy-evolution` |
| business responsibility | 个人策略演进 |
| data authority | Future strategy evolution history |
| permission code | `learning.strategy.read` |
| actions | View |
| phase | `ADMIN-04` / M9 |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_GLOBAL_SAMPLES

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_GLOBAL_SAMPLES` |
| route | `/admin/learning-intel/global-samples` |
| business responsibility | 全局训练样本 registry |
| data authority | Future sample stores |
| permission code | `learning.samples.read` |
| actions | View |
| phase | `ADMIN-04` / M10 |
| acceptance criteria | `usableAsTrainingData=false` default |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_DATASET_VERSIONS

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_DATASET_VERSIONS` |
| route | `/admin/learning-intel/datasets` |
| business responsibility | 数据集版本 |
| data authority | Future dataset registry |
| permission code | `learning.datasets.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Frozen datasets not silently rewritten |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_FEATURES_LABELS

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_FEATURES_LABELS` |
| route | `/admin/learning-intel/features-labels` |
| business responsibility | 特征及标签 |
| data authority | Future feature/label catalogs |
| permission code | `learning.features.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_TRAINING

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_TRAINING` |
| route | `/admin/learning-intel/training` |
| business responsibility | 模型训练 job visibility |
| data authority | Future training job tables |
| permission code | `learning.training.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | No production real-feedback learning enable from Admin |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_EVAL

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_EVAL` |
| route | `/admin/learning-intel/eval` |
| business responsibility | 效果评价 |
| data authority | Future eval runs |
| permission code | `learning.eval.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Product Effectiveness remains NOT_RUN until real protocol |
| status | `NOT_IMPLEMENTED` |

### PAGE_LEARN_VERSION_ROLLBACK

| Field | Value |
| --- | --- |
| menuId | `MENU_LEARNING_INTEL` |
| pageId | `PAGE_LEARN_VERSION_ROLLBACK` |
| route | `/admin/learning-intel/versions` |
| business responsibility | 版本及回滚 |
| data authority | Future model/dataset version pointers |
| permission code | `learning.versions.read` |
| actions | View; rollback-as-new (future) |
| phase | `M11+` |
| acceptance criteria | In-place mutation of published training artifacts forbidden |
| status | `NOT_IMPLEMENTED` |

---

## 8. MENU_AI_MODEL — AI 模型中心

### PAGE_MODEL_PROVIDERS

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_PROVIDERS` |
| route | `/admin/models/providers` |
| business responsibility | 模型供应商 registry CRUD (draft); LongCat default base URL; credentialRef only |
| data authority | `v5_admin_provider` |
| permission code | `model.providers.write` / `model.providers.read` |
| actions | Create/update provider; connect-test offline only |
| phase | `ADMIN-01` |
| acceptance criteria | Secrets never returned; SSRF deny private IPs; live paid connect not enabled by default |
| status | `IMPLEMENTED` |

### PAGE_MODEL_REGISTRY

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_REGISTRY` |
| route | `/admin/models/catalog` |
| business responsibility | 模型注册 |
| data authority | `v5_admin_model` |
| permission code | `model.models.write` / `model.models.read` |
| actions | Register model; set protocol |
| phase | `ADMIN-01` |
| acceptance criteria | Capability never auto-promoted to `LIVE_VERIFIED` without evidence |
| status | `IMPLEMENTED` |

### PAGE_MODEL_CAPABILITY_MATRIX

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_CAPABILITY_MATRIX` |
| route | `/admin/models/capabilities` |
| business responsibility | 能力矩阵 statuses |
| data authority | `v5_admin_model` capability fields |
| permission code | `model.models.read` |
| actions | View; mark verification level (permissioned) |
| phase | `ADMIN-01` |
| acceptance criteria | Semantic Accuracy stays UNRESOLVED |
| status | `IMPLEMENTED` |

### PAGE_MODEL_PROTOCOL_ADAPTER

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_PROTOCOL_ADAPTER` |
| route | `/admin/models/protocols` |
| business responsibility | 协议适配 registry |
| data authority | Model protocol metadata on `v5_admin_model` / adapter enum |
| permission code | `model.models.read` |
| actions | View; reject unsupported ACTIVE protocols |
| phase | `ADMIN-01` |
| acceptance criteria | Unsupported protocol cannot be ACTIVE |
| status | `IMPLEMENTED` |

### PAGE_MODEL_TASK_ROUTES

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_TASK_ROUTES` |
| route | `/admin/models/routes` |
| business responsibility | 任务路由 (`ditto.chat` first); versioned route policy |
| data authority | `v5_admin_model_route` + `ModelTask` |
| permission code | `model.routes.write` / `model.routes.read` |
| actions | Edit route draft; publish via Config/Release binding |
| phase | `ADMIN-01` |
| acceptance criteria | Route change audited; does not enable paid calls alone |
| status | `IMPLEMENTED` |

### PAGE_MODEL_PROMPTS

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_PROMPTS` |
| route | `/admin/models/prompts` |
| business responsibility | Prompt draft / validate / approve / publish / rollback. Published body is an overlay. `PromptRegistry` stays the floor. Semantic Accuracy stays UNRESOLVED |
| data authority | `v5_admin_prompt_version` + `PromptRegistry` |
| permission code | `model.prompts.read` / `model.prompts.write` |
| actions | List versions; draft; validate; publish; rollback. Drafts do not change runtime |
| phase | `ADMIN-01` |
| acceptance criteria | Writes exist. Overlay cannot bypass the tool allowlist. Schema page stays `READ_ONLY` |
| status | `IMPLEMENTED` |

### PAGE_MODEL_OUTPUT_SCHEMAS

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_OUTPUT_SCHEMAS` |
| route | `/admin/models/output-schemas` |
| business responsibility | 输出 Schema view (`DittoOutputContract` + mirrors) |
| data authority | Code contract + `v5_admin_output_schema` mirror |
| permission code | `model.schemas.read` |
| actions | View schema id/version |
| phase | `ADMIN-01` |
| acceptance criteria | Read-only; cannot loosen tool allowlist via UI |
| status | `READ_ONLY` |

### PAGE_MODEL_CONNECT_TEST

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_CONNECT_TEST` |
| route | `/admin/models/connect-test` |
| business responsibility | 连接测试 — FakeTransport / OfflineStub only in ADMIN-01 |
| data authority | Provider registry + offline transport |
| permission code | `model.providers.write` (or dedicated `model.connect_test`) |
| actions | Run offline connect-test |
| phase | `ADMIN-01` |
| acceptance criteria | Live paid socket closed by default |
| status | `IMPLEMENTED` |

### PAGE_MODEL_EVAL

| Field | Value |
| --- | --- |
| menuId | `MENU_AI_MODEL` |
| pageId | `PAGE_MODEL_EVAL` |
| route | `/admin/models/eval` |
| business responsibility | 模型评估 suite UI |
| data authority | Future eval harness |
| permission code | `model.eval.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Does not resolve Semantic Accuracy |
| status | `NOT_IMPLEMENTED` |

---

## 9. MENU_MODEL_BUDGET — 模型预算中心

### PAGE_BUDGET_POLICIES

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_POLICIES` |
| route | `/admin/budget/policies` |
| business responsibility | 预算策略 definitions (purpose/task caps); not a second ledger |
| data authority | `v5_admin_budget_policy` → applied to `v5_budget_account` |
| permission code | `budget.policies.write` / `budget.policies.read` |
| actions | Draft/approve policy; revise limit with reason |
| phase | `ADMIN-01` |
| acceptance criteria | Revise requires reason + new `budgetVersion`; cannot clear consumed/unknown |
| status | `IMPLEMENTED` |

### PAGE_BUDGET_USER_QUOTAS

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_USER_QUOTAS` |
| route | `/admin/budget/user-quotas` |
| business responsibility | 用户配额 (accounts / per-user caps) |
| data authority | `v5_budget_account` via BudgetLedger |
| permission code | `budget.accounts.read` / `budget.accounts.revise_limit` |
| actions | View; revise limit (permissioned) |
| phase | `ADMIN-01` |
| acceptance criteria | Lower limit blocks new reserves; UNAVAILABLE ≠ ¥0 |
| status | `IMPLEMENTED` |

### PAGE_BUDGET_TASK_BUDGETS

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_TASK_BUDGETS` |
| route | `/admin/budget/task-budgets` |
| business responsibility | 任务预算 keys / caps |
| data authority | BudgetLedger task keys + policy bindings |
| permission code | `budget.accounts.read` |
| actions | View |
| phase | `ADMIN-01` |
| acceptance criteria | No reset via new `runId` from Admin |
| status | `IMPLEMENTED` |

### PAGE_BUDGET_TOKEN_USAGE

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_TOKEN_USAGE` |
| route | `/admin/budget/token-usage` |
| business responsibility | Token 用量 from invocations / accounts |
| data authority | `v5_model_invocation` + account consumed fields |
| permission code | `budget.invocations.read` |
| actions | View; filter |
| phase | `ADMIN-01` |
| acceptance criteria | Synthetic usage not labeled live vendor invoice |
| status | `IMPLEMENTED` |

### PAGE_BUDGET_MODEL_COST

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_MODEL_COST` |
| route | `/admin/budget/model-cost` |
| business responsibility | 模型费用 / cost ledger with `price_status` |
| data authority | `v5_cost_ledger` |
| permission code | `budget.cost.read` |
| actions | View |
| phase | `ADMIN-01` |
| acceptance criteria | `UNAVAILABLE`/`UNKNOWN_CHARGE` never coerced to 0 currency |
| status | `IMPLEMENTED` |

### PAGE_BUDGET_RESERVE_SETTLE

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_RESERVE_SETTLE` |
| route | `/admin/budget/reserves` |
| business responsibility | 预算预留及结算 query (RESERVED/DISPATCHED/SETTLED/…) |
| data authority | `v5_budget_reservation` |
| permission code | `budget.reservations.read` |
| actions | View only |
| phase | `ADMIN-01` |
| acceptance criteria | No admin cancel-after-dispatch rewrite to never-sent |
| status | `IMPLEMENTED` |

### PAGE_BUDGET_ANOMALY_COST

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_ANOMALY_COST` |
| route | `/admin/budget/anomaly-cost` |
| business responsibility | 异常费用 triage |
| data authority | Future anomaly filters over cost/invocation |
| permission code | `budget.cost.read` |
| actions | View |
| phase | `ADMIN-02` / `M11+` |
| acceptance criteria | Honest future-nav; ADMIN-01 may surface filters later without claiming anomaly ML |
| status | `NOT_IMPLEMENTED` |

### PAGE_BUDGET_VENDOR_RECONCILE

| Field | Value |
| --- | --- |
| menuId | `MENU_MODEL_BUDGET` |
| pageId | `PAGE_BUDGET_VENDOR_RECONCILE` |
| route | `/admin/budget/vendor-bills` |
| business responsibility | 供应商账单对账 |
| data authority | Future vendor invoice imports |
| permission code | `budget.reconcile.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Live invoice reconciliation not claimed in ADMIN-01 |
| status | `NOT_IMPLEMENTED` |

---

## 10. MENU_AGENT_TASK — Agent 与任务中心

### PAGE_AGENT_CAPABILITY_REGISTRY

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_CAPABILITY_REGISTRY` |
| route | `/admin/agents/capabilities` |
| business responsibility | Agent 能力注册 |
| data authority | Future agent capability registry |
| permission code | `tasks.agents.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_AGENT_WORKFLOWS

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_WORKFLOWS` |
| route | `/admin/agents/workflows` |
| business responsibility | Workflow definitions (discovery/assess/solve multi-step) |
| data authority | N/A until M4+ |
| permission code | `tasks.workflows.read` |
| actions | None |
| phase | `M11+` |
| acceptance criteria | Page badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_AGENT_TASK_EXEC

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_TASK_EXEC` |
| route | `/admin/agents/tasks` |
| business responsibility | 任务执行 — Message Ditto session/turn query (**ADMIN-01**) |
| data authority | `v5_ditto_session`, `v5_ditto_turn` |
| permission code | `tasks.ditto.read` |
| actions | List/filter sessions; open turn list |
| phase | `ADMIN-01` |
| acceptance criteria | Content fields omitted; no dual-claim / restore STOPPED / mark success |
| status | `READ_ONLY` |

### PAGE_AGENT_RUN_MONITOR

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_RUN_MONITOR` |
| route | `/admin/agents/monitor` |
| business responsibility | 运行监控 dashboards |
| data authority | Future metrics over task runs |
| permission code | `tasks.monitor.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | ADMIN-01 may deep-link session counts from 运营总览 only |
| status | `NOT_IMPLEMENTED` |

### PAGE_AGENT_TOOL_AUDIT

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_TOOL_AUDIT` |
| route | `/admin/agents/tool-audit` |
| business responsibility | 工具审计 rows for Message Ditto |
| data authority | `v5_ditto_tool_audit` |
| permission code | `tasks.ditto.read` |
| actions | View/filter |
| phase | `ADMIN-01` |
| acceptance criteria | Shows REJECTED reasons; no tool re-run button; no message bodies |
| status | `READ_ONLY` |

### PAGE_AGENT_FAILED_TASKS

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_FAILED_TASKS` |
| route | `/admin/agents/failed` |
| business responsibility | 失败任务 queue |
| data authority | Filtered `v5_ditto_turn` / future task tables |
| permission code | `tasks.ditto.read` |
| actions | View |
| phase | `ADMIN-02` |
| acceptance criteria | Cannot mark FAILED→SUCCESS |
| status | `NOT_IMPLEMENTED` |

### PAGE_AGENT_RETRY_CANCEL

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_RETRY_CANCEL` |
| route | `/admin/agents/retry-cancel` |
| business responsibility | 重试及取消 controls |
| data authority | Future control APIs |
| permission code | `tasks.control.write` |
| actions | Retry/cancel (future; hard-ban restore STOPPED) |
| phase | `M11+` |
| acceptance criteria | Hard bans remain enforced |
| status | `NOT_IMPLEMENTED` |

### PAGE_AGENT_TRACE

| Field | Value |
| --- | --- |
| menuId | `MENU_AGENT_TASK` |
| pageId | `PAGE_AGENT_TRACE` |
| route | `/admin/agents/traces` |
| business responsibility | 链路追踪 |
| data authority | Future trace ids / correlation |
| permission code | `tasks.trace.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

Detail route for turns: `/admin/agents/tasks/:sessionId/turns` (same pageId family as `PAGE_AGENT_TASK_EXEC`, READ_ONLY).

---

## 11. MENU_SYS_CONFIG — 系统配置中心

### PAGE_CONFIG_FEATURE_FLAGS

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_FEATURE_FLAGS` |
| route | `/admin/configs/feature-flags` |
| business responsibility | 功能开关 (Message Ditto knobs and safe dynamic flags) |
| data authority | `v5_admin_config_*` + Runtime Resolver |
| permission code | `config.read` / `config.write` |
| actions | Draft; validate; approve; publish (CAS + Idempotency-Key) |
| phase | `ADMIN-01` |
| acceptance criteria | Cannot publish hard-gate flips; Message Ditto knobs resolvable |
| status | `IMPLEMENTED` |

### PAGE_CONFIG_SYSTEM_PARAMS

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_SYSTEM_PARAMS` |
| route | `/admin/configs/params` |
| business responsibility | 系统参数 registry |
| data authority | `v5_admin_config_*` |
| permission code | `config.read` / `config.write` |
| actions | Draft/publish |
| phase | `ADMIN-01` |
| acceptance criteria | Same publish CAS rules as feature flags |
| status | `IMPLEMENTED` |

### PAGE_CONFIG_POLICY

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_POLICY` |
| route | `/admin/configs/policies` |
| business responsibility | 策略配置 (non-hard-gate product policies) |
| data authority | Config registry policy namespace |
| permission code | `config.read` / `config.write` |
| actions | Draft/publish |
| phase | `ADMIN-01` |
| acceptance criteria | Hard gates remain env/code enforced |
| status | `IMPLEMENTED` |

### PAGE_CONFIG_ENV

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_ENV` |
| route | `/admin/configs/env` |
| business responsibility | 环境配置 visibility (`local`/`ci`/`isolated`/`prod` chips) |
| data authority | Env + gate beans (read) |
| permission code | `config.read` |
| actions | View |
| phase | `ADMIN-01` |
| acceptance criteria | Read-only env truth; no click-to-prod |
| status | `READ_ONLY` |

### PAGE_CONFIG_GRAY

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_GRAY` |
| route | `/admin/configs/gray` |
| business responsibility | 灰度发布 |
| data authority | Future gray cohort configs |
| permission code | `config.gray.read` |
| actions | View |
| phase | `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_CONFIG_VERSIONS

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_VERSIONS` |
| route | `/admin/configs/versions` |
| business responsibility | 配置版本 / current pointer |
| data authority | `v5_admin_config_*` version pointers |
| permission code | `config.read` |
| actions | View effective (resolver for Ditto: `maxTurns`, `maxToolCalls`, `newSessionAllowed`) |
| phase | `ADMIN-01` |
| acceptance criteria | Effective view matches Ditto flow consumption |
| status | `IMPLEMENTED` |

### PAGE_CONFIG_CHANGE_ROLLBACK

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_CHANGE_ROLLBACK` |
| route | `/admin/configs/releases` |
| business responsibility | 变更及回滚 — release history; rollback = **new release** to prior payload |
| data authority | `v5_admin_config_release` |
| permission code | `config.releases.write` / `config.releases.read` |
| actions | Publish; rollback-as-new; view diff digests |
| phase | `ADMIN-01` |
| acceptance criteria | In-place mutation of published release forbidden |
| status | `IMPLEMENTED` |

### PAGE_CONFIG_SAFETY_SWITCHES

| Field | Value |
| --- | --- |
| menuId | `MENU_SYS_CONFIG` |
| pageId | `PAGE_CONFIG_SAFETY_SWITCHES` |
| route | `/admin/configs/safety-switches` |
| business responsibility | Safety-related **dynamic** switches that Config Center is allowed to publish (non-hard-gate); hard gates mirrored read-only |
| data authority | Config registry + gate read models |
| permission code | `config.read` / `safety.gates.read` |
| actions | Publish allowed knobs only; hard-gate payloads rejected |
| phase | `ADMIN-01` |
| acceptance criteria | Ordinary publish cannot flip `LEGACY_ONLY` / paid-live / Match Lab admit |
| status | `IMPLEMENTED` |

---

## 12. MENU_SECURITY_AUDIT — 安全与审计中心

Consolidates IAM + audit log + safety gates + production release gates (single L1 — **not** split into extra top menus).

### PAGE_SEC_ADMINS

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_ADMINS` |
| route | `/admin/security/admins` |
| business responsibility | 管理员 principals lifecycle |
| data authority | `v5_admin_principal` |
| permission code | `iam.admins.write` / `iam.admins.read` |
| actions | Invite/disable; assign roles |
| phase | `ADMIN-01` |
| acceptance criteria | Separate from user session; demo code cannot mint SUPER_ADMIN alone |
| status | `IMPLEMENTED` |

### PAGE_SEC_ROLES

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_ROLES` |
| route | `/admin/security/roles` |
| business responsibility | 角色 → permission matrix |
| data authority | `v5_admin_role` / `v5_admin_role_permission` |
| permission code | `iam.roles.read` |
| actions | View matrix |
| phase | `ADMIN-01` |
| acceptance criteria | Minimal roles active: SUPER_ADMIN, AI_CONFIG_ADMIN, BUDGET_ADMIN, READ_ONLY, SECURITY_AUDITOR |
| status | `IMPLEMENTED` |

### PAGE_SEC_PERMISSIONS

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_PERMISSIONS` |
| route | `/admin/security/permissions` |
| business responsibility | 权限 code catalog |
| data authority | Permission seed / role_permission |
| permission code | `iam.roles.read` |
| actions | View |
| phase | `ADMIN-01` |
| acceptance criteria | Client cannot invent permission codes |
| status | `IMPLEMENTED` |

### PAGE_SEC_DATA_SCOPE

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_DATA_SCOPE` |
| route | `/admin/security/data-scope` |
| business responsibility | 数据范围 (row/tenant scope) |
| data authority | Future data-scope bindings |
| permission code | `iam.scope.read` |
| actions | View |
| phase | `ADMIN-02` / `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` until scope model ships |
| status | `NOT_IMPLEMENTED` |

### PAGE_SEC_AUDIT_LOG

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_AUDIT_LOG` |
| route | `/admin/security/audit-log` |
| business responsibility | 操作日志 / admin action audit stream |
| data authority | `v5_admin_audit_event` |
| permission code | `audit.read` |
| actions | Filter by actor/action/object; export later |
| phase | `ADMIN-01` |
| acceptance criteria | Mutations without audit row fail tests; no prompt/secret fields |
| status | `IMPLEMENTED` |

### PAGE_SEC_USER_AUTHZ_AUDIT

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_USER_AUTHZ_AUDIT` |
| route | `/admin/security/user-authz-audit` |
| business responsibility | 用户授权审计 (purpose consent / authz receipts metadata) |
| data authority | Consent receipt summaries |
| permission code | `audit.read` / `users.read` |
| actions | View |
| phase | `ADMIN-02` |
| acceptance criteria | No grant/revoke from this page |
| status | `NOT_IMPLEMENTED` |

### PAGE_SEC_AI_SAFETY_AUDIT

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_AI_SAFETY_AUDIT` |
| route | `/admin/security/ai-safety-audit` |
| business responsibility | AI 安全审计 (tool rejects, hard-ban hits, prompt-access elevations) |
| data authority | Tool audit + admin audit filters |
| permission code | `audit.read` / `tasks.ditto.read` |
| actions | View |
| phase | `ADMIN-02` |
| acceptance criteria | ADMIN-01 may rely on tool-audit + audit-log pages; dedicated AI safety board later |
| status | `NOT_IMPLEMENTED` |

### PAGE_SEC_RISK_ALERTS

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_RISK_ALERTS` |
| route | `/admin/security/risk-alerts` |
| business responsibility | 风险告警 |
| data authority | Future alert tables |
| permission code | `safety.alerts.read` |
| actions | View / ack (future) |
| phase | `M11+` |
| acceptance criteria | Badge `NOT_IMPLEMENTED` |
| status | `NOT_IMPLEMENTED` |

### PAGE_SEC_REPORT_BLOCK

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_REPORT_BLOCK` |
| route | `/admin/security/report-block` |
| business responsibility | 举报拉黑 queue |
| data authority | Block/report tables |
| permission code | `users.moderate` |
| actions | Triage (future) |
| phase | `M11+` |
| acceptance criteria | Fail-closed; cannot bypass match consent |
| status | `NOT_IMPLEMENTED` |

### PAGE_SEC_SAFETY_GATES

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_SAFETY_GATES` |
| route | `/admin/security/gates` |
| business responsibility | Safety gates board: integration mode, publishesMatch, paid-calls, Match Lab admit, budget ledger forced, demo-mode |
| data authority | Gate beans + env |
| permission code | `safety.gates.read` |
| actions | Refresh only |
| phase | `ADMIN-01` |
| acceptance criteria | No ordinary API toggle for hard gates |
| status | `IMPLEMENTED` |

### PAGE_SEC_PROD_RELEASE_GATE

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_PROD_RELEASE_GATE` |
| route | `/admin/security/prod-release-gate` |
| business responsibility | 生产发布门禁 — Production Release NO-GO board + hard-ban checklist |
| data authority | Static policy + gate read models + negative-test links |
| permission code | `safety.gates.read` |
| actions | View |
| phase | `ADMIN-01` |
| acceptance criteria | Checklist matches `ADMIN-RBAC.md` hard bans; Admin cannot set Production GO |
| status | `IMPLEMENTED` |

### PAGE_SEC_ME

| Field | Value |
| --- | --- |
| menuId | `MENU_SECURITY_AUDIT` |
| pageId | `PAGE_SEC_ME` |
| route | `/admin/me` (also header) |
| business responsibility | Current admin identity + permissions + env |
| data authority | Admin session |
| permission code | `auth.me` |
| actions | Logout |
| phase | `ADMIN-01` |
| acceptance criteria | Returns permission codes; never trusts client-supplied role list |
| status | `IMPLEMENTED` |

---

## ADMIN-01 page checklist (honest targets)

Must reach honest `IMPLEMENTED` or intentional `READ_ONLY` in ADMIN-01:

| Area | Pages |
| --- | --- |
| Auth | Login (`/admin/login`) |
| 运营总览 | `PAGE_OPS_PLATFORM`, `PAGE_OPS_AI_COST`, `PAGE_OPS_SYSTEM_HEALTH` — **not** growth / active / match-effect fakes |
| 用户管理 | `PAGE_USERS_LIST`, `PAGE_USERS_PURPOSE_AUTH` → `READ_ONLY` |
| AI 模型中心 | providers, registry, capability matrix, protocol, routes, prompts **IMPLEMENTED** (draft/publish writes), connect-test offline; output schemas `READ_ONLY`; eval `NOT_IMPLEMENTED` |
| 模型预算中心 | policies, user quotas/accounts, task budgets, token usage, model cost, reserves/settle query; anomaly/vendor reconcile `NOT_IMPLEMENTED` |
| Agent 与任务中心 | Message Ditto task/session/turn query + tool audit → `READ_ONLY`; other Agent pages `NOT_IMPLEMENTED` |
| 系统配置中心 | feature flags / params / policy / versions / safety-switches / release history; env `READ_ONLY`; gray `NOT_IMPLEMENTED` |
| 安全与审计中心 | admins, roles, permissions, audit log, safety gates, prod release gate, `/me` |

Remain `NOT_IMPLEMENTED` (honest future-nav): 用户智能管理, 关系智能管理, 匹配决策管理, 约会运营管理, 学习智能管理 (entire L1 engines), plus overview growth/active/match-effect and listed L2 stubs above.

**Do not invent a 13th L1 menu.**
