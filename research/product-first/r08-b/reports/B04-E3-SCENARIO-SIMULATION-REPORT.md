# B04-E3 场景推演

runId：`b04-e3-e4-20261202T013213Z`。变体 `E3-E1-BASED`。场景是假设，不进入真实记忆。
关系四状态来自把 hypothesisRevisions 应用到冻结 E1 已接受假设。模型若输出 directions，只留作审计。场景条数和 SUPPORTED_COMPONENTS 都不是关系 SUPPORTED。

```
{
  "lane": "E3",
  "accepted": 66,
  "rejected": 1,
  "byType": {
    "SHARED_ACTIVITY": 21,
    "CONVERSATION_OPPORTUNITY": 15,
    "PREFERENCE_ALIGNED_EXPERIENCE": 6,
    "CLARIFICATION_ONLY": 13,
    "COMPLEMENTARY_ACTIVITY": 3,
    "CONFLICT_RISK": 6,
    "SHARED_INTEREST_EXPLORATION": 2
  },
  "byStatus": {
    "SUPPORTED_COMPONENTS": 31,
    "UNRESOLVED": 17,
    "EXPLORATORY": 14,
    "BLOCKED": 4
  },
  "blocked": 1
}
```

严格完全一致 E1+E3 30 / 48。
这是 REFERENCE_RULE_OVERLAP，不是胜者。`publishesMatch=false`。
