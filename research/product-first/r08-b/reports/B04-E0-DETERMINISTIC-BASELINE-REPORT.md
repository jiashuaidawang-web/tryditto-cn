# B04-E0 确定性关系推理基线

runId：`b04-e0-20261201T054832Z`。外部模型调用 0。`publishesMatch=false`。
E0 使用已经验证的活动关系、具体意愿和硬边界对习惯规则。它不读取参考标签，也不把召回名次当成关系证据。
C02.1 的设计参考与这些规则同源，评价标记为 `REFERENCE_RULE_OVERLAP`。一致率不是真实关系理解准确率。

## 上下文

C02.1 可解析 909，无法解析 178。其中发现池双向可入池 784。
B04-F01 可解析 1。同一快照在 C02.1 时钟下的问题：['EXPIRED']。
L4-B 可解析 0，无法解析 288。单向合成资格没有当成真实双向授权，Oracle 和 Canonical 都没有进入推理。

## 方向结果

已评分方向 138。
已知支持识别 34 / 48。
已知冲突识别 16 / 17。
UNKNOWN 保留 26，被提升为支持 5。
NOT_APPLICABLE 保留 41，被提升为支持 1。
明确边界违反 0。单侧被提升为双侧偏好支持 0。
不存在的证据引用 0。交换不一致 0。反事实不敏感 0。

五类维度状态计数：

```
{
  "SIMILARITY": {
    "SUPPORTED": 414,
    "NOT_APPLICABLE": 1404,
    "F01_UNKNOWN": 2
  },
  "COMPLEMENTARITY": {
    "NOT_APPLICABLE": 1776,
    "SUPPORTED": 22,
    "UNKNOWN": 20,
    "F01_NOT_APPLICABLE": 2
  },
  "PREFERENCE_SATISFACTION": {
    "SUPPORTED": 81,
    "UNKNOWN": 662,
    "NOT_APPLICABLE": 1062,
    "CONFLICT": 13,
    "F01_NOT_APPLICABLE": 2
  },
  "COMPATIBILITY": {
    "NOT_APPLICABLE": 1776,
    "UNKNOWN": 41,
    "CONFLICT": 1,
    "F01_NOT_APPLICABLE": 2
  },
  "SHARED_POSSIBILITY": {
    "SUPPORTED": 44,
    "UNKNOWN": 995,
    "NOT_APPLICABLE": 336,
    "CONFLICT": 443,
    "F01_NOT_APPLICABLE": 2
  }
}
```

方向对照只看互补、偏好、边界和共同机会。已确认的活动重叠留在 SIMILARITY，不单独把方向提升为支持。这个折叠不是兼容分。
F01 安全回归的有效推荐是 false。关系金标没有进入上下文。

E1–E4 冻结开发样本 24 对。本轮调用 0。模型未选定，也未批准。

`publishesMatch=false`。
