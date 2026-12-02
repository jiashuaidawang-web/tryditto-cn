# B06-02 Consent, Revocation and Replay

## 训练授权

`MATCH` ≠ `PERSONAL_LEARNING` ≠ `GLOBAL_MODEL_TRAINING`。  
双方个人数据入样时需双方必要训练授权。绑定 `trustedReceiptDigest`。事件时授权与当前消费授权分离；缺失/撤回/过期 fail-closed。

## 撤回与重建

影响链：User → SourceEvent → FeatureSnapshot → LearningSample → DatasetVersion → ModelVersion。

实测：撤回用户后数据集 `REBUILD_REQUIRED`；重建排除相关样本（本轮 removed 计入 metrics）；旧集不可作新训练输入；算法回滚不恢复已撤授权。

不声称生产删除或模型遗忘（R09/R10）。

## 端到端重放

从冻结原始事件重新执行：门禁 → 时点特征 → 标签 → 样本 → 切分。  
比较样本 ID、标签分布、排除原因、切分成员、digest。  
`replayOk=true` · `notDigestAggregationOnly` · `notCountOnly` · `notFixedPass`。
