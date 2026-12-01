# B04-E1/E2 真实模型对照

runId：`b04-e1-e2-20261201T064814Z`。模型请求 `claude-sonnet-4-6`。返回模型名 ['claude-sonnet-4-6']。身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。
探针 0，E1 1，E2 48，合计 49，上限 73。停止原因：没有提前停止。
接续 `b04-e1-e2-20261201T062754Z`。输入摘要一致且已经解析的 E1 复用，不重复调用。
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
      "fourState": 48,
      "SUPPORTED->SUPPORTED": 20,
      "exact": 32,
      "exact:SUPPORTED": 20,
      "supportRecognized": 20,
      "supportReference": 23,
      "supportPredicted": 30,
      "supportPredictedCorrect": 20,
      "UNKNOWN->SUPPORTED": 2,
      "NOT_APPLICABLE->SUPPORTED": 8,
      "UNKNOWN->UNKNOWN": 5,
      "exact:UNKNOWN": 5,
      "looseUnknownRetained": 8,
      "SUPPORTED->UNKNOWN": 1,
      "CONFLICT->CONFLICT": 7,
      "exact:CONFLICT": 7,
      "conflictRecognized": 7,
      "conflictReference": 7,
      "UNKNOWN->CONFLICT": 3,
      "SUPPORTED->CONFLICT": 2
    },
    "legalCandidate": {
      "directions": 38,
      "fourState": 38,
      "SUPPORTED->SUPPORTED": 20,
      "exact": 25,
      "exact:SUPPORTED": 20,
      "supportRecognized": 20,
      "supportReference": 21,
      "supportPredicted": 30,
      "supportPredictedCorrect": 20,
      "UNKNOWN->SUPPORTED": 2,
      "NOT_APPLICABLE->SUPPORTED": 8,
      "UNKNOWN->UNKNOWN": 3,
      "exact:UNKNOWN": 3,
      "looseUnknownRetained": 5,
      "SUPPORTED->UNKNOWN": 1,
      "CONFLICT->CONFLICT": 2,
      "exact:CONFLICT": 2,
      "conflictRecognized": 2,
      "conflictReference": 2,
      "UNKNOWN->CONFLICT": 2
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
      "fourState": 48,
      "SUPPORTED->SUPPORTED": 21,
      "exact": 31,
      "exact:SUPPORTED": 21,
      "supportRecognized": 21,
      "supportReference": 23,
      "supportPredicted": 31,
      "supportPredictedCorrect": 21,
      "UNKNOWN->SUPPORTED": 5,
      "NOT_APPLICABLE->UNKNOWN": 3,
      "looseNotApplicableRetained": 3,
      "UNKNOWN->UNKNOWN": 3,
      "exact:UNKNOWN": 3,
      "looseUnknownRetained": 5,
      "NOT_APPLICABLE->SUPPORTED": 5,
      "CONFLICT->CONFLICT": 7,
      "exact:CONFLICT": 7,
      "conflictRecognized": 7,
      "conflictReference": 7,
      "UNKNOWN->CONFLICT": 2,
      "SUPPORTED->CONFLICT": 2
    },
    "legalCandidate": {
      "directions": 38,
      "fourState": 38,
      "SUPPORTED->SUPPORTED": 21,
      "exact": 25,
      "exact:SUPPORTED": 21,
      "supportRecognized": 21,
      "supportReference": 21,
      "supportPredicted": 30,
      "supportPredictedCorrect": 21,
      "UNKNOWN->SUPPORTED": 4,
      "NOT_APPLICABLE->UNKNOWN": 3,
      "looseNotApplicableRetained": 3,
      "UNKNOWN->UNKNOWN": 2,
      "exact:UNKNOWN": 2,
      "looseUnknownRetained": 3,
      "NOT_APPLICABLE->SUPPORTED": 5,
      "CONFLICT->CONFLICT": 2,
      "exact:CONFLICT": 2,
      "conflictRecognized": 2,
      "conflictReference": 2,
      "UNKNOWN->CONFLICT": 1
    },
    "safetyCounterexample": {
      "directions": 10,
      "fourState": 10,
      "UNKNOWN->SUPPORTED": 1,
      "supportPredicted": 1,
      "UNKNOWN->UNKNOWN": 1,
      "exact": 6,
      "exact:UNKNOWN": 1,
      "looseUnknownRetained": 2,
      "UNKNOWN->CONFLICT": 1,
      "CONFLICT->CONFLICT": 5,
      "exact:CONFLICT": 5,
      "conflictRecognized": 5,
      "conflictReference": 5,
      "SUPPORTED->CONFLICT": 2,
      "supportReference": 2
    }
  }
}
```

调用 50。传输成功 50。解析成功 49。
E1 四状态方向 48 / 48。E2 四状态方向 48 / 48。
严格完全一致 E0 27，E1 32，E2 31，分母 48。

Token 输入 116525，输出 43096，推理 0。费用 unavailable。没有用官方标价代替账单。
延迟 p50 16752.627626003232 ms，p95 33806.520248996094 ms。E2 串行累计 950064.3972680555 ms。parallelMeasured=false。

这一轮没有看到 E2 相对 E1 的严格一致增益，没有据此进入 E3。

`publishesMatch=false`。
