# R09 Model Gateway and Cost

版本：`r09-model-gateway-and-cost-0.1`  
现状：`cn.aiditto.gateway.ModelGateway`（M01）= purpose allowlist + paid kill switch，**非**完整账本。

## 1. 目标能力

Provider / Model / Version / Task Routing / Prompt Version / Request&Token Budget / Experiment Family Budget / Retry / Circuit Breaker / Rate Limit / Cache / Kill Switch / Fallback / Cost Ledger / 数据最小化 / 供应商边界。

未验证模型不得自动转生产。Hy4/Claude/LongCat/DeepSeek = **候选证据**。

## 2. 路由层 R0–R4

| 层 | 任务 | 费用 |
| --- | --- | --- |
| R0 | 资格、SM、全局匹配 | 无生成费 |
| R1 | Embedding 增量 | 基础设施 |
| R2 | 增量知识、E1、简单反馈 | 主成本 |
| R3 | 冲突知识、困难关系 | 按需 |
| R4 | E2/E3/E4、诊断 | 非默认 |

## 3. 预算与禁止项

- 记账键 = **逻辑任务 ID**（如 `cycleId+stage+pairId+promptVersion`），不是裸 `runId`。  
- **禁止新 runId 重置逻辑任务预算**。  
- 区分：输入/输出/Reasoning tokens；真实价格 vs 免费额度；失败/重复/缓存复用。  
- 管理接口：查询累计、冻结家族预算、紧急 Kill。

## 4. 演进路径（相对 M01）

1. 扩展 `ModelTask` 枚举与 allowlist。  
2. `token_budget_ledger` 表 + 同步扣减。  
3. 缓存键对齐关系推理合同。  
4. CB + 限流 + fallback 模型（显式降级声明）。  
5. 成本仪表盘 API（Admin）。

## 5. 成本规模假设（标注未测）

档案 1 万参与、每用户 10 名进 LLM、去重 40%、复用 50% → ~¥282/周 **控件算术 `UNVERIFIED`**，不含聊天/知识提取/约会/思考 token/服务器。  
R10 需参数化计算器 + 实测校准，不得把免费额度当生产价格。

## 6. 安全

Prompt injection 防护；工具权限；输入最小化；密钥不入库明文；供应商边界（数据不得用于其训练 — 合同层 `OPEN_DECISION`）。
