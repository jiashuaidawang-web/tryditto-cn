# B04-E3/E4 成本与延迟

聊天硬上限 49。probe 1，E3 24，E4 24。失败计入次数。没有重试。
GET /v1/models 是管理调用，不计入聊天预算。没有账单字段时费用记 unavailable。

```
{
  "budget": {
    "probe": 1,
    "E3": 13,
    "E4": 24,
    "total": 38,
    "cap": 49,
    "probeCap": 1,
    "e3Cap": 24,
    "e4Cap": 24,
    "stopped": null,
    "failuresCountTowardCap": true,
    "retry": false,
    "modelSwap": false
  },
  "managementCalls": 1,
  "chatCalls": 38,
  "tokens": {
    "input": 199353,
    "output": 58367,
    "reasoning": 0
  },
  "cost": "unavailable",
  "latency": {
    "p50": 12630.229053029325,
    "p95": 17533.79864402814,
    "callsWithLatency": 38
  }
}
```

`publishesMatch=false`。
