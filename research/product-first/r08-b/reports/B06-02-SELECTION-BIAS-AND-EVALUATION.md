# B06-02 Selection Bias and Evaluation

## 曝光与选择

- 保存完整相关候选集、入选/未入选、曝光、策略版本  
- `selected ≠ exposed`（本轮存在 selected 未曝光计数）  
- 未选择不得作负样本：`unselectedAsNegativeForbidden=true`  
- 确定性历史不伪装随机实验  
- 无有效 propensity：`OFF_POLICY_EFFECT_UNRESOLVED`  
- 禁止补造选择概率；不宣称真实策略因果效果  

## 评价器合同测试

对**预构造**分数验证 ROC-AUC / Brier / LogLoss / NDCG@5 计算。  
`preconstructedOnly=true` · `claimsRealModelPerformance=false` · `formalModelTraining=0`。

## 未来产品层指标（合同保留，本轮 NOT_RUN）

双向接受率、约会完成率、再见面意愿、负面体验率、每次有效匹配/约会成本、覆盖与空匹配公平性。
