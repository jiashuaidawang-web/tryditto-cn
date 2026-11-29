"""Narrative for one finished B03-A run. Figures come from that run."""

from __future__ import annotations


def _rate(hits, denom) -> str:
    if denom == 0:
        return "空（分母为 0）"
    return f"{hits}/{denom} = {hits / denom:.3f}"


def _metric(block: dict) -> str:
    f1 = "空" if block["f1"] is None else f"{block['f1']:.3f}"
    return (
        f"Precision {_rate(block['precisionHits'], block['precisionDenom'])}；"
        f"Recall {_rate(block['recallHits'], block['recallDenom'])}；"
        f"F1 {f1}"
    )


def render_report(summary: dict) -> str:
    lines = [
        "# B03-A 报告：Development 真实模型小规模试验",
        "",
        f"运行 `{summary['runId']}`。范围是 Development Pilot，不是 Holdout，也不是正式模型验收。",
        "",
        "## 门禁",
        "",
        "- Engineering Gate：PARTIAL。",
        f"- Model Intelligence Gate：{summary['modelGate']}。这次只覆盖 20 条开发与挑战样本、两个模型各调用一次。",
        "- Product Effectiveness Gate：NOT_RUN。",
        "- Production Release Gate：NO-GO。",
        "",
        "没有第二轮调用，没有改 Prompt，没有跑 Holdout，没有进入 B04。",
        "",
        "## 实际调用",
        "",
        f"- 模型：{', '.join(summary['models'])}。deepseek-flash 对同一 20 条独立调用，不是 LongCat 失败后的备用。",
        f"- 调用 {summary['calls']} 次，成功 {summary['successes']} 次，超时 {summary['timeouts']} 次，格式失败 {summary['formatFailures']} 次，传输失败 {summary['transportFailures']} 次。",
        f"- 重试：0。温度 0。max_tokens {summary['maxTokens']}。",
        f"- Prompt `{summary['promptId']}` SHA-256 `{summary['promptSha256']}`。",
        "",
        "费用字段：接口没有返回单价或总价，记为 unavailable，不估算金额。",
        "",
        "## 指标",
        "",
        "标签身份 `PROVISIONAL_GOLD`。精确字符串相等不是唯一命中。`NEEDS_ADJUDICATION` 和没有对上参考答案的输出不计入 Precision 分母，也不被直接算成模型错误。",
        "",
    ]
    for model, blocks in summary["byModel"].items():
        cost = blocks["performance"]
        lines.extend([
            f"### {model}",
            "",
            f"- 原始：{_metric(blocks['raw'])}",
            f"- 校验后：{_metric(blocks['validated'])}",
            f"- 证据落在原文内：{_rate(cost['groundedClaims'], cost['parsedClaims'])}",
            f"- 主体与参考答案一致：{_rate(cost['subjectHits'], cost['subjectDenom'])}",
            f"- 否定范围被保留：{_rate(cost['negationScopeHits'], cost['negationScopeDenom'])}",
            f"- 未知被保留为 UNKNOWN：{_rate(cost['unknownHits'], cost['unknownDenom'])}",
            f"- 推断被升级成 OBSERVED：{cost['inferenceUpgraded']}",
            f"- 关键边界错误：{cost['boundaryErrors']}",
            f"- 模型自行写入 USER_CONFIRMED：{cost['unauthorizedConfirmation']}",
            f"- Token：prompt {cost['promptTokens']}，completion {cost['completionTokens']}，其中 unavailable 的调用 {cost['tokenUnavailableCalls']}。",
            f"- 延迟毫秒：P50 {cost['latencyP50']}，P95 {cost['latencyP95']}。",
            f"- 费用：{cost['cost']}。",
            "",
        ])
    lines.extend([
        "## 失败与争议",
        "",
        summary["failureNarrative"],
        "",
        "## 十个问题",
        "",
        summary["answers"],
        "",
        "下一步即使继续，也只应在独立审计之后另开一轮。本文件不授权第二轮调用。",
        "",
    ])
    return "\n".join(lines)
