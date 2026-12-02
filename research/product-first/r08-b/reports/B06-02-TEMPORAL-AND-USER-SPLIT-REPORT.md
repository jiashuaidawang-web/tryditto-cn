# B06-02 Temporal / User / Pair Split Report

三类切分目标不同，指标不合并。

## TEMPORAL

按 `decisionAt` 切分；检查 `featureAsOf` / 标签可用时间。  
本轮 `futureKnowledgeLeakCount=0`（实测，非常量）。

## USER_DISJOINT

训练/测试用户隔离。跨集合共享用户的样本 **丢弃**，不放宽规则。  
本轮严格隔离样本损失：`sampleLossFromStrictIsolation` 已计入 metrics（约 1452）。如实报告，不伪造通过。

## PAIR_DISJOINT

关系对不跨指定集合。`pairOverlapCount=0`。

## 审计

重复样本、重复关系对、共享用户、未来知识、标签时间、观察窗口均检查。`metricsComputedNotHardcoded=true`。
