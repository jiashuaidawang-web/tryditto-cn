# R09 Data Dictionary

版本：`r09-data-dictionary-0.1`  
说明：逻辑字段合同；物理类型以 PostgreSQL 为准。隐私：`P0` 公开元数据 · `P1` 匹配必要 · `P2` 敏感 · `P3` 训练限制 · `P4` 密钥/内部。

## 约定列

多数表含：`created_at`, `recorded_at`（若与发生分离）, `content_digest`, `synthetic BOOLEAN`, `privacy_class`, `retention_until`。

## Identity & Consent

| 表.字段 | 类型 | 含义 | 隐私 | 保留 |
| --- | --- | --- | --- | --- |
| consent_grant.purpose | enum | MATCH/PERSONAL_LEARNING/GLOBAL_MODEL_TRAINING | P1 | 法定期 |
| consent_grant.receipt_digest | char64 | 权威回执摘要 | P1 | 同授权 |
| consent_grant.status | enum | GRANTED/REVOKED/EXPIRED | P1 | 同授权 |
| user_eligibility.age_gate | enum | PASS/FAIL | P2 | 账户期 |

## User Knowledge

| 表.字段 | 类型 | 含义 | 隐私 |
| --- | --- | --- | --- |
| v5_evidence.source_type | varchar | ONBOARDING/MESSAGE_DITTO/FEEDBACK/… | P2 |
| v5_evidence.content_digest | char64 | 原文指纹（原文可分存） | P2 |
| v5_claim.dimension | varchar | Persona/Taste/… | P2 |
| v5_claim.epistemic_state | enum | OBSERVED/INFERRED/UNKNOWN/CONFLICTED | P1 |
| v5_claim.confirmation_state | enum | UNCONFIRMED/USER_CONFIRMED/USER_REJECTED | P1 |
| v5_claim.lifecycle_state | enum | ACTIVE/SUPERSEDED/REVOKED/EXPIRED | P1 |
| v5_knowledge_snapshot.revision | int | 单调 | P1 |
| v5_knowledge_snapshot.consent_version | int | 绑定授权世代 | P1 |

## Relationship

| 字段 | 含义 |
| --- | --- |
| rel_feature_snapshot.revision_a/b | 双方知识修订 |
| rel_feature_snapshot.purpose | 关系用途 |
| five_dim_evidence_ref | 五维证据指针 |
| evidence_validator_status | PASS/FAIL/UNKNOWN |

## Matching

| 字段 | 含义 |
| --- | --- |
| matching_run.funnel_config_id | 动态预算配置 ID（非 Base 幻觉默认） |
| candidate_decision.stage | L0–L4 |
| candidate_decision.kept/drop_reason | 去留 |
| directional_utility.known | false⇒value null |
| directional_utility.unit | RESEARCH_RELATIVE_UTILITY 直至校准 |
| matching_decision.selected | false 合法 |
| matching_decision.aggregation_arm | 版本化臂名 |
| match_delivery_receipt.expected_bind_digest | 强制绑定 |

## Interaction

| 字段 | 含义 |
| --- | --- |
| invitation.action | INVITE/ACCEPT/DECLINE/EXPIRE/CANCEL |
| invitation.actor_type | USER only for ACCEPT |
| date_plan.plan_digest | 变更触发重确认 |
| feedback_event.direction | A_TO_B / B_TO_A |
| feedback_event.confirmed | 用户确认标志 |
| feedback_event.committed_status | 仅 COMMITTED 可学习 |

## Personal Learning

| 字段 | 含义 |
| --- | --- |
| episodic_memory.source_event_refs | 完整链，非仅 decisionId |
| preference_hypothesis.proposal_digest | 确认绑定 |
| policy_adaptation_proposal.base_policy_version | 防 stale |

## Global Learning

| 字段 | 含义 |
| --- | --- |
| label_observation.label_available_at | **训练切分必需** |
| label_observation.label_state | 含 NOT_EXPOSED/NOT_APPLICABLE/UNKNOWN |
| learning_sample.loop | PERSONAL/GLOBAL |
| learning_sample.feature_as_of | ≤ decision_at |
| training_dataset_version.status | RESEARCH_ONLY/ACTIVE/REBUILD_REQUIRED/RETIRED |
| dataset_lineage.* | 全量可追，不得默认可丢 500 |

## AI Infrastructure

| 字段 | 含义 |
| --- | --- |
| model_run.task_key | 逻辑任务键（预算记账键） |
| model_run.prompt_version / model_version | 路由 |
| token_budget_ledger.logical_task_id | **禁止 runId 重置** |
| outbox_event.aggregate_version | 乐观并发 |
| rejected_attempt.reason_code | 与成功事件分离 |

## Point-in-Time 字段语义

| 字段 | 语义 |
| --- | --- |
| occurredAt | 现实世界发生 |
| recordedAt | 系统入账 |
| availableAt | 信息对决策者可用 |
| validFrom/validTo | 知识有效期 |
| decisionAt | 匹配决策时刻 |
| featureAsOf | 特征切片时刻 |
| labelAvailableAt | 标签成熟/可用 |
| datasetBuildAsOf | 数据集构建时刻 |

## 训练关联

`usableAsTrainingData` 仅当：Committed + digest 一致 + GLOBAL 授权有效 + 成熟度达标 + 非合成生产路径 + 过滤器通过（排除默认 UNKNOWN/NOT_APPLICABLE/NOT_EXPOSED）。  
`researchDatasetEligible` 可更宽，仅治理。
