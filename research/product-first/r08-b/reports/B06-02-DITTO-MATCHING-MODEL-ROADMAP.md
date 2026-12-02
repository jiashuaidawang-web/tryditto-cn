# B06-02 Ditto Matching Model Roadmap

正式训练：`NOT_RUN`。本文件为合同与阶段规划。

## 阶段

| 阶段 | 内容 | 状态 |
| --- | --- | --- |
| S0 | 规则 + Embedding + LLM + 全局优化 | 研究默认服务链候选 |
| S1 | 真实匹配决策与反馈数据积累 | 数据合同已就绪；真实数据 NOT_RUN |
| S2 | LR / LightGBM / LTR | NOT_RUN |
| S3 | 专属双向关系预测与多任务 | NOT_RUN |
| S4 | 受控探索与策略演进 | NOT_RUN；非默认 |

## DMM 任务

DMM-01…05 已定义预测时点、合法特征、样本范围、标签、窗口、成熟度、删失、评价、训练授权。不设未经验证的固定样本量门槛。

## Model Registry 合同

ModelVersion / TrainingRun / EvaluationRun / FeatureDefinitionVersion / TrainingDatasetVersion / MatchingPolicyVersion / DeploymentDecision。  
新模型不得绕过确定性资格门禁；离线提升 ≠ 自动上线。

## 成本

继承无常驻 Agent、增量知识/Embedding、关系缓存、模型路由、去重；规划特征增量、标签延迟、快照复用、分区与重建。本轮 LLM=0、Embedding=0、训练=0。成本收益待真实数据验证。
