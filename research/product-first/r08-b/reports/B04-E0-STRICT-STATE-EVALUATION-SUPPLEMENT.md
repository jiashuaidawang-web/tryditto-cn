# B04-E0 严格四状态补充

来源运行 `b04-e0-20261201T054832Z`。没有重跑 E0，也没有改原始结果。
旧口径把“预测不是 SUPPORTED”记成 UNKNOWN 或 NOT_APPLICABLE 保留。严格口径要求预测状态与参考状态相同。
参考与 E0 规则同源，标记 REFERENCE_RULE_OVERLAP。

## 历史已评分方向

四状态方向 138。
旧 UNKNOWN 保留 26。严格 UNKNOWN 一致 17。
旧 NOT_APPLICABLE 保留 41。严格 NOT_APPLICABLE 一致 1。
严格完全一致 68。

```
{
  "SUPPORTED": {
    "SUPPORTED": 34,
    "CONFLICT": 11,
    "UNKNOWN": 3,
    "NOT_APPLICABLE": 0
  },
  "CONFLICT": {
    "SUPPORTED": 0,
    "CONFLICT": 16,
    "UNKNOWN": 1,
    "NOT_APPLICABLE": 0
  },
  "UNKNOWN": {
    "SUPPORTED": 5,
    "CONFLICT": 8,
    "UNKNOWN": 17,
    "NOT_APPLICABLE": 1
  },
  "NOT_APPLICABLE": {
    "SUPPORTED": 1,
    "CONFLICT": 0,
    "UNKNOWN": 40,
    "NOT_APPLICABLE": 1
  }
}
```

## 冻结 24 对

E1/E2 只和这一组对照，不和全部历史方向对照。

四状态方向 48。严格 UNKNOWN 一致 7。严格 NOT_APPLICABLE 一致 0。
严格完全一致 27。

```
{
  "SUPPORTED": {
    "SUPPORTED": 14,
    "CONFLICT": 8,
    "UNKNOWN": 1,
    "NOT_APPLICABLE": 0
  },
  "CONFLICT": {
    "SUPPORTED": 0,
    "CONFLICT": 6,
    "UNKNOWN": 1,
    "NOT_APPLICABLE": 0
  },
  "UNKNOWN": {
    "SUPPORTED": 0,
    "CONFLICT": 3,
    "UNKNOWN": 7,
    "NOT_APPLICABLE": 0
  },
  "NOT_APPLICABLE": {
    "SUPPORTED": 1,
    "CONFLICT": 0,
    "UNKNOWN": 7,
    "NOT_APPLICABLE": 0
  }
}
```

`publishesMatch=false`。
