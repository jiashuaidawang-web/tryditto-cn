# R09 Database Architecture — 八域权威与演进

版本：`r09-database-architecture-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
本文件是库表架构。文末 SQL 为 **DDL DRAFT**，不是 Flyway，不得执行到生产或共享数据库。不修改 `api/aiditto-app/src/main/resources/db/migration/` 下已有 V1–V26。

门禁：Semantic Accuracy=`UNRESOLVED`；Product Effectiveness=`NOT_RUN`；Production Release=`NO-GO`；`publishesMatch=false`；`finalRecommendation=false`。

---

## 1. 权威

PostgreSQL 是身份、同意、知识、匹配、互动、学习与模型账本的权威。向量索引从已确认知识版本派生，可删除重建。Redis 可以放关系缓存、限流计数与短期锁，不是匹配结果、同意、反馈或学习样本的权威。缓存失效后以数据库重查为准。

调用方传入的删除成功标志不代表外部对象存储、向量库或备份已经删除。擦除任务保持自己的状态机（现有 `account_erasure_task` 是起点，外部完成语义仍需 R10 验收）。

Point-in-time 字段在所有会进入决策或训练的表中显式存在，禁止只用一个 `created_at` 兼代：

| 字段 | 含义 |
| --- | --- |
| `occurredAt` | 业务事实发生时间 |
| `recordedAt` | 权威库写入时间 |
| `availableAt` | 该事实对下游决策变为可见的时间 |
| `validFrom` / `validTo` | 版本有效区间；`validTo` 为空表示当前仍有效 |
| `decisionAt` | 匹配决策时点 |
| `featureAsOf` | 特征所依据知识的时点，必须 ≤ `decisionAt` |
| `labelAvailableAt` | 标签变为可观察的时间 |
| `datasetBuildAsOf` | 数据集构建时点 |

已知的 0 与 `UNKNOWN` 分开。`UNKNOWN` 用空值加状态枚举，不用 0 或 50。

---

## 2. 八域

```mermaid
erDiagram
  USER ||--o{ CONSENT_RECEIPT : grants
  USER ||--o{ KNOWLEDGE_SNAPSHOT : owns
  KNOWLEDGE_SNAPSHOT ||--o{ FEATURE_SNAPSHOT : asof
  MATCHING_RUN ||--|{ CANDIDATE_SET : contains
  CANDIDATE_SET ||--|{ CANDIDATE_DECISION : stages
  MATCHING_RUN ||--o{ MATCHING_DECISION : allocates
  MATCHING_DECISION ||--o{ EXPOSURE : may
  EXPOSURE ||--o| INVITATION_SIDE : opens
  INVITATION_SIDE ||--o{ DATE_PLAN_VERSION : after_mutual
  FEATURE_SNAPSHOT ||--o{ LEARNING_SAMPLE : cited
  LABEL_OBSERVATION ||--o{ LEARNING_SAMPLE : cites
  LEARNING_SAMPLE }o--|| DATASET_VERSION : member
  MODEL_INVOCATION ||--|| COST_LEDGER : bills
  USER {
    bigint id
  }
  CONSENT_RECEIPT {
    text purpose
    text digest
  }
  KNOWLEDGE_SNAPSHOT {
    text snapshot_digest
  }
  MATCHING_DECISION {
    boolean selected
    text completeness
  }
  LEARNING_SAMPLE {
    text loop
    boolean usable_as_training_data
  }
```

| # | 域 | 权威内容 | 现有表的角色 |
| --- | --- | --- | --- |
| 1 | Identity & Consent | 账户、会话、拉黑、分用途同意、擦除 | V1 用户与会话；V4 block；V13 `matching_consent` 只代表 `MATCH`；V24–V25 擦除任务 |
| 2 | User Knowledge | 证据、主张、确认、快照 | 工程分支审计中的 V26 `v5_evidence` / `v5_claim` / `v5_knowledge_snapshot` 为草案且消费者为空；V2 profile、V14 关系画像是并行资产，不是 V5 已确认知识的唯一来源 |
| 3 | Relationship Intelligence | 五维证据指针、召回通道、关系评估缓存索引 | V6 `recall_candidate` / `vector_sync` 可参考；向量行不是事实 |
| 4 | Matching Decision | 运行、候选全集、去留、方向效用、选择、求解完整性 | V5 `week` 是旧周期批次；V26 研究工作区的 `shadow_run` 是影子运行，不是 V5 决策权威 |
| 5 | Interaction & Date | 曝光、分侧邀请、方案版本、发生与反馈事件 | V5 `match` / `match_side` / `date_plan` 状态过粗，演进为旁路新表，不改旧 CHECK |
| 6 | Personal Learning | 记忆、假设、确认、个人策略提案 | V20 提案不等于画像版本；确认前不写知识快照 |
| 7 | Global Learning | 时点样本、标签、切分、数据集版本、模型版本 | V22 观察与策略提案可参考；默认 `usable_as_training_data=false` |
| 8 | AI Infrastructure | 供应商、模型、提示版本、路由、预算、调用、Outbox、成本 | V6 `llm_call_log` 是调用流水前身，不是逻辑任务预算权威 |

域之间用标识与摘要引用，不跨域改写对方的行。

---

## 3. Flyway V1–V26 复用评估

原则：历史 migration 文件保持原样。新结构只追加**尚未占用的**后续版本号。先对齐分支，再编号。

分支差异必须先处理（`OPEN_DECISION` / `OPEN_AUDIT`）：

| 位置 | V26 实际内容 |
| --- | --- |
| 本研究工作区 `api/aiditto-app/src/main/resources/db/migration/V26__shadow_match_run.sql` | `shadow_run`、`shadow_pair`。隔离影子，`pair_status='SHADOW'`，无发布状态 |
| `research/product-first/r09/R09-EXISTING-ASSET-AUDIT.md` 所记 `feature/v5-engineering` @ `5e2f0e2` | `v5_knowledge_foundation` 草案：`v5_evidence`、`v5_claim`、`v5_knowledge_snapshot`；注释写明 M01 消费者为空；向量不得作为已确认事实的唯一来源 |

两条历史不能互相覆盖，也不能把其中一个 V26 改写成另一个。R10 在选定基线分支后，用新编号演进（风险 **R09-46** / `OPEN_DECISION` OD-08）。本草案用逻辑名 `r09_*`，避免假装已经存在于任一分支。

### 3.1 重点表

| 资产 | 判定 | 演进方式 |
| --- | --- | --- |
| V1 `user` / `auth_*` | 复用 | 身份继续在此。V5 知识与同意不塞进用户宽表 |
| V5 `week` / `week_participant` | 复用为旧周期批次 | 保留 `open→locked→solved→copied→published→closed`。V5 匹配运行使用新的 `r09_matching_run`，不把求解完整性塞进 `week.state` |
| V5 `match` / `match_side` | 重构边界，不改历史 CHECK | 旧状态 `draft/published/declined/.../confirmed` 把邀请与约会绑在一起。新邀请分侧、新约会按方案版本。旧表继续服务尚未迁移的路径 |
| V5 `date_plan` | 单行方案，版本变化会覆盖 | 新表按 `plan_version` 追加；旧确认绑定旧版本 |
| V5 `match.score` | 整数分 | 不能承载 `RESEARCH_RELATIVE_UTILITY` 或概率。效用进新表，`known=false` 时值为空 |
| V13 `matching_consent` | 复用为 `MATCH` | 主键是 `user_id` 一行。缺行=`UNKNOWN`。重新同意是新的 POST，不把历史行 UPDATE 成 granted。个人学习与全局训练不能挤进这一行 |
| V14–V17 关系画像 | 并行资产 | 匹配不读该表作为已确认 Claim。可保留为提取草稿，确认后的事实写入知识快照 |
| V18 反馈事件 | 复用事件形态 | 已有 `occurred_at`、`recorded_at`、幂等键、方向、画像版本。学习默认 `learning_blocked`。训练样本不直接扫描这张表，而走证据门 |
| V20 学习提案 | 复用「提案≠版本」 | 确认写入新知识版本，并校验提案摘要与旧版本（积压 R09-16、R09-17） |
| V6 `llm_call_log` | 前身 | 保留调用审计。逻辑任务预算与成本账本用新表，避免新 `run_id` 把累计预算清零 |
| V6 `vector_sync` | 派生账 | 同步状态不是知识确认 |
| V22–V23 观察 | 研究观察 | 不作为生产训练集 |
| V7 `sim.*` | 隔离 | 不与生产用户混用 |
| 工程 V26 知识三表 | 在该分支上演进 | 消费者仍须补齐。草案列若缺时点与摘要，用后续 migration ALTER，不重写 V26 文件 |
| 研究工作区 V26 影子表 | 保持影子 | 不进入发布、通知或生产 `match` |

V2–V4、V8–V12、V15–V17、V19、V21、V23–V25 保持可读、可审计。它们的业务语义见数据字典，不在本轮改写。

---

## 4. 逻辑模型（草案要支撑的不变量）

1. 候选集保存全部成员，包括未入选、未曝光。  
2. 方向效用两行。`known=false` 则 `utility_value` 为空，且检查约束禁止写成 0。  
3. 邀请每侧一行，版本号 CAS。接受者类型只能是 `USER`。  
4. 约会确认引用具体 `plan_version`。新版本把旧确认标为失效，不删除历史。  
5. 学习样本的 `usable_as_training_data` 默认 false。`research_dataset_eligible` 与训练候选是两个字段（审计项 A）。  
6. 特征与标签只存权威 ID 与摘要；构建时回读权威行重算（审计项 F、G）。  
7. Outbox 与业务状态同一事务提交。投递失败不把业务回滚成「未发生」，也不把失败记成成功。  
8. 成本账本的预算键是逻辑任务键，不含可随意更换的 `run_id`。

---

## 5. DDL DRAFT

```sql
-- R09 DDL DRAFT
-- NOT FOR PRODUCTION EXECUTION
-- DO NOT copy into db/migration
-- DO NOT edit historical Flyway V1–V26
-- Names are logical. Reconcile with feature/v5-engineering V26 before numbering.

-- ---------- 1. Identity and Consent ----------
-- matching_consent (V13) remains the MATCH projection.
-- New receipts are append-only. Reconfirm inserts a new row.

CREATE TABLE r09_consent_receipt (
  consent_id            VARCHAR(64)  NOT NULL,
  user_id               BIGINT       NOT NULL,
  purpose               VARCHAR(32)  NOT NULL, -- MATCH | PERSONAL_LEARNING | GLOBAL_MODEL_TRAINING
  consent_state         VARCHAR(16)  NOT NULL, -- UNKNOWN | ACTIVE | REVOKED | EXPIRED
  policy_version        VARCHAR(64)  NOT NULL,
  allowed_scopes        JSONB        NOT NULL,
  issued_at             TIMESTAMP(3) NOT NULL,
  effective_at          TIMESTAMP(3) NOT NULL,
  expires_at            TIMESTAMP(3) NULL,
  revoked_at            TIMESTAMP(3) NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  trusted_receipt_digest CHAR(64)    NOT NULL, -- issued by this table's canonical columns
  PRIMARY KEY (consent_id),
  CONSTRAINT ck_r09_consent_purpose CHECK (purpose IN (
    'MATCH', 'PERSONAL_LEARNING', 'GLOBAL_MODEL_TRAINING')),
  CONSTRAINT ck_r09_consent_state CHECK (consent_state IN (
    'UNKNOWN', 'ACTIVE', 'REVOKED', 'EXPIRED'))
);

-- ---------- 2. User Knowledge ----------
-- If engineering V26 already created v5_evidence / v5_claim / v5_knowledge_snapshot,
-- ALTER those tables in a NEW migration. Do not recreate blindly.

CREATE TABLE r09_knowledge_snapshot (
  snapshot_id           VARCHAR(64)  NOT NULL,
  user_id               BIGINT       NOT NULL,
  revision              INTEGER      NOT NULL,
  schema_version        VARCHAR(32)  NOT NULL,
  snapshot_digest       CHAR(64)     NOT NULL,
  confirmation_status   VARCHAR(24)  NOT NULL, -- CONFIRMED | CANDIDATE | REJECTED
  valid_from            TIMESTAMP(3) NOT NULL,
  valid_to              TIMESTAMP(3) NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  source_consent_id     VARCHAR(64)  NOT NULL,
  PRIMARY KEY (snapshot_id),
  CONSTRAINT uq_r09_knowledge_revision UNIQUE (user_id, revision),
  CONSTRAINT ck_r09_knowledge_confirmed CHECK (
    confirmation_status <> 'CONFIRMED' OR source_consent_id IS NOT NULL)
);

-- ---------- 3. Relationship Intelligence ----------
CREATE TABLE r09_relationship_feature_snapshot (
  feature_snapshot_id   VARCHAR(64)  NOT NULL,
  pair_id               VARCHAR(128) NOT NULL,
  purpose               VARCHAR(32)  NOT NULL,
  subject_user_id       BIGINT       NOT NULL,
  counterpart_user_id   BIGINT       NOT NULL,
  direction             VARCHAR(8)   NOT NULL, -- A_TO_B | B_TO_A
  revision_subject      INTEGER      NOT NULL,
  revision_counterpart  INTEGER      NOT NULL,
  feature_as_of         TIMESTAMP(3) NOT NULL,
  available_at          TIMESTAMP(3) NOT NULL,
  decision_at           TIMESTAMP(3) NOT NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  evidence_status       VARCHAR(32)  NOT NULL,
  content_digest        CHAR(64)     NOT NULL,
  feature_definition_version VARCHAR(64) NOT NULL,
  policy_version_subject VARCHAR(64) NOT NULL,
  PRIMARY KEY (feature_snapshot_id),
  CONSTRAINT ck_r09_feature_direction CHECK (direction IN ('A_TO_B', 'B_TO_A')),
  CONSTRAINT ck_r09_feature_time CHECK (feature_as_of <= decision_at AND available_at <= decision_at)
);

-- ---------- 4. Matching Decision ----------
CREATE TABLE r09_matching_run (
  matching_run_id       VARCHAR(64)  NOT NULL,
  pool_scope            VARCHAR(64)  NOT NULL,
  started_at            TIMESTAMP(3) NOT NULL,
  decision_at           TIMESTAMP(3) NOT NULL,
  funnel_config_id      VARCHAR(64)  NOT NULL,
  budget_decision_digest CHAR(64)    NOT NULL,
  aggregation_arm       VARCHAR(32)  NOT NULL,
  graph_mode            VARCHAR(16)  NOT NULL,
  objective_policy      VARCHAR(64)  NOT NULL,
  completeness          VARCHAR(32)  NOT NULL, -- COMPLETE | BOUNDED_APPROXIMATION | INCOMPLETE_NOT_OPTIMUM
  termination_reason    VARCHAR(64)  NOT NULL,
  component_count       INTEGER      NOT NULL,
  publishes_match       BOOLEAN      NOT NULL DEFAULT FALSE,
  synthetic             BOOLEAN      NOT NULL,
  PRIMARY KEY (matching_run_id),
  CONSTRAINT ck_r09_run_publish CHECK (publishes_match = FALSE OR completeness = 'COMPLETE')
);

CREATE TABLE r09_candidate_set (
  candidate_set_id      VARCHAR(64)  NOT NULL,
  matching_run_id       VARCHAR(64)  NOT NULL,
  subject_user_id       BIGINT       NOT NULL,
  member_digest         CHAR(64)     NOT NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (candidate_set_id)
);

CREATE TABLE r09_candidate_member (
  candidate_set_id      VARCHAR(64)  NOT NULL,
  pair_id               VARCHAR(128) NOT NULL,
  stage                 VARCHAR(8)   NOT NULL, -- L0..L4
  kept                  BOOLEAN      NOT NULL,
  drop_reason           VARCHAR(64)  NULL,
  PRIMARY KEY (candidate_set_id, pair_id, stage)
);

CREATE TABLE r09_directional_utility (
  utility_id            VARCHAR(64)  NOT NULL,
  feature_snapshot_id   VARCHAR(64)  NOT NULL,
  direction             VARCHAR(8)   NOT NULL,
  known                 BOOLEAN      NOT NULL,
  utility_value         DOUBLE PRECISION NULL,
  unit                  VARCHAR(32)  NOT NULL DEFAULT 'RESEARCH_RELATIVE_UTILITY',
  PRIMARY KEY (utility_id),
  CONSTRAINT ck_r09_utility_unknown CHECK (
    (known = FALSE AND utility_value IS NULL) OR (known = TRUE AND utility_value IS NOT NULL))
);

CREATE TABLE r09_matching_decision (
  matching_decision_id  VARCHAR(64)  NOT NULL,
  matching_run_id       VARCHAR(64)  NOT NULL,
  pair_id               VARCHAR(128) NOT NULL,
  user_low              BIGINT       NOT NULL,
  user_high             BIGINT       NOT NULL,
  purpose               VARCHAR(32)  NOT NULL,
  selected              BOOLEAN      NOT NULL,
  empty_reason          VARCHAR(64)  NULL,
  aggregation_arm       VARCHAR(32)  NOT NULL,
  policy_version_a      VARCHAR(64)  NOT NULL,
  policy_version_b      VARCHAR(64)  NOT NULL,
  decision_at           TIMESTAMP(3) NOT NULL,
  valid_until           TIMESTAMP(3) NULL,
  completeness          VARCHAR(32)  NOT NULL,
  decision_digest       CHAR(64)     NOT NULL,
  PRIMARY KEY (matching_decision_id),
  CONSTRAINT ck_r09_decision_order CHECK (user_low < user_high),
  CONSTRAINT ck_r09_decision_empty CHECK (selected = TRUE OR empty_reason IS NOT NULL)
);

-- ---------- 5. Interaction and Date ----------
CREATE TABLE r09_invitation_side (
  invitation_id         VARCHAR(64)  NOT NULL,
  matching_decision_id  VARCHAR(64)  NOT NULL,
  subject_user_id       BIGINT       NOT NULL,
  state                 VARCHAR(16)  NOT NULL,
  version               INTEGER      NOT NULL,
  actor_type            VARCHAR(16)  NULL,
  proposal_digest       CHAR(64)     NOT NULL,
  occurred_at           TIMESTAMP(3) NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  idempotency_key       VARCHAR(160) NOT NULL,
  PRIMARY KEY (invitation_id),
  CONSTRAINT uq_r09_invite_idem UNIQUE (idempotency_key),
  CONSTRAINT ck_r09_invite_state CHECK (state IN (
    'NOT_EXPOSED', 'PENDING', 'ACCEPTED', 'DECLINED', 'EXPIRED', 'WITHDRAWN')),
  CONSTRAINT ck_r09_invite_actor CHECK (
    state <> 'ACCEPTED' OR actor_type = 'USER')
);

CREATE TABLE r09_date_plan_version (
  plan_id               VARCHAR(64)  NOT NULL,
  plan_version          INTEGER      NOT NULL,
  matching_decision_id  VARCHAR(64)  NOT NULL,
  feasibility           VARCHAR(24)  NOT NULL,
  hypothetical          BOOLEAN      NOT NULL DEFAULT TRUE,
  plan_digest           CHAR(64)     NOT NULL,
  valid_from            TIMESTAMP(3) NOT NULL,
  valid_to              TIMESTAMP(3) NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (plan_id, plan_version),
  CONSTRAINT ck_r09_date_feas CHECK (feasibility IN (
    'FEASIBLE_CANDIDATE', 'NEEDS_CONFIRMATION', 'UNRESOLVED', 'INFEASIBLE'))
);

CREATE TABLE r09_date_confirmation (
  plan_id               VARCHAR(64)  NOT NULL,
  plan_version          INTEGER      NOT NULL,
  subject_user_id       BIGINT       NOT NULL,
  state                 VARCHAR(24)  NOT NULL, -- CONFIRMED | INVALIDATED
  actor_type            VARCHAR(16)  NOT NULL,
  occurred_at           TIMESTAMP(3) NOT NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  idempotency_key       VARCHAR(160) NOT NULL,
  PRIMARY KEY (plan_id, plan_version, subject_user_id),
  CONSTRAINT ck_r09_date_actor CHECK (actor_type = 'USER')
);

-- ---------- 6 and 7. Learning ----------
CREATE TABLE r09_label_observation (
  label_id              VARCHAR(64)  NOT NULL,
  target_type           VARCHAR(48)  NOT NULL,
  direction             VARCHAR(8)   NULL,
  subject_user_id       BIGINT       NOT NULL,
  pair_id               VARCHAR(128) NOT NULL,
  matching_decision_id  VARCHAR(64)  NOT NULL,
  label_status          VARCHAR(24)  NOT NULL,
  maturity              VARCHAR(16)  NOT NULL,
  label_available_at    TIMESTAMP(3) NOT NULL,
  dataset_relevant      BOOLEAN      NOT NULL,
  reason_code           VARCHAR(64)  NULL,
  source_refs           JSONB        NOT NULL, -- [{type,id,digest}] not a bare decision id
  recorded_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (label_id),
  CONSTRAINT ck_r09_label_status CHECK (label_status IN (
    'POSITIVE', 'NEGATIVE', 'UNKNOWN', 'NOT_EXPOSED', 'NOT_APPLICABLE',
    'IMMATURE', 'CENSORED'))
);

CREATE TABLE r09_learning_sample (
  sample_id             VARCHAR(64)  NOT NULL,
  loop                  VARCHAR(16)  NOT NULL, -- PERSONAL | GLOBAL
  target_type           VARCHAR(48)  NOT NULL,
  direction             VARCHAR(8)   NULL,
  feature_snapshot_id   VARCHAR(64)  NULL,
  pair_feature_snapshot_id VARCHAR(64) NULL, -- required for pair targets
  label_id              VARCHAR(64)  NOT NULL,
  policy_version_subject VARCHAR(64) NOT NULL,
  decision_at           TIMESTAMP(3) NOT NULL,
  feature_as_of         TIMESTAMP(3) NOT NULL,
  label_available_at    TIMESTAMP(3) NOT NULL,
  dataset_build_as_of   TIMESTAMP(3) NOT NULL,
  research_dataset_eligible BOOLEAN  NOT NULL,
  usable_for_training_candidate BOOLEAN NOT NULL DEFAULT FALSE,
  usable_as_training_data BOOLEAN    NOT NULL DEFAULT FALSE,
  exclusion_reason      VARCHAR(64)  NULL,
  sample_digest         CHAR(64)     NOT NULL,
  PRIMARY KEY (sample_id),
  CONSTRAINT ck_r09_sample_loop CHECK (loop IN ('PERSONAL', 'GLOBAL')),
  CONSTRAINT ck_r09_sample_time CHECK (feature_as_of <= decision_at),
  CONSTRAINT ck_r09_sample_training CHECK (usable_as_training_data = FALSE)
);

CREATE TABLE r09_dataset_version (
  dataset_version       VARCHAR(64)  NOT NULL,
  loop                  VARCHAR(16)  NOT NULL,
  member_digest         CHAR(64)     NOT NULL,
  consent_cutoff        TIMESTAMP(3) NOT NULL,
  dataset_build_as_of   TIMESTAMP(3) NOT NULL,
  status                VARCHAR(24)  NOT NULL, -- RESEARCH_ONLY | REBUILD_REQUIRED | SUPERSEDED
  synthetic             BOOLEAN      NOT NULL,
  usable_as_training_data BOOLEAN    NOT NULL DEFAULT FALSE,
  PRIMARY KEY (dataset_version),
  CONSTRAINT ck_r09_dataset_training CHECK (usable_as_training_data = FALSE)
);

CREATE TABLE r09_lineage (
  lineage_id            VARCHAR(64)  NOT NULL,
  dataset_version       VARCHAR(64)  NOT NULL,
  sample_id             VARCHAR(64)  NOT NULL,
  user_id               BIGINT       NOT NULL,
  source_event_id       VARCHAR(64)  NOT NULL,
  feature_snapshot_id   VARCHAR(64)  NOT NULL,
  lineage_digest        CHAR(64)     NOT NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (lineage_id)
);
-- Audit exports page this table. A 500-row file is not a completeness proof.

-- ---------- 8. AI Infrastructure ----------
CREATE TABLE r09_task_budget (
  logical_task_key      VARCHAR(160) NOT NULL, -- no run_id
  budget_limit_tokens   BIGINT       NOT NULL,
  consumed_tokens       BIGINT       NOT NULL DEFAULT 0,
  status                VARCHAR(16)  NOT NULL, -- OPEN | EXHAUSTED | KILLED
  updated_at            TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (logical_task_key)
);

CREATE TABLE r09_model_invocation (
  invocation_id         VARCHAR(64)  NOT NULL,
  logical_task_key      VARCHAR(160) NOT NULL,
  attempt_no            INTEGER      NOT NULL,
  provider              VARCHAR(32)  NOT NULL,
  model_version         VARCHAR(64)  NOT NULL,
  prompt_version        VARCHAR(64)  NOT NULL,
  status                VARCHAR(16)  NOT NULL, -- OK | RETRY | FALLBACK | FAILED | CACHED | KILLED
  input_tokens          INTEGER      NULL,
  output_tokens         INTEGER      NULL,
  cache_hit             BOOLEAN      NOT NULL,
  occurred_at           TIMESTAMP(3) NOT NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (invocation_id),
  CONSTRAINT uq_r09_invocation_attempt UNIQUE (logical_task_key, attempt_no)
);

CREATE TABLE r09_cost_ledger (
  ledger_id             VARCHAR(64)  NOT NULL,
  logical_task_key      VARCHAR(160) NOT NULL,
  invocation_id         VARCHAR(64)  NULL,
  currency              CHAR(3)      NOT NULL,
  amount                NUMERIC(12,4) NOT NULL,
  price_status          VARCHAR(16)  NOT NULL, -- QUOTED | UNAVAILABLE
  recorded_at           TIMESTAMP(3) NOT NULL,
  PRIMARY KEY (ledger_id)
);

CREATE TABLE r09_outbox (
  outbox_id             VARCHAR(64)  NOT NULL,
  aggregate_type        VARCHAR(32)  NOT NULL,
  aggregate_id          VARCHAR(64)  NOT NULL,
  aggregate_version     INTEGER      NOT NULL,
  event_type            VARCHAR(64)  NOT NULL,
  payload_digest        CHAR(64)     NOT NULL,
  committed_status      VARCHAR(24)  NOT NULL, -- COMMITTED_EVENT only after txn
  occurred_at           TIMESTAMP(3) NOT NULL,
  recorded_at           TIMESTAMP(3) NOT NULL,
  published_at          TIMESTAMP(3) NULL,
  PRIMARY KEY (outbox_id),
  CONSTRAINT uq_r09_outbox_version UNIQUE (aggregate_type, aggregate_id, aggregate_version, event_type)
);
```

草案里的 `usable_as_training_data` 检查约束固定为 false，用来防止本阶段误写入。R10 在训练门禁单独通过后，用新 migration 放宽该约束，而不是修改本草案所对应的历史文件。

索引、分区与保留期在物理设计阶段再定。`OPEN_DECISION`：是否按 `decision_at` 月分区；血缘与 Outbox 的保留期；特征快照大字段放列还是放外部对象并只在库内保存摘要。

---

## 6. 派生存储

| 存储 | 允许 | 禁止 |
| --- | --- | --- |
| PostgreSQL | 全部权威状态 | 把 Redis 回写当成提交 |
| Qdrant / `vector_sync` | 由快照摘要驱动的可重建向量 | 作为已确认事实或同意的来源 |
| Redis | 缓存与限流 | 作为匹配、同意、反馈、样本的唯一副本 |
| 对象存储 | 模型工件、导出、冻结研究包 | 用上传成功代替数据集版本行 |

关系缓存键见匹配设计。缓存行可以丢。决策行不可只存在于缓存。

## Gate

本草案未执行。生产库、生产 Qdrant、生产 `match` 发布路径不在本轮写入。`publishesMatch=false`。Production Release=`NO-GO`。
