# R09 Agent and Workflow Architecture

版本：`r09-agent-and-workflow-architecture-0.1`  
原则：不强行全 Agent；User Agent ≠ 常驻 LLM；默认工作流 + 状态机 + 工具。

## 1. 能力选型矩阵

| 能力 | Agent | Workflow | 业务服务 | 规则引擎 | 检索 | 图优化 | 未来 ML |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Onboarding 结构化映射 | | △ | ✓ | ✓ | | | |
| 自由文本 Claim 提取 | | ✓ | ✓ | | | | |
| Message Ditto | ✓ 有界 | ✓ | ✓ | | △ | | |
| 资格/边界 | | | ✓ | ✓ | | | |
| L2 召回 | | ✓ | ✓ | | ✓ | | |
| E0 | | | ✓ | ✓ | | | |
| E1 双向推理 | | ✓ | ✓ | | | | |
| E3 约会建议（可选） | △ | ✓ | ✓ | | | | |
| 效用/策略 | | | ✓ | ✓ | | | △ |
| 全局匹配 | | ✓ job | ✓ | | | ✓ | |
| 邀请/约会 SM | | | ✓ SM | ✓ | | | |
| 反馈理解 | | ✓ | ✓ | | | | |
| 主动澄清 | △ | ✓ | ✓ | | | | |
| 个人确认学习 | | ✓ | ✓ | | | | |
| 全局训练 | | 批处理 | | | | | ✓ |

## 2. User Agent 架构

```mermaid
flowchart TB
  subgraph UA[Logical User Agent - Persistent State]
    P[Persona]
    T[Taste]
    B[Boundary]
    I[Intent]
    V[Voice]
    M[Memory]
  end
  OB[Onboarding WF] --> UK[Knowledge Services]
  MD[Message Ditto Agent] --> UK
  FB[Feedback WF] --> UK
  UK --> UA
  UA --> Snap[Versioned Snapshot]
  Snap --> Match[Matching Consumers]
```

运行时：事件驱动加载快照；**无**每用户常驻模型进程。

## 3. 关键工作流

### Message Ditto Agent
- 目标：有界对话采集证据与澄清，产出 **提案** 非直接事实。  
- 工具：白名单（写 draft claim、读本人快照、禁止匹配发布）。  
- 结构化输出 + 服务端校验。  
- 轮次/token 预算；Kill Switch。

### 知识提取工作流
Evidence → 候选 Claim → Verification → 用户确认 → Snapshot CAS。

### 双向推理工作流
装载双快照 → E0 →（可选合并）E1 → Validator → FeatureSnapshot。不默认串行 E2–E4。

### 反馈理解工作流
解析反馈 → 事件合同 → 假设提案；不写死偏好。

### 主动澄清
确定性优先；LLM 可选；结果仍待确认。

## 4. 平台组件

Prompt Registry、Task State Store、Eval hooks、权限化 Tool Router、人工/用户确认闸门、Model Gateway 集成。

## 5. 禁止

- User Agent 无限对话。  
- Agent 直接 `publishesMatch`。  
- 工具越权读写他户知识。  
- 把模拟文本写入真实 Memory。
