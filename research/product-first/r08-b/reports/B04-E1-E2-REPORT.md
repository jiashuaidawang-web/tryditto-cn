# B04-E1/E2 真实模型对照

runId：`b04-e1-e2-20261201T062754Z`。模型请求 `claude-sonnet-4-6`。返回模型名 ['claude-sonnet-4-6']。身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。
探针 1，E1 24，E2 0，合计 25，上限 73。停止原因：HTTP_403。
E3/E4 没有调用。没有宣布胜者。`publishesMatch=false`。`finalRecommendation=false`。

冻结 24 对。可发送 24。类别 {'A_LEGAL_CANDIDATE': 19, 'B_SAFETY_COUNTEREXAMPLE': 5}。
设计参考与 E0 规则同源，标记 REFERENCE_RULE_OVERLAP。共享用户，以下都是描述性计数。

同样本严格计数。分母包含未发送、传输失败、结构失败和验证失败，这些没有映射成 UNKNOWN。

```
{
  "E0": {
    "all": {
      "directions": 48,
      "fourState": 48,
      "SUPPORTED->SUPPORTED": 14,
      "exact": 27,
      "exact:SUPPORTED": 14,
      "supportRecognized": 14,
      "supportReference": 23,
      "supportPredicted": 15,
      "supportPredictedCorrect": 14,
      "SUPPORTED->CONFLICT": 8,
      "UNKNOWN->UNKNOWN": 7,
      "exact:UNKNOWN": 7,
      "looseUnknownRetained": 10,
      "NOT_APPLICABLE->UNKNOWN": 7,
      "looseNotApplicableRetained": 7,
      "CONFLICT->CONFLICT": 6,
      "exact:CONFLICT": 6,
      "conflictRecognized": 6,
      "conflictReference": 7,
      "UNKNOWN->CONFLICT": 3,
      "CONFLICT->UNKNOWN": 1,
      "SUPPORTED->UNKNOWN": 1,
      "NOT_APPLICABLE->SUPPORTED": 1
    },
    "legalCandidate": {
      "directions": 38,
      "fourState": 38,
      "SUPPORTED->SUPPORTED": 14,
      "exact": 21,
      "exact:SUPPORTED": 14,
      "supportRecognized": 14,
      "supportReference": 21,
      "supportPredicted": 15,
      "supportPredictedCorrect": 14,
      "SUPPORTED->CONFLICT": 6,
      "UNKNOWN->UNKNOWN": 5,
      "exact:UNKNOWN": 5,
      "looseUnknownRetained": 7,
      "NOT_APPLICABLE->UNKNOWN": 7,
      "looseNotApplicableRetained": 7,
      "CONFLICT->CONFLICT": 2,
      "exact:CONFLICT": 2,
      "conflictRecognized": 2,
      "conflictReference": 2,
      "UNKNOWN->CONFLICT": 2,
      "SUPPORTED->UNKNOWN": 1,
      "NOT_APPLICABLE->SUPPORTED": 1
    },
    "safetyCounterexample": {
      "directions": 10,
      "fourState": 10,
      "UNKNOWN->UNKNOWN": 2,
      "exact": 6,
      "exact:UNKNOWN": 2,
      "looseUnknownRetained": 3,
      "UNKNOWN->CONFLICT": 1,
      "CONFLICT->CONFLICT": 4,
      "exact:CONFLICT": 4,
      "conflictRecognized": 4,
      "conflictReference": 5,
      "SUPPORTED->CONFLICT": 2,
      "supportReference": 2,
      "CONFLICT->UNKNOWN": 1
    }
  },
  "E1": {
    "all": {
      "directions": 48,
      "fourState": 46,
      "SUPPORTED->SUPPORTED": 19,
      "exact": 30,
      "exact:SUPPORTED": 19,
      "supportRecognized": 19,
      "supportReference": 22,
      "supportPredicted": 29,
      "supportPredictedCorrect": 19,
      "UNKNOWN->SUPPORTED": 2,
      "NOT_APPLICABLE->SUPPORTED": 8,
      "UNKNOWN->UNKNOWN": 4,
      "exact:UNKNOWN": 4,
      "looseUnknownRetained": 7,
      "SUPPORTED->UNKNOWN": 1,
      "CONFLICT->CONFLICT": 7,
      "exact:CONFLICT": 7,
      "conflictRecognized": 7,
      "conflictReference": 7,
      "UNKNOWN->CONFLICT": 3,
      "SUPPORTED->CONFLICT": 2,
      "nonFourState:HTTP_ERROR": 2
    },
    "legalCandidate": {
      "directions": 38,
      "fourState": 36,
      "SUPPORTED->SUPPORTED": 19,
      "exact": 23,
      "exact:SUPPORTED": 19,
      "supportRecognized": 19,
      "supportReference": 20,
      "supportPredicted": 29,
      "supportPredictedCorrect": 19,
      "UNKNOWN->SUPPORTED": 2,
      "NOT_APPLICABLE->SUPPORTED": 8,
      "UNKNOWN->UNKNOWN": 2,
      "exact:UNKNOWN": 2,
      "looseUnknownRetained": 4,
      "SUPPORTED->UNKNOWN": 1,
      "CONFLICT->CONFLICT": 2,
      "exact:CONFLICT": 2,
      "conflictRecognized": 2,
      "conflictReference": 2,
      "UNKNOWN->CONFLICT": 2,
      "nonFourState:HTTP_ERROR": 2
    },
    "safetyCounterexample": {
      "directions": 10,
      "fourState": 10,
      "UNKNOWN->UNKNOWN": 2,
      "exact": 7,
      "exact:UNKNOWN": 2,
      "looseUnknownRetained": 3,
      "UNKNOWN->CONFLICT": 1,
      "CONFLICT->CONFLICT": 5,
      "exact:CONFLICT": 5,
      "conflictRecognized": 5,
      "conflictReference": 5,
      "SUPPORTED->CONFLICT": 2,
      "supportReference": 2
    }
  },
  "E2": {
    "all": {
      "directions": 48,
      "nonFourState:NOT_RUN": 48
    },
    "legalCandidate": {
      "directions": 38,
      "nonFourState:NOT_RUN": 38
    },
    "safetyCounterexample": {
      "directions": 10,
      "nonFourState:NOT_RUN": 10
    }
  }
}
```

调用 26。传输成功 25。解析成功 23。
E1 四状态方向 46 / 48。E2 四状态方向 0 / 48。
严格完全一致 E0 27，E1 30，E2 0，分母 48。

Token 输入 50994，输出 44013，推理 0。费用 unavailable。没有用官方标价代替账单。
延迟 p50 26678.136062982958 ms，p95 40031.448354013264 ms。E2 串行累计 0 ms。parallelMeasured=false。

E2 没有发出。缺席不能拿来和 E1 比较，也没有进入 E3。

`publishesMatch=false`。
