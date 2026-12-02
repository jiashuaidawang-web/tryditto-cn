# B06-01 Multi-Round Learning Report

runId：`b06-01-20261202T100000Z`

## 轨迹覆盖（10 条）

| trajectoryId | 主题 |
| --- | --- |
| traj_comm_pref | 逐步确认沟通偏好 + 策略提案 |
| traj_complement | 逐步确认互补体验偏好 |
| traj_positive_no_reason | 正向结果无具体原因 |
| traj_negative_no_reason | 负向结果无具体原因 |
| traj_time_conflict | 时间冲突 |
| traj_one_sided | 单方反馈 / 超时 / 未曝光 |
| traj_reject_hypothesis | 用户拒绝系统假设 |
| traj_revise_preference | 修改已确认偏好 |
| traj_revoke_consent | 撤回学习授权 |
| traj_stable | 稳定偏好用户 |

每条 3–5 周期：Onboarding 快照 → 候选 → 事件 → 反馈 → 假设 → 确认/拒绝 → 新快照 → 再排序。

## L0 / L1 / L2 对照（合成）

以 `learn_u01` 周期 4 为例（沟通偏好已确认）：

| 臂 | 顶名候选分数变化 | 说明 |
| --- | --- | --- |
| L0_STATIC | c_pref = 65.75 | 初始知识 |
| L1_MEMORY | 排序与 L0 同；仅附加事件上下文 | 不改长期知识 |
| L2_CONFIRMED_KNOWLEDGE | c_pref = 71.15 | 分数变化，顺序可不变 |
| L2_POLICY_PROPOSAL | 在确认知识上应用有界权重提案 | 独立研究臂 |

观察：

- H1：L1 保留事件且不改长期偏好排序分数（与 L0 分数一致）。
- H5：L2 在确认知识后改变合成效用分数；硬边界候选始终 `BLOCKED`，策略无法救回。
- H6：A/B/C/D 解耦显示知识效应与策略效应可分离。

全部标记 `claimsRealMatchQualityGain=false`，`REFERENCE_RULE_OVERLAP=true`。

## 授权撤回

`traj_revoke_consent`：确认后撤回 → 后续事件 `CONSENT_REVOKED`，不再知识更新；触发学习消费缓存失效计划。

`publishesMatch=false` · `usableAsTrainingData=false`
