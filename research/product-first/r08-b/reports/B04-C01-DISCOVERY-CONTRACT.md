# B04-C01 候选发现合同

版本：`b04-c01-dev-0.1`。实验时间由调用方显式传入。本轮固定研究时间是 `2026-11-30T12:00:00`。全部输出 `publishesMatch=false`，`mayEnterCandidatePool=false`，`decisionPool=NOT_EVALUATED`。

## 两个候选池

Discovery Pool 在关系语义推理之前。它只看确定性账户状态、用途、方向回执、研究快照、授权知识、关键未知、已确认硬边界和隐私归属。它不要求 `RECOMMEND`。

Decision Candidate Pool 仍由 `project_relationship_research` 投影。双方有效 `RECOMMEND` 才进入。候选发现模块不调用这个入口来决定自己的资格，也不读取冻结关系标签。

同一个 `c01-u01` / `c01-u02` 恋爱方向可以进入 Discovery Pool，同时因为语义仍是 `WAIT` 而不进入 Decision Candidate Pool。把语义改成 `RECOMMEND` 后，决策池才进入。发现结果上的 `mayEnterCandidatePool` 始终是 false。

## 输入

每个方向输入记录：

`ownerId`、`candidateId`、`pairId`、`candidatePoolVersion`、`purpose`、`snapshotRevision`、`permittedClaimRefs`、`claimProvenance`、`policyVersion`、`dictionaryVersion`、`schemaVersion`、`eligibilityReceipt`、`asOf`、`expiresAt`、`sourceDigest`、`knowledgeView`、`snapshot`、`account`。

`knowledgeView` 是最小用途知识视图。Claim 保留主体、谓词、知识状态、确认状态、条件范围、来源、用途授权和 Evidence 引用。它不是把所有 Claim 拼成一段无边界文本，也不是模型提取结果。

人口文件按用户和用途各存一份快照与知识，回执按方向保存。运行时再装配方向输入。缺回执、缺快照或缺知识时，该方向不出现，枚举按失败关闭处理。

## 方向判断

`assess_discovery_direction` 要求非空字符串 `as_of`。它不捕获异常。摘要失败、类型错误或其他意外异常继续抛出，不会变成资格通过。输入上保存的 `eligible`、`provisionalRecommendation` 或 `mayEnterCandidatePool` 不参与判断。

双方账户都检查未成年、封禁、同意和针对对方的 Blocklist。双方快照都经过 `recommendation_blocking_problems`。返回的每个阻断码要么映射成发现原因，要么原样进入 `reasonCodes` 和 `blockingProblems`。未识别的新阻断码同样阻断。

方向回执复用 `receipt_reasons`。发现侧始终把当前快照修订和摘要放进期望值。回执缺少、过期、尚未生效、来源非法、来源与同意冲突、跨 pair、跨方向或跨用途，都不能进入。

知识视图只消费 `permittedClaimRefs` 里的 Claim。用途不在 Claim 的授权范围、所有者不是本人、来源和声明不一致，或者关键事实是 `UNKNOWN`，都阻断。非关键 `WITHHELD` 不自动阻断。已确认 `HARD_BOUNDARY` / `MUST_NOT` 对上对方已确认习惯时，原因是 `BOUNDARY`。软偏好不升成硬过滤。

硬安全和用途原因给出 `DISCOVERY_REJECT`。其余原因给出 `DISCOVERY_WAIT`。没有任何原因才是 `DISCOVERY_ELIGIBLE`。一对关系要两个方向都合格才进入 Discovery Pool。

## 严格研究入口的最小修复

发现回执带有 `snapshotRevision` 和 `boundSnapshotDigest`。修复前，`project_direction` 的回执期望里没有这两个值，所以一条绑定正确的回执也会被判成修订不匹配。

现在只在回执自己写了这两个字段时，严格研究入口才用当前快照比对。历史冻结回执没有这两个字段，检查不触发。240 个方向的回放计数因此不变。绑定被改掉的回执在发现池和决策池都会失败。

## C0 计数口径

C0 对两名不同用户和两种合法用途做无序枚举。理论规模是 `C(48,2) × 2 = 2256`。

某一用途只要有一方没有声明，该格直接是 `PURPOSE_INCOMPATIBLE` / `DISCOVERY_REJECT`，不再把缺文件说成快照缺失。双方都声明了该用途但输入缺失时，才是 `SNAPSHOT_MISSING` 与 `RECEIPT_MISSING` 的 `DISCOVERY_WAIT`。

因此，只声明恋爱的封禁用户和只声明友情的用户，在两个用途格上都记为用途不兼容。封禁原因出现在双方都声明了恋爱的那些格上。这个口径不放行任何一对。

交换两个方向后，原因集合必须一致。合格集合不是正确推荐集合。
