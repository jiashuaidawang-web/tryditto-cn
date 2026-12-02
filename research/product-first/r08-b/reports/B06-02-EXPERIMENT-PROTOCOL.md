# B06-02 Experiment Protocol — Global Learning

日期：`2026-12-02`  
runId：`b06-02-20261202T120000Z`  
基线：`bdd8386c33a639f05844fcf4184d22aac3c8bcb6`  
外部模型调用：`0` · 正式模型训练：`0` · 真实 Embedding：`0`

## 目标

在不上线、不训练的前提下，建立未来 Ditto 专属匹配模型可用的数据治理：授权、时点特征、多任务标签、成熟度、切分、版本、撤回重建与重放。

## 非目标 / 停止条件

不重跑 B03–B06-01；不补跑国产模型；不改生产代码；不续 M02；不访问生产库；不补造历史真实用户授权。

B06-01 审计限制全部记入 R09，本轮建立**独立**训练证据门禁，不依赖 B06-01 已具备生产安全能力。

## 假设（H1–H8）

时点绑定、多目标标签、未曝光/未回复/拒绝/时间冲突区分、用途授权独立、版本追溯、切分防泄漏、合成仅证机制、零生成式/零正式训练。均需实测，不预先宣布产品效果。

## 执行

```bash
cd research/product-first/r08-b
PYTHONPATH=src python -c "from learning_b06.execute_b06_02 import main; main()"
PYTHONPATH=src python3 -m unittest tests.test_b06_02 -q
```

产物：`datasets/b06-02/runs/b06-02-20261202T120000Z/`

`publishesMatch=false` · `usableAsTrainingData=false` · `finalRecommendation=false`
