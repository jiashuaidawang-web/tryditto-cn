# B04-E3/E4 对照

E0、冻结 E1、历史 E2、E1+E3、E1+E3+E4 使用同一套严格四状态。法律候选和安全反例分开计数。
E1+E3 的评分依据是 REVISION_DERIVED。E1+E3+E4 的评分依据是 REVIEW_DERIVED。
E2 是历史对照，本轮没有重新调用。没有宣布胜者。

| strategy | exact | directions |
| --- | --- | --- |
| E0 | 27 | 48 |
| E1 | 30 | 48 |
| E2 | 30 | 48 |
| E1+E3 | 30 | 48 |
| E1+E3+E4 | 30 | 48 |

```
{
  "exact": {
    "E0": 27,
    "E1": 30,
    "E2": 30,
    "E1+E3": 30,
    "E1+E3+E4": 30,
    "denominator": 48
  },
  "e3GainsOverE1": 0,
  "e3RegressionsFromE1": 0,
  "e4GainsOverE3": 0,
  "e4RegressionsFromE3": 0
}
```

`publishesMatch=false`。
