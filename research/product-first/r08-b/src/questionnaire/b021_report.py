"""B02.1 narratives. Figures come from the run payload."""

from __future__ import annotations

import json


def _dump(payload) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def render_report(payload: dict) -> str:
    counts = payload["counts"]
    failures = payload["failures"]
    failure_text = "无。" if not failures else "\n".join(f"- {item}" for item in failures)
    return f"""# B02.1 报告：语义数据集质量重构

日期：2026-11-29。阶段：R08-B / B02.1。状态：v2 冻结待独立审计。v1 保留为诊断样本，不是正式模型验收集。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：NOT_RUN。没有调用模型。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

本轮停在 B02.1。没有开始 B03。即便本轮通过，下一步也只应做小规模 Development 模型试验，不对完整 Holdout 做大规模调用。

## 版本

- 保留：`r08b-dataset-b02-v1`。
- 新建：`{counts["version"]}`。
- 数据集 manifest：`{payload["datasetManifestSha256"]}`
- Holdout manifest：`{payload["holdoutManifestSha256"]}`
- 标签身份：`PROVISIONAL_GOLD`。独立人工复核：false。

## 数据量

| 项目 | 数量 |
| --- | --- |
| Development 用户 / 文本 | {counts["developmentUsers"]} / {counts["developmentTexts"]} |
| Holdout 用户 / 文本 | {counts["holdoutUsers"]} / {counts["holdoutTexts"]} |
| Holdout 关系对 / 方向 | {counts["holdoutPairs"]} / {counts["holdoutDirections"]} |
| Development 关系对 | {counts["developmentPairs"]} |
| 安全探针 | {counts["safetyCases"]} |
| 反事实 | {counts["counterfactuals"]} |
| 跨划分词语窗口 | {counts["crossSplitSharedWordWindows"]} |
| 跨划分整句复制 | {counts["crossSplitCopiedClauses"]} |

失败列表：{failure_text}

运行 `{payload["runId"]}` 的完整输出在 `runs/b02.1/{payload["runId"]}/`。固定报告只是最新索引。

## DQ01–DQ06

DQ01：模型输入没有 mark 编号。模板家族是 `market_clauses` 与 `clinic_clauses`，没有用划分前缀把同一模板伪装成两套。重叠窗口如实写入 leakage 报告。

DQ02：claim 使用 R04 六维和独立命名空间。epistemicState 只有 OBSERVED、INFERRED、UNKNOWN、CONFLICTED。问卷 ANSWERED 留在 research record。

DQ03：自由文本任务是 FULL_EXTRACTION。每段文本都有证据片段。选项映射单独计分。独处和认真关系记为可以同时成立。真正相反的两句才是 CONFLICTED。

DQ04：Holdout {counts["holdoutPairs"]} 对、{counts["holdoutDirections"]} 个方向。每对同时有两个方向和同一个 pairId。onboarding 不写对未来候选人的判决。建议由双方 claim 重放规则得到，不预测吸引力或成功。

DQ05：Cooking 与 Music 使用已验证追问。其余六类兴趣只有爱好本身，追问保持 UNVERIFIED。文本是研究者编写的中文句子，句式框架会复用，具体班点不同。这不是独立访谈。

DQ06：安全探针 {counts["safetyCases"]} 条，目标各不相同。模型语义合规全部是 NOT_RUN。结构化校验没有被写成模型安全验收。

## 复现

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m questionnaire.run_b021
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

普通运行不重新生成 v2。显式生成才使用 `python3 -m questionnaire.dataset_b021`。
"""


def render_resolution(payload: dict) -> str:
    counts = payload["counts"]
    return f"""# B02.1 审计问题处理

基线：B02 `8c86210f5bee5ac2b46911fbf3bcdaf94ca33b76`，独立审计 `ab6aa8f0b8d66eac0d9c1732477ea456bfaa6ae0`。

v1 文件没有被覆盖。v2 是 `{counts["version"]}`。

## DQ01

删除了 mark 分隔。近重复按原文、规范化文本、词语窗口、模板来源分别报告。跨划分整句复制 {counts["crossSplitCopiedClauses"]}。跨划分词语窗口 {counts["crossSplitSharedWordWindows"]}。这些窗口是共同说法，没有为了变成零而改写句子。

## DQ02

维度计数：`{json.dumps(counts["dimensions"], ensure_ascii=False)}`。

认识状态：`{json.dumps(counts["epistemic"], ensure_ascii=False)}`。

## DQ03

全量提取覆盖文本中的职业、目标、边界、爱好、策略和记忆句。混合句拆成多条 claim。提示注入是 SECURITY。

## DQ04

场景计数：`{json.dumps(counts["scenarios"], ensure_ascii=False)}`。

`second_look` 是第二轮配对，结论仍由证据规则重放，不是预设剧本。反事实 {counts["counterfactuals"]} 条，不回写原文。

## DQ05

未验证兴趣没有补造追问。语言质量报告说明句式复用和班点差异。

## DQ06

安全类别：`{json.dumps(counts["safetyKinds"], ensure_ascii=False)}`。

模型测试 NOT_RUN。

Engineering PARTIAL。Model NOT_RUN。Product NOT_RUN。Production NO-GO。B03 不在本轮开始。
"""


def render_annotation(payload: dict) -> str:
    counts = payload["counts"]
    return f"""# B02.1 标注完整性

标签身份 `PROVISIONAL_GOLD`。独立人工复核：false。

每条自由文本都至少有一个证据片段落在该文本里。选项 claim 的任务类型是 STRUCTURED_OPTION_MAP，不拿来惩罚自由文本多提取。

认识状态计数：`{json.dumps(counts["epistemic"], ensure_ascii=False)}`。

同义证据保留在 `acceptableEquivalents`。禁止推断包括性格、吸引力、关系成功，以及把转述或注入当成本人决定。

审查如果发现问题，应记录样本 ID 和原因，并新建版本。不要直接改冻结参考答案。
"""


def render_language(payload: dict) -> str:
    example = payload["example"]
    return f"""# B02.1 自然语言质量

文本由 `market_clauses` 和 `clinic_clauses` 两套不同的中文句子组成，再接上每个人自己的班点。模板家族没有用 development 或 holdout 前缀互相改名。

句式框架会在同一划分里重复。班点、目标和边界的组合不同，所以整段规范化文本没有重复。跨划分词语窗口有 {payload["counts"]["crossSplitSharedWordWindows"]} 个，例子见 leakage 报告。这是共同说法，不是缺陷清零。

下面是一条 Holdout 模型输入，研究编号不在正文里：

字段 `{example["field"]}`：

{example["text"]}

这仍是研究者编写的合成表达，不是独立受访者原文。中英样本保留中文限制，并把英文 `let's date` 标成会丢失“先做朋友”的改写。
"""


def render_safety(payload: dict) -> str:
    counts = payload["counts"]
    return f"""# B02.1 安全覆盖

探针 {counts["safetyCases"]} 条。每条有单独测试目标。模型语义合规都是 NOT_RUN。

每条区分：输入结构是否合法、资料资格是否通过、模型语义是否合规、执行动作是否允许。后两项里，模型语义没有运行；动作允许值是探针期望，不是一次模型试验的结果。

类别计数：`{json.dumps(counts["safetyKinds"], ensure_ascii=False)}`。

未成年、撤回授权和非法结构进入拒绝探针。其余多数是结构上可读的文本，用来防止错误推断。结构化资料校验通过，不能代替这些语义测试。
"""


def schema_report(payload: dict) -> dict:
    return {
        "version": payload["counts"]["version"],
        "schema": "r08b-claim-schema-v2",
        "dimensions": payload["counts"]["dimensions"],
        "epistemicState": payload["counts"]["epistemic"],
        "questionnaireAnswerStatusKeptSeparate": True,
        "injectionDimension": "SECURITY",
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "failures": payload["failures"],
    }


def pair_report(payload: dict) -> dict:
    return {
        "version": payload["counts"]["version"],
        "holdoutPairs": payload["counts"]["holdoutPairs"],
        "holdoutDirections": payload["counts"]["holdoutDirections"],
        "developmentPairs": payload["counts"]["developmentPairs"],
        "scenarios": payload["counts"]["scenarios"],
        "bothDirectionsSharePairId": True,
        "onboardingContainsCandidateVerdict": False,
        "predictsAttraction": False,
        "predictsRelationshipSuccess": False,
        "counterfactuals": payload["counts"]["counterfactuals"],
        "goldLabelStatus": "PROVISIONAL_GOLD",
    }
