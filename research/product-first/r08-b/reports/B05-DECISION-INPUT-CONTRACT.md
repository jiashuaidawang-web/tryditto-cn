# B05 Decision Input Contract

版本：`b05-decision-input-contract-0.1`  
日期：`2026-12-02`  
状态：`RESEARCH_CONTRACT` / 效用公式与策略权重 `UNVERIFIED`  
本轮外部模型调用：`0`。本文件定义 B05 允许读入的研究输入，不执行决策。

## 1. 允许读入

| 输入 | 来源 | 允许用法 |
| --- | --- | --- |
| 资格收据 | Eligibility Gate，独立于模型 | 硬过滤；失败则候选不进效用 |
| 证据验证状态 | Evidence Validator | 未验证证据不得充当已证实关系 |
| 五维关系证据指针 | B04 `RelationshipFeatureSnapshot` | 效用特征候选 |
| 决策时快照修订 | 双方 `snapshotRevision` | 绑定 DirectionalUtility |
| 漏斗去留 | L0–L4 `CandidateDecision` | 保留未入选集合 |
| 冻结合成样例 | `datasets/b05-inputs/` | 合同审查；`usableAsTrainingData=false` |

B04 exact 表（E0 27/48，Hy4 Flash E1/E2/E1+E3/E1+E3+E4 均为 30/48，E3/E4 增益 0）只作为架构限制说明。这些分数不是 B05 的效用，也不是概率。

## 2. 方向效用（B05-01 研究对象）

`U(A→B)`：在当前可信知识下，B 对 A 的预期关系价值。`U(B→A)` 反向定义。二者分开存储。

待比较聚合，全部 `UNVERIFIED`，未锁定：

| arm | 研究定义 | 未知时 |
| --- | --- | --- |
| `ARITHMETIC` | `(u+v)/2` | 结果 `UNDEFINED` |
| `GEOMETRIC` | `sqrt(u*v)`，两侧已知且非负 | 结果 `UNDEFINED` |
| `HARMONIC` | 两侧已知且非零时 `2uv/(u+v)` | 结果 `UNDEFINED` |
| `MIN` | `min(u,v)` | 结果 `UNDEFINED` |
| `IMBALANCE_PENALTY` | 任一聚合减去非负的 `λ * abs(u-v)` | 结果 `UNDEFINED`；`λ` 未设定 |

档案互动控件在调和平均的零和分支上显示 0。该控件默认不采纳。未知保持 `known=false`、`value=null`，不记 0，不记 100。

硬边界冲突由 Eligibility Gate 否决，权重、聚合与惩罚项不能把它加回候选集。

效用是 `RESEARCH_RELATIVE_UTILITY`。它不是人格价值，不是 `P(success)`，不是生产分。

档案示意（仅解释不平衡，不是实验结果）：95/30 的算术 62.5、几何约 53.4、调和约 45.6、最小 30。82/85 与 70/72 只说明「双向平衡」这一研究动机。

## 3. 个人策略（示意权重，未锁定）

| 策略 | 意图 | 相似 | 互补 | 偏好 | 兼容 | 共同机会 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| P1 偏好满足 | 已表达偏好优先 | 20 | 15 | 45 | 15 | 5 |
| P2 相似共鸣 | 共同点优先 | 40 | 10 | 20 | 20 | 10 |
| P3 互补成长 | 角色互补优先 | 10 | 35 | 15 | 15 | 25 |
| P4 探索发现 | 允许范围内探索 | 15 | 20 | 15 | 20 | 30 |

状态：`ILLUSTRATIVE_NOT_LOCKED`。策略可随已确认反馈提案变化；用户声明的边界始终优先于学习权重。P4 的探索不扩大到未授权范围。

## 4. 全局决策读入（B05-02 尚未执行）

研究目标形式：在通过资格门禁的边集上，最大化 `sum x_ij * W_ij`。`W_ij` 是某一聚合臂的研究权重，`x_ij` 表示本轮是否选择。同时读入容量、最低质量、邀请状态、重复限制、等待时间与双方个人策略。

允许 `selected=false` 与「本轮暂无足够合适的匹配」。档案六人图是原图示意，不是已验证的求解器输出。

生产 `MatchingSolver` 与 `Blossom` 不在本输入合同的修改范围内。一般图最大权匹配只作为合成实验候选。

## 5. 未来 B05 输出若要成立，必须带上

| 字段 | 要求 |
| --- | --- |
| `aggregationArm` | 五臂之一，或显式 `UNDEFINED` |
| `policyVersion` | 权重状态仍为示意时必须标明 |
| `funnelConfigId` | 不得把 100k→5k→300→30→10 写成锁定配额 |
| `emptyReason` | 空匹配必填 |
| `publishesMatch` | 在单独放行前保持 false |

本轮没有这样的输出文件。

## Gate

| gate | status |
| --- | --- |
| publishesMatch | false |
| finalRecommendation | false |
| formula locked | false |
| optimizer executed | false |

`publishesMatch=false`. `finalRecommendation=false`.
