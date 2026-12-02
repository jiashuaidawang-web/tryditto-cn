# B06-01 Experiment Protocol — Personal Learning Loop

日期：`2026-12-02`  
runId：`b06-01-20261202T100000Z`  
基线：`df9558a046d1bd5c55f395e21bdfd22ae0719419`  
外部模型调用硬上限：`0`（实际：`0`）

## 目标

验证如何基于经授权的匹配事件、反馈与用户确认，形成可治理的 Personal Learning Loop：事件记忆 → 偏好假设 → 确认 → 知识版本 →（可选）策略提案 → 下一轮合成排序。

## 非目标

- 不保存为「历史聊天归档」而学。
- 不按匹配成败自动给画像打分。
- 不训练正式 ML 模型。
- 不修改生产代码、不启用生产 V4、不续 M02。
- 不信任 B05-03 的 `confirmed=true` / `allZeroPass=true` / `lineageComplete=true`。

## 研究假设（待验证，不预先宣布成立）

| ID | 假设 |
| --- | --- |
| H1 | 事件记忆可保留经历且不擅自改长期偏好 |
| H2 | 具体反馈+确认可产生版本化知识增量 |
| H3 | 确认前假设不得进入可信知识 |
| H4 | 个人学习受本人独立用途授权约束 |
| H5 | 确认后的知识可改变下一轮合成排序 |
| H6 | 策略调整可独立于知识更新研究 |
| H7 | 增量更新/缓存失效/澄清可形成有界成本机制 |
| H8 | 撤回/纠正/重复/乱序不会造成不可恢复污染 |

## 研究臂

| 臂 | 行为 |
| --- | --- |
| L0_STATIC | 初始知识+初始策略，不更新 |
| L1_MEMORY | 记录事件记忆；长期知识与策略不变 |
| L2_CONFIRMED_KNOWLEDGE | 确认后更新知识；固定策略重算 |
| L2_POLICY_PROPOSAL | 在确认知识上提出有界策略权重提案（合成批准，不写生产） |

## 夹具

- B05-03 历史 108 事件 + 4 反馈：仅诊断对账，默认 `HISTORICAL_UNVERIFIED` 隔离。
- 独立合成轨迹 10 条（每条 3–5 周期），与历史诊断严格区分。
- 全部 `synthetic=true`，`usableAsTrainingData=false`。

## 执行

模块：`research/product-first/r08-b/src/learning_b06/`  
产物：`datasets/b06-01/runs/b06-01-20261202T100000Z/`

```bash
cd research/product-first/r08-b && PYTHONPATH=src python -c "from learning_b06.execute_b06_01 import main; main()"
```

## Gate

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
