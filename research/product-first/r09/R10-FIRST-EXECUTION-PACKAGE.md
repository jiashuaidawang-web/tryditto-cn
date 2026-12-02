# R10 First Execution Package

版本：`r10-first-execution-package-0.1`  
状态：**NOT EXECUTED in R09** — 待 ChatGPT 审查 + 负责人确认后进入 R10。

## 1. 起点判定（实查）

| 项 | 事实 |
| --- | --- |
| 工程分支 | `feature/v5-engineering` @ `5e2f0e23a01995908a1ee68d0f6decdfde72410b`（远端存在） |
| 相对 v4 | 仅 M00/M01 脚手架 commit |
| M00 | 控制面完成 |
| M01 | Gateway/Consent 页/V26/Knowledge stub 完成；**consumers empty** |
| plans 叙事 | 「ready for M02」—— **R09 否决盲目续作** |

**首包选择：R10-M0「R09 Architecture Sync & Safety Rebaseline」**，不是旧 M02 知识确认大功能（该能力归 R10-M2，且须吸收 R08-B 合同）。

## 2. 业务 / 技术目标

1. 把 R09 设计索引与门禁状态同步进工程控制面 `plans/v5/`。  
2. 修正 PROJECT-STATUS：下一里程碑 = R10-M0 完成确认后的 R10-M1，而非未再基线的 M02；并写明 ACCEPTANCE 仍可能写 scaffold In progress ≠ 产品完成。  
3. ACCEPTANCE-MATRIX 并入 R08-B 门禁与 R09-01…50（含 A–L 来源说明、V26 冲突、CI 缺口）。  
4. 记录 OD-08：知识表与 shadow V26 的版本号和解方案（设计笔记即可；本包可不执行 migration）。  
5. 记录是否将 `feature/v5-engineering` 纳入 `v4-ci.yml` 触发器（R09-47）；本包可只写决策，改 workflow 需另批。  
6. 回归确认：`LEGACY_ONLY`、V5_PILOT fail-closed、ModelGateway paid kill、冻结求解器未改。  
7. **不**启用匹配、**不**付费调用、**不**训练、**不**迁生产 DB。

## 3. 起始分支与安全同步

- 工作分支：自 `feature/v5-engineering` 切 `feature/v5-r10-m0-rebaseline`（名称 OPEN）。  
- 只读同步 research 文档路径指针；不改 `research/product-first/r08-b/reports` 冻结结论。  
- 遵守 AGENTS.md / v5-safety-gates。

## 4. 涉及文件（预期）

- `plans/v5/PROJECT-STATUS.md`  
- `plans/v5/ACCEPTANCE-MATRIX.md`  
- `plans/v5/MASTER-PLAN.md` / `TASK-DEPENDENCIES.md`  
- `plans/v5/RESEARCH-BACKLOG.md`（指针 R09）  
- 可选：`plans/v5/adr/` 增加指向 `research/product-first/r09/R09-TECHNOLOGY-DECISIONS.md`  
- 测试：既有 `ProductIntegrationModeTest`、`ModelGatewayTest`、`KnowledgeTrustTest` 回归  

**无强制 DB migration**；若仅文档则零 schema。

## 5. 完成标准

- [ ] STATUS 明确 R08-B CLOSED_WITH_LIMITATIONS 与三门禁  
- [ ] 下一执行指向 R10-M1（账户/授权）或经批准的 M2，但须引用 R09 知识合同  
- [ ] ACCEPTANCE 含 publishesMatch=false 等  
- [ ] 上述测试通过  
- [ ] 无生产匹配开关被打开  
- [ ] ChatGPT 审查意见已处理或记录 OPEN  

## 6. 明确不做

大规模知识消费者实现、Message Ditto、求解器、训练、合并 master、强推、付费实验。
