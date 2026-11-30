# B04-C01 召回评估

评估器在 `relationship_b04/evaluation.py`。它只接收调用方给出的排序和参考，不打开人口文件，也不打开参考文件。开发集上的语义参考不是可信分级金标，所以这套数据的 NDCG 是 `NOT_APPLICABLE`。下面的公式可以在没有数据集的小样例上手工复算。

排名先按出现顺序去重，再取前 K。重复项不重复计分。

## 指标

| 指标 | 状态 | 分子 | 分母 |
| --- | --- | --- | --- |
| Recall@K | 有正样本才是 `OK` | 前 K 个不同候选里命中的正样本数 | 全部正样本数 |
| Precision@K | 有正样本且返回非空才是 `OK` | 同上的命中数 | 实际返回的不同候选数，不补到 K |
| NDCG@K | `trusted=true` 才计算 | `grade / log2(rank + 1)`，rank 从 1 开始 | 理想排序的同样增益 |
| Mutual Recall@K | 有互为正样本的对才是 `OK` | 双方都出现在对方前 K 的对数 | 互为正样本的对数 |
| Complementarity Recall | 复用 Recall@K | 互补参考命中数 | 互补参考数 |
| Shared Experience Recall | 复用 Recall@K | 共同体验参考命中数 | 共同体验参考数 |
| Eligibility Violation | 返回非空才是 `OK` | 不在合格集合里的返回项 | 不同返回项 |
| Unknown Leakage | 返回非空才是 `OK` | 未知意愿却被标成已确认愿意的返回项 | 不同返回项 |
| Candidate Coverage | 合格集合非空才是 `OK` | 返回中的合格候选 | 合格候选 |
| Reduction Ratio | 基数非空才是 `OK` | 无 | `1 - kept / base` |
| Latency | 包裹一次本地调用 | 无 | 毫秒 |
| Cost | `NO_EXTERNAL_CALL` | 无 | 金额为空，计数为 0 |

没有正样本的用户单独进入 `UNRESOLVED`，不参与宏平均的分子和分母，但计入 `unresolvedUsers`。参考缺失、K 小于 1，或 NDCG 的分级不可信时，状态是 `NOT_APPLICABLE`。这两种状态都不能写成 0% 或 100%。

宏平均只平均 `status=OK` 的值。微平均 Recall 把有正样本的用户的命中数和正样本数分别相加后再相除。`by_relation_type` 先按参考里的 `type` 分组，再对每组调用 Recall@K。

## 手工样例

正确：排序 `[a,b,c]`，正样本 `[a,b]`，K=2。Recall 和 Precision 都是 1。

错误：排序 `[c]`，正样本 `[a,b]`。Recall 是 0，Precision 是 0，分母是 1。

遗漏：排序 `[a]`，正样本 `[a,b]`，K=1。Recall 是 0.5。

重复：排序 `[a,a]`，正样本 `[a]`。命中数是 1。排序 `[a,a,b]`、正样本 `[a,b]`、K=2 时命中数是 2，Recall 是 1。

空排序：Precision 是 `UNRESOLVED`。正样本仍在时，Recall 是 0。正样本为空时，Recall 和 Precision 都是 `UNRESOLVED`。

候选不足 K：排序 `[a]`，正样本 `[a,b]`，K=5。Precision 的分母是 1，不是 5。

NDCG：可信分级 `a=3`、`b=2`、`c=1`，排序 `[a,c,b]`，K=3。

`DCG = 3 / log2(2) + 1 / log2(3) + 2 / log2(4)`

`IDCG = 3 / log2(2) + 2 / log2(3) + 1 / log2(4)`

比值约 `0.972504`。`trusted=false` 时即使分级数字相同，结果也是 `NOT_APPLICABLE`。

互召回：`a` 的前 1 是 `b`，`b` 的前 1 是 `a`，`c` 的前 1 是 `a`。对 `(a,b)` 和 `(a,c)` 的 Mutual Recall@1 是 0.5。

没有正样本的用户和有正样本的用户放在一起时，宏平均只使用后者，并单独报告未解析人数。微平均样例 `1/2 + 1/1` 是 `2/3`，`relevant=0` 的行不进入分母。

## 本开发集上能算和不能算的部分

资格违反、覆盖和缩减可以对照 C0 的合格集合。C0 本身不是正样本。

语义机会、方向偏好、互补和共同体验参考只存在于设计过的原型对。未标注的关系对不能拿来把 Recall 算成 0 或 1。开发集 NDCG 保持 `NOT_APPLICABLE`。这些参考都标了 `notIndependentHumanGold=true`。
