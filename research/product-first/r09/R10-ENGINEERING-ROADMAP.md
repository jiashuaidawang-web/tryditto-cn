# R10 Engineering Roadmap

版本：`r10-engineering-roadmap-0.1`  
原则：按完整产品流程纵向切片；不搞几十个无业务价值小阶段。  
起点：**不盲目续 plans/v5 旧 M02**；先 R10-M0。

```mermaid
flowchart TD
  M0[R10-M0 架构同步与安全再基线] --> M1[账户资格授权]
  M1 --> M2[Onboarding 可信知识]
  M2 --> M3[Message Ditto 增量]
  M2 --> M4[发现与双向推理]
  M3 --> M4
  M4 --> M5[方向效用与个人策略]
  M5 --> M6[全局匹配]
  M6 --> M7[邀请双方确认]
  M7 --> M8[约会与互动]
  M8 --> M9[个人学习]
  M9 --> M10[全局数据沉淀]
  M7 --> M11[运营评价]
  M9 --> M11
  M10 --> M11
  M11 --> M12[完整 MVP 验收]
  M12 --> M13[受控真实用户]
```

## 里程碑卡

### R10-M0 架构同步与安全再基线
- 价值：工程与 R08-B/R09 对齐，防错误开工  
- 复用：plans/v5、ModelGateway、规则  
- 新增：导入 R09 索引到 plans；扩展 ACCEPTANCE；状态机叙事替换「ready for M02」  
- DB/API/FE：无生产行为变更（或仅文档）  
- 测试：文档链接检查；模式 fail-closed 回归  
- 安全：保持 NO-GO / LEGACY_ONLY  
- 退出：负责人批准首包完成；下一里程碑明确

### R10-M1 账户 / 资格 / 授权
- 价值：合法可服务用户  
- 复用：Auth、Consent、V13  
- 新增：三用途同意+权威回执  
- DB：consent_grant/receipt V27+  
- API/FE：多用途 consent 页  
- 验收：缺同意不可入池；撤回即时

### R10-M2 Onboarding 可信知识
- 价值：匹配输入可信  
- 复用：Onboarding、V26  
- 新增：Evidence→Claim→Confirm→Snapshot 消费者  
- 验收：未确认不入配

### R10-M3 Message Ditto 增量
- 价值：持续理解  
- 新增：有界 Agent/WF、提案  
- 验收：预算内；无直接写权威

### R10-M4 候选发现 + 双向推理
- 价值：关系发现  
- 复用：Recall 思想、C1/C3 合同  
- 新增：L0–L4 服务、E0/E1、Validator  
- 验收：召回≠推荐；UNKNOWN 保护

### R10-M5 方向效用 + 个人策略
- 价值：个性化决策输入  
- 复用：B05-01 合同  
- 新增：Policy/Utility 版本化  
- 验收：P 权重不伪称为最优

### R10-M6 全局匹配
- 价值：约束下分配  
- 新增：隔离求解、分量、可终止、全量候选历史  
- 验收：无默认 Top-800；空匹配；解校验

### R10-M7 邀请双方确认
- 价值：真实意愿  
- 新增：Invitation SM、DeliveryGate  
- 验收：禁模型代接受；expected_bind

### R10-M8 约会与互动
- 价值：走向真实见面  
- 新增：Date SM、重确认  
- 验收：变更重确认；取消释放

### R10-M9 个人学习
- 价值：越用越懂  
- 新增：Memory/Hypothesis/Confirm  
- 验收：R09-16…24 相关测试

### R10-M10 全局数据沉淀
- 价值：飞轮数据（仍不训练）  
- 新增：样本/标签/lineage/数据集版本  
- 验收：R09-26…37；usableAsTrainingData 默认 false

### R10-M11 运营评价
- 价值：可运营可控成本  
- 新增：Admin 审计、成本、举报、gates API  
- 验收：ledger 可见；门禁只读真实状态

### R10-M12 完整 MVP 验收
- 价值：闭环可演示且机制门禁过  
- 验收：合成+集成全绿；语义/效果门仍按真实状态显示

### R10-M13 受控真实用户
- 价值：Product Effectiveness 证据  
- 前置：合规+语义策略；另立协议  
- 验收：NOT_RUN→有报告；仍可能 NO-GO 直至发布标准

每卡详细依赖见 [R10-MILESTONE-DEPENDENCIES.md](R10-MILESTONE-DEPENDENCIES.md)。
