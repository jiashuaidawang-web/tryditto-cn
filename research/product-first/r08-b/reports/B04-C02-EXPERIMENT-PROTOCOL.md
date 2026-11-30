# B04-C02 实验协议

配置在运行前写入结果文件，SHA-256 是 `655fc7a7c8fe2d074c368160cc2d65e435091cbb9b727fa3f7197e5b9e72fb49`。没有为了提高参考指标而搜索权重。

共同条件：数据集 `b04-c02-dev-0.2`，时间 `2026-11-30T12:00:00`，严格 Discovery Pool，K = 5、10、20。全部 `publishesMatch=false`。外部模型调用 0。外部 Embedding 调用 0。没有模拟向量。

## 已运行

- C0：全量资格，见 C0 摘要。
- C1-A：已确认自身活动的 Jaccard。任一侧没有已确认活动时，状态是 `UNRESOLVED`，不记成 0。
- C1-B：分两个方向。A 的伴侣偏好对 B 的已确认 Persona，以及反过来。`NO_PREFERENCE` 不加分，状态是 `NOT_APPLICABLE`。未知和未确认偏好不进入分母。没有适用偏好的用户不产生排序。
- C1-C：研究配置 `b04-c02-c1c-equal-0.1`，Persona、正向偏好、反向偏好的权重都是 1。只有带真实数值的分量参与平均。权重未冻结。
- C3：消费活动、参与方式、动机和具体活动意愿。`SHARED` 要求同一活动、双方都是 `DOES`、动机不冲突、并且双方对该活动的意愿已确认。`COMPLEMENTARY` 还要求字典里的 `COMPLEMENTARY_ROLE` 或 `SHARED_CONTEXT`，并且参与方式是 `DOES` 与 `ATTENDS`。没有关联时即使一个做、一个看，也只是 `EXPLORATORY`。全局愿意不能代替具体活动意愿。具体拒绝优先于全局愿意。
- C4-PARTIAL-C1-C3：只融合 C1-C 和 C3。等权 `[1, 1]`，`k_constant=60`。C2 不存在，不补向量名次。候选先按身份去重，再丢掉不在该用户发现池里的人。同分按候选 ID 稳定排序。`completeC4=false`，`weightsFrozen=false`。

## 未运行

C2 真实向量。E0–E4。P2。没有使用 Holdout。没有把参考判断传给排序函数。评分在排序完成之后才读取参考。

## 指标口径

排序完成之后才读取参考。参考不进入任何排序函数。

已知正例 Recall 的宏平均分母，是有非空排序、并且池内至少有一个 `POSITIVE` 的用户-用途切片。池外正例先改记为 `UNJUDGED`，不拿来惩罚召回。空排序单独计数，不记成 0。

`UNJUDGED` 不当成负例。前 K 里只要还有未标注候选，完整 Precision 就是 `UNRESOLVED`。已标注 Precision 的分母只含已标注候选。

用途分组和参考类型分组使用微平均：池内已知正例的方向命中数，除以该组方向数。双向 Recall 要求两个方向都出现在对方的前 K。互补只统计 `COMPLEMENTARY_ROLE`。共同体验只统计 `SHARED_MUSIC`、`SAME_ACTIVITY`、`FRIENDSHIP_SAME_ACTIVITY`、`MUTUAL_SIMILAR_ACTIVITY`、`SHARED_CONTEXT`、`SHARED_CONTEXT_AND_PREFERENCE`、`PREFERENCE_AND_SHARED_ACTIVITY`。

关键未知泄漏是前 K 里仍带 `CRITICAL_UNKNOWN` 的方向。未确认意愿泄漏使用评估器 `unknown_leakage`：C3 证据里把未知意愿写成已确认的候选。没有这种确认的方法，该值是 0，不是不适用。

没有已知正例的用户不进宏平均，并单独计数。NDCG 没有可信分级，保持 `NOT_APPLICABLE`。

用户覆盖率是“有合格候选的用户-用途切片里，有多少给出了非空排序”。关系空间覆盖率是“前 K 实际碰到的合格无序对，除以全部 784 对”。两者分开。

耗时写在 `B04-C02-TIMING.json`。它不进入配置 Hash，也不参与排序。

本轮不宣布算法胜者。
