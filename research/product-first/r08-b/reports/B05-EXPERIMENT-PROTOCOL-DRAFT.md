# B05 Experiment Protocol Draft

版本：`b05-experiment-protocol-draft-0.2`  
日期：`2026-12-02`  
状态：`B05-01_EXECUTED` / `B05-02_NOT_EXECUTED` / `B05-03_NOT_EXECUTED`  
B05-01 已批准并离线执行（见 `B05-01-EXPERIMENT-PROTOCOL.md`，run `b05-01-20261202T040000Z`）。B05-02/B05-03 仍未批准执行。本轮外部模型调用：`0`。  
不修改生产 Java，不改 `WeekRunner`、`Scorer`、`MatchingSolver`、`Blossom`，不改历史 Flyway 与已冻结 B04 运行产物。

```
{
  "approvedForExecution": {"B05-01": true, "B05-02": false, "B05-03": false},
  "externalModelCallsThisRound": 0,
  "formalB05OptimizerExecution": false,
  "b06Experiments": false,
  "modelTraining": false,
  "productionCodeChanges": false,
  "arms": ["B05-01", "B05-02", "B05-03"],
  "imbalanceLambdaExecuted": 0.25,
  "defaultArmCandidate": "HARMONIC"
}
```

## 1. 共同控制

| 项 | 草案 |
| --- | --- |
| 输入 | `datasets/b05-inputs/` 的合成研究清单；后续规模实验须另冻结人口并保持 `synthetic=true` |
| 标签 | 遵守反馈与标签合同；未曝光、未回复、时间冲突默认不是关系负样本 |
| 未知效用 | `UNDEFINED`，不填 0/100 |
| 硬边界 | 资格失败不可被权重救回 |
| 空匹配 | 合法结果，计入覆盖与等待，不记为失败配对 |
| 模型调用 | 三臂默认 0 次外部模型；关系特征使用已冻结指针或合成规则特征 |
| 成功声明 | 协议跑完也只证明合成机制可运行 |

预注册问题在执行批准前可以改。执行开始后不改臂、不改规模、不把开发结果写成 Holdout。

## 2. B05-01 方向效用与个人策略

| 项 | 草案 |
| --- | --- |
| 问题 | 不平衡时，哪一种聚合更符合「单侧低效用应被惩罚」这一研究动机；个人策略是否只改变特征权重 |
| 臂 | `ARITHMETIC`、`GEOMETRIC`、`HARMONIC`、`MIN`、`IMBALANCE_PENALTY`（`λ` 执行前单列，本草案不设数值） |
| 策略 | P1–P4 权重保持档案示意，状态 `ILLUSTRATIVE_NOT_LOCKED` |
| 合成夹具 | 至少覆盖：双侧已知且平衡、双侧已知且极端不平衡、单侧未知、硬边界否决 |
| 记录 | 每对输出两方向效用、`known`、所选臂、聚合结果或 `UNDEFINED`、是否被资格门剔除 |
| 不做 | 不把聚合结果写成概率；不更新用户知识；不调用 LLM |

判定只比较臂之间的排序差异与否决是否被保持。不设生产公式胜者。

## 3. B05-02 一般图匹配

| 项 | 草案 |
| --- | --- |
| 问题 | 在资格边集上，容量、最低质量与空匹配是否得到遵守 |
| 规模 | 合成 `N=100`、`1000`、`10000`；三档都跑，不从大档回填小档结论 |
| 图 | 一般图，不假设二分图 |
| 目标候选 | 最大权匹配；研究候选包含档案点名的 Blossom。实现放在隔离研究代码，不改生产求解器 |
| 约束候选 | 每用户容量、最低 `W_ij`、已邀请/重复限制、等待时间、双方策略版本 |
| 必须报告 | 选中边数、空匹配人数、约束违反数、与穷举 oracle 的差异（仅 N 小到可穷举时）、运行时 |
| 不做 | 不为填满配对而降低质量阈值；不把档案六人图当作求解结果 |

`W_ij` 来自 B05-01 的一个预先指定臂。臂的指定属于执行批准单，不属于本草案的锁定。

## 4. B05-03 邀请 / 确认 / 约会 / 取消 / 撤回

状态研究集合：

`UNEXPOSED`、`INVITED`、`ACCEPTED_WAITING`、`MUTUAL_ACCEPTED`、`DECLINED`、`NO_REPLY`、`TIMEOUT`、`WITHDRAWN`、`DATE_PROPOSED`、`DATE_CONFIRMED`、`CANCELLED`、`DATE_COMPLETED`、`MEET_AGAIN_RECORDED`

| 事件 | 允许的后继 | 标签合同 |
| --- | --- | --- |
| invite | `INVITED` | 产生 `MatchExposureEvent` 后才有邀请 |
| accept（仅一侧） | `ACCEPTED_WAITING` | `ONE_SIDED_ACCEPT` |
| accept（两侧） | `MUTUAL_ACCEPTED` | `MUTUAL_ACCEPT` |
| reject | `DECLINED` | 仅拒绝方 `ONE_SIDED_REJECT` |
| no reply / timeout | `NO_REPLY` / `TIMEOUT` | 非关系负样本 |
| withdraw | `WITHDRAWN` | 非关系负样本；随后资格重查 |
| propose / confirm date | `DATE_PROPOSED` / `DATE_CONFIRMED` | 仍非真实见面 |
| cancel | `CANCELLED` | `reasonClass` 必填；`TIME_FEASIBILITY` 不是关系负样本 |
| complete | `DATE_COMPLETED` | 不自动写成再见面意愿 |
| meet-again | `MEET_AGAIN_RECORDED` | 按方向写愿意或不愿意 |

同一 `idempotencyKey` 的重复事件不产生第二次转移。研究要求记录 CAS 版本冲突；本草案不实现存储。合成工具调用标记 `synthetic=true`。

## 5. 执行前仍缺的批准项

| 项 | 现状 |
| --- | --- |
| 执行批准 | 无 |
| `λ` 与最低质量阈值 | 未设 |
| 100/1000/10000 的合成人口冻结包 | 未建；现有清单只含手写夹具 |
| 独立审计与预算 | 未开 |
| B06 | 不在本协议内 |

## Gate

| gate | status |
| --- | --- |
| publishesMatch | false |
| finalRecommendation | false |
| protocol executed | false |
| Production Release | NO-GO |

`publishesMatch=false`. `finalRecommendation=false`.
