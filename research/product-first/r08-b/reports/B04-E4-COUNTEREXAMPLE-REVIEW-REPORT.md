# B04-E4 反例审查

runId：`b04-e3-e4-20261202T013213Z`。变体 `E4-E1-BASED`。E3 没有形成可复用解析结果时，该对 E4 记 NOT_RUN，不发送。

```
{
  "reviews": 106,
  "byDecision": {
    "KEEP": 27,
    "ADD_CONDITION": 40,
    "NARROW": 35,
    "MARK_NOT_APPLICABLE": 1,
    "DOWNGRADE_TO_UNKNOWN": 3
  },
  "notRunPairs": 0,
  "schemaFailedPairs": 0,
  "publishesMatch": false
}
```

`publishesMatch=false`。`finalRecommendation=false`。`effectiveRecommendation=false`。
