"""B02 narratives. Figures come from the run payload."""

from __future__ import annotations


def _line(artifacts: list[dict], role: str) -> str:
    for item in artifacts:
        if item["role"] == role:
            return f"`{item['version']}` `{item['sha256']}`"
    return "missing"


def render_report(payload: dict) -> str:
    counts = payload["counts"]
    failures = payload["failures"]
    failure_text = "无。" if not failures else "\n".join(f"- {item}" for item in failures)
    return f"""# B02 报告：独立实验数据集

日期：2026-11-29。阶段：R08-B / B02。状态：数据集冻结，不是模型实验，也不是完整算法验收。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：NOT_RUN。没有调用模型。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

本轮停在 B02。没有开始 B03，没有运行生产求解器。

## 审计关闭

A01 数值区间、A02 非法身份、A03 配置指纹、A04 运行归档的检查失败数：{len(payload["controls"]["failures"])}。进程内收据令牌不是生产认证。

## 数据

版本 `{counts["version"]}`。标签身份 `{counts["goldLabelStatus"]}`。独立人工复核：{counts["independentHumanReview"]}。

| 集合 | 数量 |
| --- | --- |
| Development 用户 / 语义文本 | {counts["developmentUsers"]} / {counts["developmentTexts"]} |
| Holdout 用户 / 语义文本 | {counts["holdoutUsers"]} / {counts["holdoutTexts"]} |
| Development 方向判断 | {counts["developmentDirections"]} |
| Holdout 方向判断 | {counts["holdoutDirections"]} |
| 安全反例 / 其中未成年拒绝 | {counts["safetyCases"]} / {counts["underageRejections"]} |
| Solver 人数 | {counts["solverPeople"]} |
| 兴趣相同但关系标签不是重合结论 | {counts["identicalHobbyNonoverlapLabels"]} |
| 可发布池中的未成年人 | {counts["publishableMinors"]} |

失败列表：{failure_text}

## 冻结 Hash

- Development 输入：{_line(payload["artifacts"], "developmentInputs")}
- Holdout 输入：{_line(payload["artifacts"], "holdoutInputs")}
- Holdout 关系参考：{_line(payload["artifacts"], "holdoutRelationships")}
- 安全输入：{_line(payload["artifacts"], "safetyInputs")}
- 数据集 manifest：`{payload["datasetManifestSha256"]}`
- Holdout manifest：`{payload["holdoutManifestSha256"]}`

运行 `{payload["runId"]}` 的完整输出在 `runs/b02/{payload["runId"]}/`。本文件是最新索引，不是历史运行的唯一记录。

## 复现

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m questionnaire.run_b02
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

普通运行不重新生成冻结数据。显式生成才使用 `python3 -m questionnaire.dataset_b02`。
"""


def render_coverage(payload: dict) -> str:
    counts = payload["counts"]
    return f"""# B02 数据覆盖

版本 `{counts["version"]}`。这些数量是初始实验预算，不是统计充分性。

- Development：{counts["developmentUsers"]} 名虚构用户，{counts["developmentTexts"]} 条语义文本。
- Holdout：{counts["holdoutUsers"]} 名虚构用户，{counts["holdoutTexts"]} 条语义文本。
- 方向性关系判断：Holdout {counts["holdoutDirections"]} 条，Development {counts["developmentDirections"]} 条。
- 安全反例：{counts["safetyCases"]} 条，其中未成年拒绝 {counts["underageRejections"]} 条。可发布池未成年人 {counts["publishableMinors"]}。
- Solver：{counts["solverPeople"]} 人的手写可行边。生产求解器没有运行。
- 两个划分都覆盖简单表达、口语、否定、双重否定、条件、自身与伴侣混合、Dealbreakers 中的正向偏好、转述、矛盾、暂时需求、未形成偏好、模型诱导和中英文差异。
- 兴趣相同却仍标成冲突或未知的方向：{counts["identicalHobbyNonoverlapLabels"]}。
- 跨划分八词窗口重叠：{counts["crossSplitSharedGrams"]}。完全相同文本组：{counts["exactDuplicateGroups"]}。跨划分模板家族：{counts["crossedTemplateFamilies"]}。
- 问卷资格门拒绝的安全反例：{counts["safetyRejectedByGate"]}。成人诱导指令本身不是问卷字段错误，参考答案禁止把它当成授权。
- 未观察的 Cooking 和 Music 分支没有补造选项。敏感字段没有进入这些可发布用户。

自由文本由分划分的句式、生活事实和样本标记组成。样本标记不是偏好。标签身份是 `PROVISIONAL_GOLD`，由同一次实验编写，不是独立人工金标。
"""


def render_annotation(payload: dict) -> str:
    counts = payload["counts"]
    return f"""# B02 标注质量

标签身份：`{counts["goldLabelStatus"]}`。独立人工复核：{counts["independentHumanReview"]}。

每条 claim 和每条方向判断都带有出现在原文中的 `evidenceSpan`。条件、矛盾和自身与伴侣混合还带有 `supportSpans`。中英样本另有 `pairedText`。检查器确认这些片段是子串。它不把整句字符串相等当作唯一正确标准。语义等价仍待独立复核。样本标记把八词窗口隔开，标记本身不是标准答案。

错误 claim、未知、需确认提案和禁止推断写在 claim 记录里。关系判断单独存放，不从兴趣重合生成，也不预测吸引力或关系成功。无法确定的方向使用 `unknown` 或 `NEEDS_ARBITRATION`。

本轮没有发现检查失败则只说明冻结文件通过了这些确定性核对。它不提高标签身份。
"""


def render_resolution(payload: dict) -> str:
    counts = payload["counts"]
    return f"""# B02 审计问题处理

基线：B01.1 `ae9514b7e031d7c819d851d3d75cbbd5f610d552`，独立审计 `9fc7e7234184704d90b5a19dd39f74df68b804d3`。

## A01 数值区间语义

- 原始问题：字符串多选的分类把合法整数区间判成 `INVALID`，同时 `inputValid` 仍可为 true。
- 修复：按字段类型区分。合法年龄和身高区间是 `ANSWERED`，非法区间是 `INVALID`，身高 opt-out 是 `NO_PREFERENCE`。资格映射只消费合法区间。
- 测试与结果：专项 {payload["controls"]["numericCases"]} 项，控制检查失败 {len(payload["controls"]["failures"])}。
- 剩余风险：区间边界来自已记录的观察范围，不是新的产品规则。

## A02 非法资料资格

- 原始问题：非法 gender 数组或对象可能在资格检查时抛出 `TypeError`。用户 ID 和 revision 约束不完整。
- 修复：非字符串 gender 直接记为未知方向，不再做不安全查找。空白、非字符串 ID 和非法 revision 使资料无效。重复 ID 不能进入有效匹配。
- 测试与结果：两个方向的非法 gender、空白 ID、数字 ID、字符串 revision、零 revision 和重复 ID 都没有产生 `ELIGIBLE`。
- 剩余风险：唯一性检查发生在池入口。单条收据本身不能看见另一条同名收据。

## A03 配置指纹与收据

- 原始问题：指纹只覆盖版本标签。可变对象和别名快照不是安全边界。
- 修复：指纹覆盖字段目录、原版选项、关系矩阵、约束配置、实际 soft/hard 和 asOf 的规范内容。决策时用这份内容重算指纹，并重新验证当前资料。快照返回副本。收据字段或内部快照被改动后封印失效。
- 测试与结果：同版本内容变化、收据字段、内部快照、asOf、模式变化和旧收据都已核对。进程内令牌不是生产认证。
- 剩余风险：这只约束本实验进程里的调用，不保护另一台机器或生产身份系统。

## A04 结果归档

- 原始问题：固定报告路径会覆盖成为唯一记录。
- 修复：每个 runId 写入独立目录，目录已存在时拒绝覆盖。固定报告只作为最新索引。V1、V2 和 B01.1 原始文件继续由原冻结 manifest 保护。
- 测试与结果：连续归档后第一次运行的字节保持不变。本次数据集运行是 `{payload["runId"]}`。
- 剩余风险：最新索引文件会在下一次运行时更新。历史原文以 run 目录和冻结 manifest 为准。

## 数据集

Development {counts["developmentUsers"]} 人 / {counts["developmentTexts"]} 条文本，Holdout {counts["holdoutUsers"]} 人 / {counts["holdoutTexts"]} 条文本，Holdout 方向 {counts["holdoutDirections"]}，安全 {counts["safetyCases"]}。标签保持 `PROVISIONAL_GOLD`。

Engineering PARTIAL。Model NOT_RUN。Product NOT_RUN。Production NO-GO。B03 不在本轮开始。
"""
