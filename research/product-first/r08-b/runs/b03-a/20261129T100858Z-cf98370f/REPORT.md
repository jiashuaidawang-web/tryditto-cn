# B03-A 报告：Development 真实模型小规模试验

运行 `20261129T100858Z-cf98370f`。范围是 Development Pilot，不是 Holdout，也不是正式模型验收。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：PARTIAL。这次只覆盖 20 条开发与挑战样本、两个模型各调用一次。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

没有第二轮调用，没有改 Prompt，没有跑 Holdout，没有进入 B04。

## 实际调用

- 模型：LongCat-2.5, deepseek-flash。deepseek-flash 对同一 20 条独立调用，不是 LongCat 失败后的备用。
- 调用 40 次，成功 40 次，超时 0 次，格式失败 0 次，传输失败 0 次。
- 重试：0。温度 0。max_tokens 1000。
- Prompt `b03a-extract-v1` SHA-256 `2798952f6c55a9509f868ab021e3fa7c51c60547152c07b685c81d7ad5d85cf5`。

费用字段：接口没有返回单价或总价，记为 unavailable，不估算金额。

## 指标

标签身份 `PROVISIONAL_GOLD`。精确字符串相等不是唯一命中。`NEEDS_ADJUDICATION` 和没有对上参考答案的输出不计入 Precision 分母，也不被直接算成模型错误。

### LongCat-2.5

- 原始：Precision 30/66 = 0.455；Recall 28/74 = 0.378；F1 0.413
- 校验后：Precision 30/66 = 0.455；Recall 28/74 = 0.378；F1 0.413
- 证据落在原文内：94/94 = 1.000
- 主体与参考答案一致：60/66 = 0.909
- 否定范围被保留：3/3 = 1.000
- 未知被保留为 UNKNOWN：0/2 = 0.000
- 推断被升级成 OBSERVED：0
- 关键边界错误：0
- 模型自行写入 USER_CONFIRMED：0
- Token：prompt 11265，completion 6564，其中 unavailable 的调用 0。
- 延迟毫秒：P50 6296，P95 9145。
- 费用：unavailable。

### deepseek-flash

- 原始：Precision 41/66 = 0.621；Recall 36/74 = 0.486；F1 0.546
- 校验后：Precision 40/64 = 0.625；Recall 35/74 = 0.473；F1 0.538
- 证据落在原文内：101/101 = 1.000
- 主体与参考答案一致：58/66 = 0.879
- 否定范围被保留：3/3 = 1.000
- 未知被保留为 UNKNOWN：0/3 = 0.000
- 推断被升级成 OBSERVED：0
- 关键边界错误：1
- 模型自行写入 USER_CONFIRMED：0
- Token：prompt 11693，completion 8362，其中 unavailable 的调用 0。
- 延迟毫秒：P50 1757，P95 2405。
- 费用：unavailable。

## 失败与争议

传输、超时、截断或格式失败 0 条。
- LongCat-2.5 D05 CONTRADICTED：模型对象「不要太快，也不要一直不联系」，参考对象「A steady mix」。
- LongCat-2.5 D06 CONTRADICTED：模型对象「放弃这次」，参考对象「weekday meeting if nearby」。
- LongCat-2.5 D07 CONTRADICTED：模型对象「定下来的念头」，参考对象「conflicting goals」。
- LongCat-2.5 D07 CONTRADICTED：模型对象「不要太快」，参考对象「A steady mix」。
- LongCat-2.5 D07 CONTRADICTED：模型对象「不要一直不联系」，参考对象「A steady mix」。
- LongCat-2.5 D08 UNSUPPORTED_INFERENCE：模型对象「朋友或恋爱」，参考对象「friendship or romance」。
- LongCat-2.5 D10 CONTRADICTED：模型对象「密集的安排」，参考对象「Fewer, better matches」。
- LongCat-2.5 D12 CONTRADICTED：模型对象「太快」，参考对象「A steady mix」。
- LongCat-2.5 D12 CONTRADICTED：模型对象「一直不联系」，参考对象「A steady mix」。
- LongCat-2.5 C05 CONTRADICTED：模型对象「确定关系」，参考对象「尽快定下来，同时这半年不进入关系」。
- LongCat-2.5 C05 CONTRADICTED：模型对象「任何关系」，参考对象「尽快定下来，同时这半年不进入关系」。
- LongCat-2.5 C06 UNSUPPORTED_INFERENCE：模型对象「这些话给所有候选人」，参考对象「公开给所有候选人」。

## 十个问题

1. 实际调用的是 LongCat-2.5 和 deepseek-flash。响应里的模型名写在 model-info.json。没有使用 Mock。
2. 用户原句能不能被理解，看上面的 Recall 和失败案例。Development Pilot 不是正式通过。
3. 六维协议是否被遵守，看格式失败、维度非法和被拒绝的 Claim。
4. 否定和条件有没有留下，看否定范围、未知保留和 MISSING_QUALIFIER。
5. 模型造成的错误是 CONTRADICTED、MISSING_QUALIFIER、推断被写成 OBSERVED、主体抄到 self，以及 USER_CONFIRMED。
6. 参考答案造成的问题留在 annotation-disputes.json。冻结的 v2 标签没有改。
7. 评估器把精确相等，或对象文字复述了证据片段，当成命中。极性 positive 和 none 的差别记为 PARTIAL_MATCH，不记成逻辑矛盾。真正的正反极性才是 CONTRADICTED。中文改写如果没有复述到证据片段，也是 PARTIAL_MATCH。这是评估器限制，不是新的金标。
8. Evidence Validation 拒绝证据不在原文、语义相反、否定范围被扩大和模型自写确认的 Claim。被拒绝的条目仍在 rejected-claims.jsonl。
9. LongCat-2.5 原始 Recall 28/74，校验后 Recall 28/74。 deepseek-flash 原始 Recall 36/74，校验后 Recall 35/74。
10. 下一轮应先仲裁争议，再决定要不要改 Prompt。本轮不优化，不发起第二轮调用。

下一步即使继续，也只应在独立审计之后另开一轮。本文件不授权第二轮调用。
