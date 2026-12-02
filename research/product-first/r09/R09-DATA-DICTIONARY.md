# R09 Data Dictionary — 合同字段

版本：`r09-data-dictionary-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
字段是架构合同，对应 `R09-DATABASE-ARCHITECTURE.md` 的 DDL DRAFT。类型以 PostgreSQL 草案为准。本字典不授权建表。

门禁：Semantic Accuracy=`UNRESOLVED`；Product Effectiveness=`NOT_RUN`；Production Release=`NO-GO`；`publishesMatch=false`；`finalRecommendation=false`。

空值规则：`UNKNOWN` 用状态枚举加空值。禁止把未知写成 0、50 或 100。已知的数值 0 只在 `known=true` 且业务含义确实为 0 时出现。效用聚合在未知时为 `UNDEFINED`，不落成 0。

---

## 1. 时点字段（跨表）

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `occurredAt` | `TIMESTAMP(3)` | 事件未发生则可空 | 用户或系统事实发生的时间。迟到接受不改写原过期时间 |
| `recordedAt` | `TIMESTAMP(3)` | 否 | 权威事务提交后的写入时间。晚于 `occurredAt` 是正常的 |
| `availableAt` | `TIMESTAMP(3)` | 否（对下游可见的行） | 下游决策允许看见该行的时间 |
| `validFrom` | `TIMESTAMP(3)` | 否 | 版本开始有效 |
| `validTo` | `TIMESTAMP(3)` | 是 | 空表示尚未被新版本替代。不覆盖历史行 |
| `decisionAt` | `TIMESTAMP(3)` | 否 | 该次匹配决策时点。学习行绑定它，不用事后画像解释 |
| `featureAsOf` | `TIMESTAMP(3)` | 否 | 特征所依据知识的时点。约束：`featureAsOf ≤ decisionAt` |
| `labelAvailableAt` | `TIMESTAMP(3)` | 否 | 标签变为可观察的时间。缺失即不合格，不参与切分 |
| `datasetBuildAsOf` | `TIMESTAMP(3)` | 否 | 构建数据集时「现在」的时点。早于 `labelAvailableAt` 的样本不得当作成熟训练样本 |

研究合同出处：`research/product-first/r08-b/reports/B06-02-MATCHING-LEARNING-DATASET-REPORT.md`，`research/product-first/r08-b/reports/V5-MATCHING-LEARNING-DATASET-CONTRACT.md`。

---

## 2. Identity & Consent

### 2.1 既有 `user`（V1，复用）

| 字段 | 字典备注 |
| --- | --- |
| `id` | 内部 BIGINT。对外引用使用不透明 id，日志不写手机号 |
| `status` | `onboarding/active/paused/suspended/deactivated/deleting/purged/banned` |
| `cohort` | V5 追加：`real/demo/synthetic`。合成用户不得进入真实训练集 |
| `delete_requested_at` / `purge_at` | 请求不等于外部存储已删除 |

### 2.2 既有 `matching_consent`（V13，仅 MATCH）

| 字段 | 语义 |
| --- | --- |
| `user_id` | 主键。一行一人。不能同时表达三种用途 |
| `consent_status` | `unknown/granted/revoked`。缺行等于 `unknown`，不是 granted |
| `consent_version` | ≥ 1。重新同意是新的用户动作 |
| `granted_at` / `revoked_at` | 可空。撤回后新的匹配运行不得入选 |
| `policy_version` | 同意文案版本，不是匹配策略版本 |

### 2.3 `r09_consent_receipt`（草案）

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `consent_id` | `VARCHAR(64)` | 否 | 稳定回执 id |
| `user_id` | `BIGINT` | 否 | 授权主体。一张回执不授权他人 |
| `purpose` | `VARCHAR(32)` | 否 | `MATCH` / `PERSONAL_LEARNING` / `GLOBAL_MODEL_TRAINING` |
| `consent_state` | `VARCHAR(16)` | 否 | `UNKNOWN` / `ACTIVE` / `REVOKED` / `EXPIRED` |
| `policy_version` | `VARCHAR(64)` | 否 | 同意文本版本 |
| `allowed_scopes` | `JSONB` | 否 | 例如本人决策特征、本人曝光、本人反馈。空数组不是「全部允许」 |
| `issued_at` | `TIMESTAMP(3)` | 否 | 用户动作时间 |
| `effective_at` | `TIMESTAMP(3)` | 否 | 开始生效 |
| `expires_at` | `TIMESTAMP(3)` | 是 | 空表示未设到期；消费时仍要检查撤回 |
| `revoked_at` | `TIMESTAMP(3)` | 是 | 非空则新消费 fail-closed |
| `recorded_at` | `TIMESTAMP(3)` | 否 | 入库时间 |
| `trusted_receipt_digest` | `CHAR(64)` | 否 | 由权威列规范序列化后签发。消费侧重算。调用方自带摘要无效 |

事件时回执与 `datasetBuildAsOf` 时的当前回执都要留下引用（积压 R09-24）。

---

## 3. User Knowledge

### 3.1 `r09_knowledge_snapshot`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `snapshot_id` | `VARCHAR(64)` | 否 | 快照 id |
| `user_id` | `BIGINT` | 否 | 所有者 |
| `revision` | `INTEGER` | 否 | 单调修订。旧决策继续指向旧修订 |
| `schema_version` | `VARCHAR(32)` | 否 | 知识模式 |
| `snapshot_digest` | `CHAR(64)` | 否 | 正文摘要。确认动作必须绑定它 |
| `confirmation_status` | `VARCHAR(24)` | 否 | `CONFIRMED` / `CANDIDATE` / `REJECTED`。模型输出停在 `CANDIDATE` |
| `valid_from` / `valid_to` | `TIMESTAMP(3)` | `valid_to` 可空 | 有效区间 |
| `recorded_at` | `TIMESTAMP(3)` | 否 | 写入时间 |
| `source_consent_id` | `VARCHAR(64)` | 否 | 产生该快照所依据的用途回执 |

工程分支 V26 的 `v5_evidence`、`v5_claim`、`v5_knowledge_snapshot` 若已存在，本表是目标形态，落地时做差异迁移。消费者在 M01 为空，不能假设已有确认闭环。

V14 `relationship_profile_version` 的 `self_profile` 等 JSON 是并行草稿。`is_current` 不表示用户已确认。`retracted_at` 只说明该草稿撤回。

---

## 4. Relationship Intelligence

### 4.1 `r09_relationship_feature_snapshot`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `feature_snapshot_id` | `VARCHAR(64)` | 否 | 权威特征行 |
| `pair_id` | `VARCHAR(128)` | 否 | 含双方与用途的关系键 |
| `purpose` | `VARCHAR(32)` | 否 | 关系目的。跨用途不可复用 |
| `subject_user_id` / `counterpart_user_id` | `BIGINT` | 否 | 方向主体与对方。必须与 `direction` 一致 |
| `direction` | `VARCHAR(8)` | 否 | `A_TO_B` 或 `B_TO_A`。只检查枚举不够，还要检查用户顺序 |
| `revision_subject` / `revision_counterpart` | `INTEGER` | 否 | 决策时双方知识修订 |
| `feature_as_of` / `available_at` / `decision_at` | `TIMESTAMP(3)` | 否 | 见 §1。两个可用时点都不得晚于决策 |
| `recorded_at` | `TIMESTAMP(3)` | 否 | 写入时间 |
| `evidence_status` | `VARCHAR(32)` | 否 | Evidence Validator 状态。未验证不得当已证实关系 |
| `content_digest` | `CHAR(64)` | 否 | 权威存储计算。样本重放时重算 |
| `feature_definition_version` | `VARCHAR(64)` | 否 | 特征字典版本 |
| `policy_version_subject` | `VARCHAR(64)` | 否 | **该方向主体**的策略版本。B→A 不得改写成 A 的版本 |

五维证据以指针形式存在于摘要所覆盖的正文中，不把未校验模型散文当特征。缓存键另含 `promptVersion`、`modelVersion`、`contextDigest`，变化即失效。

V6 `recall_candidate` 的 `final_score` 是旧召回分，不是方向效用。`vector_sync.status` 不是知识确认。

---

## 5. Matching Decision

### 5.1 `r09_matching_run`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `matching_run_id` | `VARCHAR(64)` | 否 | 一次池级决策。不是模型预算键 |
| `pool_scope` | `VARCHAR(64)` | 否 | 城市、周期、资格范围 |
| `started_at` / `decision_at` | `TIMESTAMP(3)` | 否 | 开始与决策时点 |
| `funnel_config_id` | `VARCHAR(64)` | 否 | 具体预算配置。示例 10 万配额与 Base/Compact/Wide 只能作为研究 id |
| `budget_decision_digest` | `CHAR(64)` | 否 | 动态预算决策摘要 |
| `aggregation_arm` | `VARCHAR(32)` | 否 | 五臂或 `UNDEFINED`。研究暂定 `HARMONIC` 不自动成为生产默认 |
| `graph_mode` | `VARCHAR(16)` | 否 | 主路径 `UNION`。`MUTUAL` 为对照 |
| `objective_policy` | `VARCHAR(64)` | 否 | 如 `G2_RAW_PAIR_UTILITY`。公平性目标另记 |
| `completeness` | `VARCHAR(32)` | 否 | `COMPLETE` / `BOUNDED_APPROXIMATION` / `INCOMPLETE_NOT_OPTIMUM` |
| `termination_reason` | `VARCHAR(64)` | 否 | 最优证明、近似界、超时、截断 |
| `component_count` | `INTEGER` | 否 | 连通分量数 |
| `publishes_match` | `BOOLEAN` | 否 | 本阶段默认 false。非 `COMPLETE` 不得为 true |
| `synthetic` | `BOOLEAN` | 否 | 合成运行必须为 true |

### 5.2 `r09_candidate_set` / `r09_candidate_member`

| 字段 | 语义 |
| --- | --- |
| `candidate_set_id` | 某主体在某次运行中的候选全集 |
| `member_digest` | 全体成员摘要，防止只留入选者 |
| `stage` | `L0`–`L4` |
| `kept` | 该层是否留下 |
| `drop_reason` | 未留下时必填。资格失败、预算、证据不足、未知效用分开 |

### 5.3 `r09_directional_utility`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `utility_id` | `VARCHAR(64)` | 否 | 一行一个方向 |
| `feature_snapshot_id` | `VARCHAR(64)` | 否 | 绑定决策时特征 |
| `direction` | `VARCHAR(8)` | 否 | 与特征方向一致 |
| `known` | `BOOLEAN` | 否 | false 表示未知 |
| `utility_value` | `DOUBLE PRECISION` | `known=false` 时必须空 | 单位见下一列。未知禁止 0 与 50 |
| `unit` | `VARCHAR(32)` | 否 | 固定 `RESEARCH_RELATIVE_UTILITY` |

研究阈值方向 40、成对 60 若被使用，记在运行配置里，并标记 `SYNTHETIC_THRESHOLD`。它们不是本字典的默认生产值。

### 5.4 `r09_matching_decision`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `matching_decision_id` | `VARCHAR(64)` | 否 | 决策 id |
| `matching_run_id` | `VARCHAR(64)` | 否 | 所属运行 |
| `pair_id` | `VARCHAR(128)` | 否 | 关系键 |
| `user_low` / `user_high` | `BIGINT` | 否 | 数值序，`user_low < user_high`。方向语义不由大小决定 |
| `purpose` | `VARCHAR(32)` | 否 | 用途 |
| `selected` | `BOOLEAN` | 否 | false 是合法结果 |
| `empty_reason` | `VARCHAR(64)` | 未选时否 | `NO_ELIGIBLE_CANDIDATE` / `GLOBAL_ALLOCATION` / `WITHDRAWN` 等 |
| `aggregation_arm` | `VARCHAR(32)` | 否 | 与运行一致或显式覆盖并留痕 |
| `policy_version_a` / `policy_version_b` | `VARCHAR(64)` | 否 | 两侧都存。权重示意时版本字符串含 `ILLUSTRATIVE_NOT_LOCKED` |
| `decision_at` | `TIMESTAMP(3)` | 否 | 决策时点 |
| `valid_until` | `TIMESTAMP(3)` | 是 | 交付前过期则 `STALE_DECISION` |
| `completeness` | `VARCHAR(32)` | 否 | 继承求解完整性。截断运行不得声称最优 |
| `decision_digest` | `CHAR(64)` | 否 | 覆盖双方、选择、效用摘要、策略版本、完整性 |

V5 `match.score`（INTEGER）与 `score_json` 不映射为本表效用。V5 `match.state` 不映射为本表 `selected`。

影子表 `shadow_pair.score_low_to_high` 可空，只属于影子运行，`pair_status` 固定 `SHADOW`。

---

## 6. Interaction & Date

### 6.1 `r09_invitation_side`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `invitation_id` | `VARCHAR(64)` | 否 | 分侧邀请 |
| `matching_decision_id` | `VARCHAR(64)` | 否 | 来源决策。选择不等于邀请 |
| `subject_user_id` | `BIGINT` | 否 | 这一侧的用户 |
| `state` | `VARCHAR(16)` | 否 | `NOT_EXPOSED` / `PENDING` / `ACCEPTED` / `DECLINED` / `EXPIRED` / `WITHDRAWN` |
| `version` | `INTEGER` | 否 | CAS 版本 |
| `actor_type` | `VARCHAR(16)` | 接受时否 | 接受只允许 `USER`。`AI_MODEL` 与 `SYSTEM_JOB` 不能接受 |
| `proposal_digest` | `CHAR(64)` | 否 | 用户看见的提案摘要。不一致则拒绝 |
| `occurred_at` | `TIMESTAMP(3)` | 未动作可空 | 用户动作时间 |
| `recorded_at` | `TIMESTAMP(3)` | 否 | 提交时间 |
| `idempotency_key` | `VARCHAR(160)` | 否 | 同键同摘要重放成功；同键异摘要冲突 |

`MUTUAL_ACCEPTED` 不是本表枚举。它是查询：两侧 `state=ACCEPTED` 且两条接受的 `actor_type=USER`。系统邀请写入不等于 `PENDING`；`PENDING` 表示用户已经可以看见。

### 6.2 `r09_date_plan_version` / `r09_date_confirmation`

| 字段 | 语义 |
| --- | --- |
| `plan_id` + `plan_version` | 方案身份。新版本新行 |
| `feasibility` | `FEASIBLE_CANDIDATE` / `NEEDS_CONFIRMATION` / `UNRESOLVED` / `INFEASIBLE`。候选不等于双方确认 |
| `hypothetical` | 模型或模板建议默认 true |
| `plan_digest` | 确认绑定的正文摘要 |
| `state` | 确认行：`CONFIRMED` 或因新版本 `INVALIDATED` |
| `actor_type` | 确认只允许 `USER` |
| 取消 `reason_class` | 落在反馈事件：`RELATIONSHIP` / `TIME_FEASIBILITY` / `USER_STATE` / `COMMUNICATION` / `EXTERNAL` / `UNKNOWN` |

V5 `date_plan` 每个 `match_id` 一行，`venue_json` 必填。新模型不把未证实场地写入该 JSON。旧表继续只服务旧状态机。

### 6.3 反馈标签枚举（事件，不是效用）

来源：`research/product-first/r08-b/reports/V5-FEEDBACK-EVENT-AND-LABEL-CONTRACT.md`。

| label | 方向 | 默认可作关系负样本 |
| --- | --- | --- |
| `MUTUAL_ACCEPT` | 成对展开为两侧指针 | 否 |
| `ONE_SIDED_ACCEPT` | 接受方 | 否 |
| `ONE_SIDED_REJECT` | 仅拒绝方 | 仅该方向且成熟 |
| `NO_REPLY` / `TIMEOUT` | 该侧 | 否 |
| `NO_EXPOSURE` | 未曝光 | 否 |
| `CANCEL` | 看 `reasonClass` | 仅 `RELATIONSHIP` 且已确认 |
| `TIME_CONFLICT` | 可行性 | 否 |
| `WITHDRAW` | 撤回 | 否 |
| `DATE_COMPLETED` | 发生事实 | 否 |
| `MEET_AGAIN_WILLING` | 该方向 | 否 |
| `MEET_AGAIN_UNWILLING` | 该方向 | 是，且需成熟与原因码 |

V18 `relationship_feedback_event` 已有 `direction`、`occurred_at`、`recorded_at`、`idempotency_key`、双方在匹配时的画像版本。`learning_blocked` 默认阻断学习。原因码枚举与上表原因类不同，R10 映射时保持两者，不把旧码静默改写成新码。

---

## 7. Personal 与 Global Learning

### 7.1 `r09_label_observation`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `label_id` | `VARCHAR(64)` | 否 | 一条任务观察 |
| `target_type` | `VARCHAR(48)` | 否 | `DMM_01`…`DMM_05` |
| `direction` | `VARCHAR(8)` | 成对任务可空 | 单方向任务必填，且用户顺序已验证 |
| `subject_user_id` | `BIGINT` | 否 | 标签主体 |
| `pair_id` / `matching_decision_id` | 文本 | 否 | 决策引用。决策 id 本身不是完整血缘 |
| `label_status` | `VARCHAR(24)` | 否 | `POSITIVE` `NEGATIVE` `UNKNOWN` `NOT_EXPOSED` `NOT_APPLICABLE` `IMMATURE` `CENSORED` |
| `maturity` | `VARCHAR(16)` | 否 | `MATURE` / `IMMATURE` / `CENSORED` |
| `label_available_at` | `TIMESTAMP(3)` | 否 | 必填。无此字段不得切分 |
| `reason_code` / `reason_scope` | 文本 | 原因未知可空码 | `UNKNOWN` 保持未知 |
| `source_refs` | `JSONB` | 否 | 数组元素含 `type`、`id`、`digest`。类型含决策、曝光、邀请、约会、反馈 |
| `recorded_at` | `TIMESTAMP(3)` | 否 | 写入时间 |

### 7.2 `r09_learning_sample`

| 字段 | 类型 | 空 | 语义 |
| --- | --- | --- | --- |
| `sample_id` | `VARCHAR(64)` | 否 | 由规范字段摘要派生，冲突则新 id 不覆盖旧行 |
| `loop` | `VARCHAR(16)` | 否 | `PERSONAL` 或 `GLOBAL` |
| `target_type` / `direction` | 文本 | 方向可空 | 与标签一致 |
| `feature_snapshot_id` | `VARCHAR(64)` | 成对任务外否 | 该方向特征 |
| `pair_feature_snapshot_id` | `VARCHAR(64)` | 单方向可空 | DMM-02/03 的另一侧特征。缺则为 `PAIR_FEATURE_INCOMPLETE` |
| `label_id` | `VARCHAR(64)` | 否 | 标签引用 |
| `policy_version_subject` | `VARCHAR(64)` | 否 | 主体侧策略版本 |
| `decision_at` / `feature_as_of` / `label_available_at` / `dataset_build_as_of` | 时间 | 否 | 切分与泄漏检查的输入 |
| `research_dataset_eligible` | `BOOLEAN` | 否 | 治理可入研究集。`UNKNOWN` / `NOT_EXPOSED` / `NOT_APPLICABLE` 可以为 true |
| `usable_for_training_candidate` | `BOOLEAN` | 否 | 默认 false。上述三态在默认构建中为 false |
| `usable_as_training_data` | `BOOLEAN` | 否 | 本阶段恒 false |
| `exclusion_reason` | `VARCHAR(64)` | 是 | 排除原因，不伪造通过 |
| `sample_digest` | `CHAR(64)` | 否 | 含外层业务字段，不只含内嵌 payload |

### 7.3 `r09_dataset_version` / `r09_lineage`

| 字段 | 语义 |
| --- | --- |
| `dataset_version` | 不可变。相同输入摘要得到同一版本 |
| `member_digest` | 成员清单摘要 |
| `consent_cutoff` | 构建时同意判断的截止 |
| `status` | `RESEARCH_ONLY` / `REBUILD_REQUIRED` / `SUPERSEDED` |
| `synthetic` | 合成集为 true，且不能升为真实训练 |
| `lineage_id` | 全量行。导出前 500 行必须带总数与 `truncated=true` |
| `source_event_id` | 已提交事件，带类型，不只是决策 id |

个人环对象（记忆、假设、澄清、策略提案）最小字段沿用 B06-01 报告：`memoryEventId`、`ownerId`、`sourceEventRefs`、`confirmationStatus`、`learningConsentRef`、`sourceDigest`。假设在确认前 `confirmationStatus` 不是 `CONFIRMED`。策略提案记录 `oldPolicyVersion`、`proposedPolicyVersion`、`oldWeights`、`proposedWeights`、`approvalStatus`。权重状态默认 `ILLUSTRATIVE_NOT_LOCKED`。

V20 `profile_learning_proposal.status` 已含 `PENDING_CONFIRMATION`、`STALE_PROFILE`、`INVALID_EVIDENCE`。过期提案不能覆盖更新的知识修订。

---

## 8. AI Infrastructure

| 字段 | 语义 |
| --- | --- |
| `logical_task_key` | 预算身份。由任务类型、主体、关系、用途、提示版本、模型路由策略组成。**不含**可更换的 `run_id` |
| `budget_limit_tokens` / `consumed_tokens` | 累计消耗。新运行 id 不把 `consumed_tokens` 归零 |
| `status` | 预算 `OPEN` / `EXHAUSTED` / `KILLED`；调用 `OK` / `RETRY` / `FALLBACK` / `FAILED` / `CACHED` / `KILLED` |
| `provider` / `model_version` / `prompt_version` | 候选路由事实。Hy4、Claude、LongCat、DeepSeek 都只是候选值，不是胜者枚举 |
| `cache_hit` | 命中也记一条，避免成本与次数失真 |
| `price_status` | `QUOTED` 或 `UNAVAILABLE`。没有报价时金额不编造 |
| `committed_status` | Outbox 只有事务提交后的 `COMMITTED_EVENT` |
| `payload_digest` | 与业务行版本一起绑定 |
| `published_at` | 投递时间。空表示尚未投递，业务本身可以已经提交 |

V6 `llm_call_log.status` 的 `ok/retry/fallback/failed/degraded` 可映射为调用状态，但该表没有逻辑任务键。映射是追加写新账本，不回写旧日志。

---

## 9. 枚举汇总

| 枚举 | 值 |
| --- | --- |
| 同意用途 | `MATCH`，`PERSONAL_LEARNING`，`GLOBAL_MODEL_TRAINING` |
| 同意状态 | `UNKNOWN`，`ACTIVE`，`REVOKED`，`EXPIRED` |
| 聚合臂 | `ARITHMETIC`，`GEOMETRIC`，`HARMONIC`，`MIN`，`IMBALANCE_PENALTY`，`UNDEFINED` |
| 求解完整性 | `COMPLETE`，`BOUNDED_APPROXIMATION`，`INCOMPLETE_NOT_OPTIMUM` |
| 邀请 | `NOT_EXPOSED`，`PENDING`，`ACCEPTED`，`DECLINED`，`EXPIRED`，`WITHDRAWN` |
| 可行性 | `FEASIBLE_CANDIDATE`，`NEEDS_CONFIRMATION`，`UNRESOLVED`，`INFEASIBLE` |
| 标签状态 | `POSITIVE`，`NEGATIVE`，`UNKNOWN`，`NOT_EXPOSED`，`NOT_APPLICABLE`，`IMMATURE`，`CENSORED` |
| 学习环 | `PERSONAL`，`GLOBAL` |
| 数据集 | `RESEARCH_ONLY`，`REBUILD_REQUIRED`，`SUPERSEDED` |
| 提交 | `COMMITTED_EVENT`，`REJECTED_ATTEMPT`，`DUPLICATE_REPLAY`，`UNVERIFIED_HISTORICAL_EVENT` |

`OPEN_DECISION`：对外 API 用 camelCase 还是 snake_case 投影；`pair_id` 的规范字符串（有序用户 id + purpose）；摘要算法是否固定为 SHA-256 十六进制。字典要求同一字段在库、事件与样本中使用同一种规范形式。

## Gate

字典不产生训练数据，不锁定公式。`usableAsTrainingData=false`。Production Release=`NO-GO`。
