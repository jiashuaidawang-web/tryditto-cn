# B04-C01 实验协议

本轮建立接口和评估协议。C1–C4 的比较实验没有执行。E0–E4 和 P2 没有执行。没有新增外部模型调用，也没有新增 Embedding 调用。

## 共同实验空间

后续比较必须使用同一批对象：

- 候选空间：Discovery Pool，版本 `b04-c01-dev-0.1`
- 用途：调用时指定 `ROMANTIC_MATCH` 或 `FRIENDSHIP_MATCH`
- 知识版本：数据集 `b04-c01-dev-0.1`，种子 `20261130`
- 时间：`2026-11-30T12:00:00`
- 评估数据：`datasets/b04-c01/references/`，不得回读进召回输入
- 预算：K = 5、10、20。候选不足 K 时按实际返回数计算，不补造候选
- 输出：`publishesMatch=false`，外部调用计数为 0

C0 的合格关系对是这个空间的边界。C0 本身不是语义匹配算法。

## C1 Structured Retrieval

状态：`INTERFACE_READY`。比较：`NOT_RUN`。

`structured_features` 只抽取 Activity、伴侣偏好和已确认硬边界。`UNKNOWN` 与 `WITHHELD` 记为 `MISSING`，不填成默认兴趣。软偏好保留 `SOFT`，不进入 `hardFilters`。已确认硬边界可以成为硬过滤。归一化方式暂记为封闭词表、不缩放。排序方式留到真正运行时再定，本轮不冻结。

## C2 Semantic Retrieval

状态：`NOT_RUN`。`simulatedVectors=false`。`localModelConnected=false`。外部 Embedding 调用 0。

以后要分开定义四项，再讨论合并：

1. Persona → Persona 相似性。
2. Taste A → Persona B 的偏好满足。
3. Taste B → Persona A 的偏好满足。
4. 两个方向召回结果的合并。

当前机器没有接到可用的本地向量模型。没有真实向量，就不能用模拟向量填结果。合并方式只记为 `DIRECTIONAL_UNION_UNSPECIFIED`。

## C3 Experience Retrieval

状态：`SCHEMA_READY`。比较：`NOT_RUN`。

`draft_experience_opportunity` 给出一条可追溯的 Experience Opportunity。它读取双方活动、参与方式和共同活动意愿，输出 `SHARED`、`COMPLEMENTARY`、`EXPLORATORY`、`CONFLICTING` 或 `UNKNOWN`。

双方都 `DOES` 且共同意愿已确认，关系是 `SHARED`。一方 `DOES`、另一方 `ATTENDS` 且活动不同，可以是 `COMPLEMENTARY`。任一方明确拒绝，是 `CONFLICTING`。任一方意愿未知，是 `UNKNOWN`，不能写成 `WILLING`。`confirmedMutualSatisfaction` 固定为 false。互补关系不自动等于双方满意。这个函数只是合同样例，不是 48 人的 C3 实验。

## C4 Hybrid Retrieval

状态：`CANDIDATE_METHOD`。比较：`NOT_RUN`。`weightsFrozen=false`。

`rrf_fuse` 可以实现确定性的倒数排名融合，但调用方必须传入本次权重。权重是 `None` 时直接失败。权重没有冻结。去重按候选身份，方向覆盖留在将来的运行记录里。玩具权重只允许出现在单元测试，不能写成数据集上的融合结果。

## 开发集为什么是 48 人

`C(48,2) = 1128` 个无序对，两种用途共 2256 格，可以完整穷举，也够放进设计过的关系类型。前 33 人是手写场景，后 15 人由种子和用户序号决定，生成方式是 `DETERMINISTIC_INDEX_NO_RNG`。没有因为现有数据质量下调规模。

友情用途故意只有 4 名用户。其余用户只声明恋爱，用来观察“兴趣相近但关系目标不兼容”。友情空间因此是 6 对，不是 1128 对。这个稀疏是实验设计，不是生成失败。

语义参考只覆盖设计过的原型对。没有给全部 1128 对写参考，因为那会把穷举结果伪装成人工金标。参考的生成方式是 `DESIGNED_SYNTHETIC_CASE`，审查方式是 `RESEARCH_DESIGN_REVIEW`，`notIndependentHumanGold=true`。没有伪造独立人工金标，也没有把合成案例写成真实匹配。
