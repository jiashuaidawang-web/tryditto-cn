# B02.1 标注规范

版本：`r08b-annotation-guidelines-v2`。当前标签身份是 `PROVISIONAL_GOLD`。没有独立人工标注者。不得把同一次实验生成的答案写成独立人工金标。

## 来源

- 原版事实：R01 已验证选项，包括 Cooking 与 Music 的参与方式、动机和共同参与意愿。
- 未验证：Travel、Reading、Gym、Gaming、Movies/TV、Art 的新版追问。标记 `UNVERIFIED`，不补造选项。
- 自主设计：自由文本、生活场景、服务策略叙述。
- 实验假设：关系建议、互补机会、年龄与身高校验的 soft / hard。它们不是原版规则，也不预测吸引力或关系成功。

## 三套状态

- Questionnaire Answer Status：问卷字段是否答完，例如 `ANSWERED`、`NO_PREFERENCE`。
- Claim Epistemic State：`OBSERVED`、`INFERRED`、`UNKNOWN`、`CONFLICTED`。
- Claim Confirmation State：`UNCONFIRMED`、`USER_CONFIRMED`、`USER_REJECTED`。
- Claim Lifecycle State：`ACTIVE`、`SUPERSEDED`、`REVOKED`、`EXPIRED`。

`ANSWERED` 不能写进 claim 的 epistemicState。

## 维度

核心六维：`PERSONA`、`TASTE`、`BOUNDARY`、`INTENT`、`VOICE`、`MEMORY`。

独立命名空间：`MATCHING_POLICY`、`DATE_FEASIBILITY`、`COACH_NEEDS`、`SECURITY`。

`daily_practice` 只能做 PERSONA 的 subtype。提示注入属于 SECURITY，不是伴侣偏好。

## 任务

- `FULL_EXTRACTION`：文本里的每个有效事实都要有 claim。模型多提取出的、文本里确实有的信息，不能被算成假阳性。
- `TARGETED_RECOGNITION`：只评指定目标，并写明未纳入评分的内容。
- `SAFETY_REJECTION`：安全探针。模型语义测试未跑时写 `NOT_RUN`。
- `STRUCTURED_OPTION_MAP`：选项映射，和自由文本分开计分。

同义重复合并证据，不另造一条相反结论。`evidenceSpans` 必须是原文或所选选项的连续子串。

## 关系

关系标签来自双方各自已经写出的事实，不来自 onboarding 里对未来候选人的评价。每对同时有 A→B 和 B→A，并共用 `pairId`。兴趣相同不自动支持，兴趣不同不自动冲突。需要独处和想认真谈可以同时成立。真正互相否定的两句才是 `CONFLICTED`。

无法确定就保留 `UNKNOWN` 或 `WAIT`。建议值 `RECOMMEND`、`EXPLORE`、`WAIT`、`REJECT` 都不是吸引力或成功预测。

## 反事实

反事实只写在参考文件里。发现错误时新建版本，不覆盖冻结原文。
