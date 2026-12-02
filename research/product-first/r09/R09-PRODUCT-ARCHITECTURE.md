# R09 Product Architecture

版本：`r09-product-architecture-0.1`  
证据：R01（原版可观察）、plans/v5 PRODUCT-SCOPE、学习飞轮档案（V5 设计）、R08-B 合同。

## 1. 产品功能地图

```mermaid
mindmap
  root((Ditto V5))
    账户与资格
      注册登录
      年龄资格
      账号限制
    隐私授权
      MATCH
      PERSONAL_LEARNING
      GLOBAL_MODEL_TRAINING
      撤回与删除
    认识用户
      Onboarding
      知识查看纠正
      Message Ditto
    匹配
      目的与意愿
      周期参与
      发现与推理
      结果与空匹配
    关系推进
      邀请
      双方确认
      约会建议安排重确认
      取消撤回
    学习
      互动反馈
      个人学习
      全局数据沉淀
    治理
      历史记录
      举报拉黑
      运营审计
      模型与成本
      研究评价
```

## 2. 范围分层

| 层 | 必须含完整闭环？ | 内容 |
| --- | --- | --- |
| **MVP** | 是 | 身份资格、三用途授权（至少 MATCH+PERSONAL；GLOBAL 可先采集同意）、Onboarding 可信知识、Message Ditto 有界、漏斗+双向推理+效用+全局匹配、邀请双确认、约会建议/确认、反馈、个人学习确认、**学习数据沉淀**、举报拉黑、最小运营与成本可视、门禁保持 NO-GO 直至验收 |
| **后续** | — | C2 策略、Admin SPA、真短信、Redis、POI 可行性、Shadow 评价、擦除外部 DONE |
| **未来训练** | — | DMM S3/S4、正式 Holdout 后的模型晋升、受控 bandit |

学习数据沉淀 **不可推迟到训练阶段才建表**。

## 3. 完整用户旅程 × 系统映射

| 步骤 | 页面 | API（逻辑） | 领域服务 | 事件 | DB 域 | 智能 | 状态 | 安全门 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 注册 | 登录 | Auth | Identity | UserRegistered | Identity | — | ACTIVE? | 年龄 |
| Onboarding | 问卷流 | Onboarding | Onboarding→Evidence | EvidenceCaptured | Knowledge | 映射 | IN_PROGRESS | 最小化 |
| 知识确认 | 知识页 | Knowledge | ConfirmClaim | SnapshotCommitted | Knowledge | User | CONFIRMED | 未确认不用 |
| 授权 | Consent | Consent | ConsentGrant | ConsentGranted/Revoked | Consent | — | GRANTED | fail-closed |
| 周期 | 首页/状态 | Matching | Enroll | CycleJoined | Matching | — | IN_POOL | 资格重查 |
| 发现 | 进度 | Matching async | L0–L3 | CandidateDecisions | Rel/Match | Rel | DISCOVERING | 边界/拉黑 |
| 双向推理 | 进度 | async | L4 E0/E1 | FeatureSnapshot | Rel | Rel | REASONING | EvidenceValidator |
| 效用/策略 | — | — | Utility | UtilityComputed | Match | Decision | — | UNKNOWN 保护 |
| 全局匹配 | — | — | Optimizer | MatchingDecisionCommitted | Match | Decision | MATCHED/EMPTY | 合法边 |
| 交付 | 结果卡 | Matching | DeliveryGate | Exposed | Match | Decision | DELIVERED | 重验 |
| 邀请 | 邀请页 | Invitation | InviteSM | Invitation* | Interaction | — | PENDING… | 人接受 |
| 双接受 | 双方页 | Invitation | Accept | MutualAccepted | Interaction | — | MUTUAL | 禁模型代接受 |
| 约会 | 约会页 | Date | DateSM | Date* | Interaction | Date Intel 可选 | CONFIRMED | 重确认 |
| 互动后反馈 | 反馈页 | Feedback | Record | FeedbackCommitted | Interaction | 理解工作流 | COMMITTED | 主体绑定 |
| 个人学习 | 提案页 | Personal Learning | Hypothesis | KnowledgeProposed | Personal | Learning | AWAITING | digest |
| 下一轮 | 首页 | — | — | — | — | — | — | 新快照 |

## 4. 异常旅程（必须）

| 场景 | 产品行为 | 系统要点 |
| --- | --- | --- |
| 无匹配 | 解释+等待/下周期 | emptyReason 持久化；非失败 |
| 单侧拒绝 | 容量释放；对端态更新 | 方向事件；不写对端偏好 |
| 无回复 | 超时策略 | 幂等超时任务 |
| 取消/撤回 | 预留释放；下游作废 | CAS；Rejected Attempt 分离 |
| 知识纠正 | 新 revision | 旧确认不覆盖新知 |
| 账号限制 | 移出池 | L0/L1 |
| 授权过期/撤回 | 立即停止新消费 | 决策前重查 |
| 删除请求 | 擦除流程 | 训练集重建标记 |

## 5. 证据边界

- Onboarding 步骤深度等：`ORIGINAL_PRODUCT_EVIDENCE`（R01）。  
- 闭环与四引擎：`V5_AUTONOMOUS_DESIGN`。  
- 漏斗数量示例：`UNVERIFIED_SUGGESTION` / 研究配置。  
- B05/B06 状态机可运行：`RUN_EXPERIMENT`（合成）。
