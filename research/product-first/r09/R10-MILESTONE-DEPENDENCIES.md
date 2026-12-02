# R10 Milestone Dependencies

版本：`r10-milestone-dependencies-0.1`

```mermaid
flowchart LR
  M0 --> M1 --> M2
  M2 --> M3
  M2 --> M4
  M3 --> M4
  M1 --> M4
  M4 --> M5 --> M6 --> M7 --> M8
  M8 --> M9
  M6 --> M10
  M9 --> M10
  M7 --> M11
  M9 --> M11
  M10 --> M11
  M11 --> M12 --> M13
```

## 关键路径

`M0 → M1 → M2 → M4 → M5 → M6 → M7 → M8 → M9 → M12`

并行：`M3`（依赖 M2）、`M10`（依赖 M6 决策历史 + M9 事件质量）、`M11`（可早期只读骨架，完整依赖 M7+）。

## 硬前置

| 里程碑 | 前置 |
| --- | --- |
| M4 | M1 同意回执 + M2 快照 |
| M6 | M5 合法边；求解器设计评审通过 |
| M7 | M6 selected + Delivery 合同 |
| M9 | M8 或至少 Committed Feedback 路径 |
| M10 | R09-10 候选历史；Consent GLOBAL 采集 |
| M13 | M12 + 合规 + 语义策略决议 |

## 门禁依赖

- Semantic Accuracy：可并行专项，不阻塞 M0–M11 工程，但阻塞「语义已解决」宣称与部分发布。  
- Product Effectiveness：M13。  
- Production Release：全部关键 R09-01…45 子集 + 负责人 GO。
