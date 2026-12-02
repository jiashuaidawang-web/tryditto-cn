# R09 Database Architecture

版本：`r09-database-architecture-0.1`  
权威：PostgreSQL。向量非权威。Redis 非匹配/授权/反馈唯一权威。  
DDL：**草案，本轮不执行生产**。不改历史 Flyway V1–V26。

## 1. 八域与 ER 总图

```mermaid
erDiagram
  USER ||--o{ CONSENT_GRANT : has
  USER ||--o{ V5_EVIDENCE : has
  USER ||--o{ V5_CLAIM : has
  USER ||--o{ V5_KNOWLEDGE_SNAPSHOT : has
  V5_KNOWLEDGE_SNAPSHOT ||--o{ REL_FEATURE_SNAPSHOT : uses
  REL_FEATURE_SNAPSHOT ||--o{ DIRECTIONAL_UTILITY : produces
  MATCHING_RUN ||--o{ CANDIDATE_SET : has
  CANDIDATE_SET ||--o{ CANDIDATE_DECISION : has
  MATCHING_RUN ||--o{ MATCHING_DECISION : has
  MATCHING_DECISION ||--o| MATCH_EXPOSURE : may
  MATCH_EXPOSURE ||--o{ INVITATION : spawns
  INVITATION ||--o| DATE_PLAN : may
  DATE_PLAN ||--o{ FEEDBACK_EVENT : leads
  FEEDBACK_EVENT ||--o{ LEARNING_SAMPLE : labels
  LEARNING_SAMPLE }o--|| TRAINING_DATASET_VERSION : in
  MODEL_RUN ||--o{ COST_LEDGER_ENTRY : bills
  OUTBOX_EVENT ||--o{ COMMITTED_EVENT : delivers
```

## 2. 现有 migration 演进策略

| 现有 | 策略 |
| --- | --- |
| V1–V4 账户/资料/拉黑 | REUSE；资格字段可新 migration 扩展 |
| V5 week_match | LEGACY 保留；V5 决策新表并行 |
| V6–V9 taste/embedding | 派生；重建管道，不当局知识 |
| V13 matching_consent | REFACTOR：加用途枚举/回执表（新 V27+） |
| V14–V21 relationship/feedback/learning | 隔离只读或映射；不直写 v5_claim |
| V24–V25 erasure | 扩展外部 DONE 语义 |
| V26 knowledge | **保留**；消费者在应用层落地；缺列用 V27+ `ALTER` |

## 3. 域表清单（逻辑名）

### 3.1 Identity & Consent
`user_account`（现有）、`user_eligibility`、`consent_grant`、`consent_receipt`、`consent_revoke_event`、`erasure_task`（现有演进）

### 3.2 User Knowledge
`v5_evidence`、`v5_claim`、`v5_knowledge_snapshot`（V26）、`v5_claim_proposal`、`v5_knowledge_conflict`

### 3.3 Relationship Intelligence
`rel_assessment`、`rel_feature_snapshot`、`rel_evidence_ref`、`rel_cache_key_audit`（可选）

### 3.4 Matching Decision
`matching_run`、`matching_context_snapshot`、`candidate_set`、`candidate_decision`、`directional_utility`、`matching_decision`、`match_delivery_receipt`、`solver_job`

### 3.5 Interaction & Date
`match_exposure_event`、`invitation`、`invitation_action`、`date_plan`、`date_confirmation`、`date_occurrence`

### 3.6 Personal Learning
`episodic_memory`、`preference_hypothesis`、`policy_adaptation_proposal`、`active_clarification_task`

### 3.7 Global Learning
`label_observation`、`learning_sample`、`observation_window`、`feature_definition_version`、`training_dataset_version`、`dataset_lineage`、`model_version`、`evaluation_run`

### 3.8 AI Infrastructure
`prompt_registry`、`model_route`、`model_run`、`token_budget_ledger`、`outbox_event`、`committed_event`、`rejected_attempt`

## 4. 关键物理设计要点

- PK：`BIGINT` 或 ULID；统一 `created_at TIMESTAMPTZ(3)`。  
- 内容完整性：`content_digest CHAR(64)`（sha256 hex）。  
- 状态枚举 DB check + 应用枚举双持。  
- 隐私等级列或表级标签：`PUBLIC_META` / `MATCH_ONLY` / `SENSITIVE` / `TRAINING_RESTRICTED`。  
- 大表：`candidate_decision`、`learning_sample`、`model_run` — 按 `decisionAt`/`created_at` **分区规划**（先设计后实施）。  
- 候选决策历史：**全量持久化**（R09-10），不仅 top-K。  
- 索引：`(user_id, created_at DESC)`、`(run_id)`、`(pair_id, purpose)`、部分索引 `WHERE superseded_at IS NULL`。

## 5. DDL 草案（节选，可评审）

```sql
-- V27+ draft only. DO NOT apply in R09.
CREATE TABLE consent_grant (
  consent_id        BIGINT PRIMARY KEY,
  user_id           BIGINT NOT NULL,
  purpose           VARCHAR(64) NOT NULL, -- MATCH | PERSONAL_LEARNING | GLOBAL_MODEL_TRAINING
  status            VARCHAR(16) NOT NULL, -- GRANTED | REVOKED | EXPIRED
  policy_version    VARCHAR(32) NOT NULL,
  granted_at        TIMESTAMPTZ(3),
  revoked_at        TIMESTAMPTZ(3),
  receipt_digest    CHAR(64) NOT NULL,
  created_at        TIMESTAMPTZ(3) NOT NULL,
  UNIQUE (user_id, purpose, policy_version, granted_at)
);

CREATE TABLE matching_run (
  run_id            BIGINT PRIMARY KEY,
  pool_scope        VARCHAR(128) NOT NULL,
  started_at        TIMESTAMPTZ(3) NOT NULL,
  policy_version    VARCHAR(32) NOT NULL,
  funnel_config_id  VARCHAR(64) NOT NULL,
  algorithm_version VARCHAR(32) NOT NULL,
  synthetic         BOOLEAN NOT NULL DEFAULT FALSE,
  status            VARCHAR(32) NOT NULL
);

CREATE TABLE candidate_set (
  candidate_set_id  BIGINT PRIMARY KEY,
  run_id            BIGINT NOT NULL REFERENCES matching_run(run_id),
  subject_user_id   BIGINT NOT NULL,
  member_pair_ids   JSONB NOT NULL,
  channel_mix       JSONB NOT NULL,
  content_digest    CHAR(64) NOT NULL
);

CREATE TABLE candidate_decision (
  decision_id       BIGINT PRIMARY KEY,
  candidate_set_id  BIGINT NOT NULL REFERENCES candidate_set(candidate_set_id),
  pair_id           VARCHAR(64) NOT NULL,
  stage             VARCHAR(8) NOT NULL, -- L0..L4
  kept              BOOLEAN NOT NULL,
  drop_reason       VARCHAR(64),
  decided_at        TIMESTAMPTZ(3) NOT NULL
);
CREATE INDEX idx_cand_dec_set_stage ON candidate_decision (candidate_set_id, stage);

CREATE TABLE matching_decision (
  match_decision_id BIGINT PRIMARY KEY,
  run_id            BIGINT NOT NULL REFERENCES matching_run(run_id),
  pair_id           VARCHAR(64) NOT NULL,
  selected          BOOLEAN NOT NULL,
  empty_reason      VARCHAR(64),
  aggregation_arm   VARCHAR(32),
  policy_id_a       VARCHAR(32),
  policy_id_b       VARCHAR(32),
  objective_weight  NUMERIC,
  decision_at       TIMESTAMPTZ(3) NOT NULL,
  content_digest    CHAR(64) NOT NULL
);

CREATE TABLE label_observation (
  label_id            BIGINT PRIMARY KEY,
  sample_basis_id     BIGINT NOT NULL,
  task_code           VARCHAR(32) NOT NULL, -- DMM-01..
  label_value         VARCHAR(64),
  label_state         VARCHAR(32) NOT NULL, -- POSITIVE|NEGATIVE|UNKNOWN|NOT_APPLICABLE|NOT_EXPOSED|CENSORED
  label_available_at  TIMESTAMPTZ(3), -- REQUIRED for training eligibility
  maturity            VARCHAR(32) NOT NULL,
  censor_reason       VARCHAR(64)
);

CREATE TABLE outbox_event (
  outbox_id         BIGINT PRIMARY KEY,
  aggregate_type    VARCHAR(64) NOT NULL,
  aggregate_id      VARCHAR(64) NOT NULL,
  aggregate_version BIGINT NOT NULL,
  event_type        VARCHAR(64) NOT NULL,
  payload_digest    CHAR(64) NOT NULL,
  payload_json      JSONB NOT NULL,
  created_at        TIMESTAMPTZ(3) NOT NULL,
  published_at      TIMESTAMPTZ(3)
);
```

完整字段级字典见 [R09-DATA-DICTIONARY.md](R09-DATA-DICTIONARY.md)。

## 6. 事务边界

- 单聚合写 + outbox 同行提交。  
- 交付：CAS 决策态 → 写 receipt → outbox。  
- 学习确认：校验提案 digest → CAS snapshot revision。  
- 向量/Redis 更新在权威提交之后异步。

## 7. 删除 / 撤回 / 重放

- 知识撤回：claim lifecycle=REVOKED；新 snapshot。  
- 训练同意撤回：dataset `REBUILD_REQUIRED`。  
- 重放：只读权威事件 + 特征 store；禁止用最新知识回填。

## 8. OPEN_DECISION

OD-DB01 分区实施时机；OD-DB02 pair_id 规范化格式；OD-DB03 JSONB vs 子表对 evidence_ids。
