# B04-C02 数据集

版本：`b04-c02-dev-0.2`。种子仍是 `20261130`。基础是 `b04-c01-dev-0.1` 的 48 名合成用户。C01 人口、参考和 C0 摘要没有覆盖。

生成方式是 `C01_PROFILES_PLUS_DESIGNED_C02_OVERLAY`。覆盖只增加或调整活动、伴侣偏好和具体活动意愿，不改变封禁、撤回、Blocklist、硬边界、关键未知、过期时间和关系目标。因此新 C0 和旧 C0 的合格关系用途组合相同。

## C0 对账

实验时间 `2026-11-30T12:00:00`。

| 版本 | 合格 | REJECT | WAIT |
| --- | --- | --- | --- |
| b04-c01-dev-0.1 | 784 | 1262 | 210 |
| b04-c02-dev-0.2 | 784 | 1262 | 210 |

理论格仍是 2256。新增合格 0，减少合格 0。交换一致，覆盖完整。合格集合仍不是推荐集合。

## 参考

76 个关系用途组合，按设计写出，不是从召回分数反推：

- POSITIVE 20
- NEGATIVE 19
- AMBIGUOUS 37

文件里没有的关系是 `UNJUDGED`，不是负样本。方向参考包含所有者、候选人、用途、要求 Claim、支持证据、冲突证据、`SUPPORTED` / `CONFLICT` / `UNKNOWN` / `NOT_APPLICABLE`、原因和 `DESIGNED_SYNTHETIC_CASE`。`notIndependentHumanGold=true`。这些文件不是召回输入。

活动关系字典独立于用户和 pairId。已写的关联是吉他与现场演出、音乐与现场演出、音乐与吉他、徒步与摄影、烹饪与用餐。没有写出的活动对是 `NO_KNOWN_RELATION`。烹饪和现场演出没有关联规则。

人口文件不含 `provisionalRecommendation`，也不含参考判断。`holdoutUsed=false`。`notRealUsers=true`。
