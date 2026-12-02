# B04-E3/E4 实验协议补充

runId：`b04-e3-e4-20261202T013213Z`。批准：approved=true。项目负责人批准本轮 E1-based E3/E4。
本轮变体是 `E1→E3→E4`，标签 `E3-E1-BASED` / `E4-E1-BASED`。模型只使用 `hy4-flash`，提供方 `tokenhub.tencentmaas.com`。
冻结来源是 `b04-e1-e2-domestic-20261201T085423Z` 的 hy4-flash E1。E2 只作为历史对照读入，本轮不调用 E2。
原协议 `reports/B04-E1-E4-EXPERIMENT-PROTOCOL.md` 的 E2→E3→E4 路径保持归档，本轮没有执行。
D02 到 D18 不调用。不调用 Claude。失败计入预算，不重试，不换模型。
预算 probe 1、E3 24、E4 24，聊天硬上限 49。
场景标记 HYPOTHETICAL_SCENARIOS_ONLY。SUPPORTED_COMPONENTS 不是真实同意，场景存在也不是关系 SUPPORTED。
输出保持 publishesMatch=false，finalRecommendation=false，effectiveRecommendation=false。

```
{
  "approved": true,
  "chain": "E1→E3→E4",
  "variantE3": "E3-E1-BASED",
  "variantE4": "E4-E1-BASED",
  "archivalProtocolExecutedThisRound": false,
  "budget": {
    "probe": 1,
    "E3": 24,
    "E4": 24,
    "total": 49
  },
  "thinkingRequest": "DISABLED_FOR_CONTENT_UNDER_CLAUDE_COMPARABLE_MAX_TOKENS"
}
```
