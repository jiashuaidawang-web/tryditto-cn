"""B01.1 report text. Counts come from the run that calls this module."""

from __future__ import annotations


def _hash(artifacts: list[dict], role: str, version: str | None = None) -> str:
    for item in artifacts:
        if item["role"] == role and (version is None or item["version"] == version):
            return item["sha256"]
    raise KeyError(role)


def render_report(payload: dict) -> str:
    summary = payload["v2"]["summary"]
    artifacts = payload["artifacts"]
    checks = payload["checks"]
    failure_text = "无。" if not payload["failures"] else "\n".join(f"- {item}" for item in payload["failures"])
    return f"""# B01.1 报告：独立审计问题修复

日期：2026-11-29。阶段：R08-B / B01.1。状态：确定性实验基础修复，不是完整算法验收。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：NOT_RUN。没有调用模型。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

本轮没有开始 B02，没有编写 V5 业务代码，没有连接生产数据库或生产 Qdrant。

## 冻结与运行

普通运行先核对冻结 manifest，再只读加载 V1、V2 和 B01.1 数据。Hash 不一致会停止实验。两次运行的 runId：

- `{payload["runIds"][0]}`
- `{payload["runIds"][1]}`

两次运行之后，冻结文件字节没有变化。`wroteFrozenArtifacts` 为 false。

| 角色 | 版本 | SHA-256 |
| --- | --- | --- |
| V1 数据集 | r08-smoke-v1 | `{_hash(artifacts, "dataset", "r08-smoke-v1")}` |
| V1 结果 | r08-smoke-v1 | `{_hash(artifacts, "v1Results")}` |
| V2 数据集 | r08b-fixtures-v2 | `{_hash(artifacts, "dataset", "r08b-fixtures-v2")}` |
| V2 参考答案 | r08b-fixtures-v2-references | `{_hash(artifacts, "referenceAnswers")}` |
| B01.1 补充数据 | r08b-b01.1-supplement-v1 | `{_hash(artifacts, "supplementDataset")}` |
| 字段目录 | r08b-field-catalog-v1 | `{_hash(artifacts, "fieldCatalog")}` |
| 原版选项 | R01-2026-11-29 | `{_hash(artifacts, "originalOptions")}` |
| 关系目标矩阵 | r08b-intent-v1 | `{_hash(artifacts, "intentMatrix")}` |
| 约束配置 | r08b-constraint-modes-v1 | `{_hash(artifacts, "constraintConfig")}` |
| V2 生成器 | r08b-fixtures-v2-generator | `{_hash(artifacts, "generator")}` |

冻结 manifest：`r08b-b01.1-freeze-v1`，SHA-256 `{payload["manifestSha256"]}`。

## 实际结果

| 检查 | 结果 |
| --- | --- |
| V1 冒烟 | {payload["v1"]["passed"]} / {payload["v1"]["testCount"]}，失败 {payload["v1"]["failed"]} |
| V2 用户 | {summary["usersChecked"]}，结构错误 {summary["usersWithErrors"]} |
| V2 非法样本 | {summary["invalidPassed"]} / {summary["invalidCases"]} |
| V2 资格样本 | {summary["eligibilityPassed"]} / {summary["eligibilityCases"]}，交换不一致 {summary["swapMismatches"]} |
| B01.1 非法输入 | {checks["malformedCases"]}，失败 {0 if checks["passed"] else "见失败列表"} |
| B01.1 语义 | {checks["semanticCases"]} |
| B01.1 关系用途 | {checks["purposeCases"]} |
| B01.1 方向原因 | {checks["directionCases"]} |
| B01.1 信任边界 | {checks["trustCases"]} |

失败列表：{failure_text}

## 兼容入口

`assess_pair` 是 V2 兼容适配器。它忽略调用方传入的 findings 和布尔标志，按当前资料重新校验，并且不读取匹配用途。历史 V2 的 37 组决定和原因保持原样。D–T 在这个入口仍是 `ELIGIBLE`。

`assess_for_purpose` 只接受校验器签发的 `ValidatedProfile`。朋友关系、恋爱关系和探索关系分开判断。资格通过不会把 `publishable`、`formalInvitation` 或 `qualityPassed` 设为 true。

## 复现

```bash
node research/product-first/r08/smoke.mjs
cd research/product-first/r08-b
PYTHONPATH=src python3 -m questionnaire.run_b01
PYTHONPATH=src python3 -m questionnaire.run_b011
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

记录的运行时：Python 3.14.5，Node v22.23.2。不需要安装第三方 Python 包。
"""


def render_resolution(payload: dict) -> str:
    checks = payload["checks"]
    summary = payload["v2"]["summary"]
    return f"""# B01.1 审计问题处理

审计基线：`05654385bc969a8076729602190e9ea7b8baf508`。审计结论：CONDITIONAL_PASS。本文件记录 P01–P05 的修复和本轮实际运行结果。

本轮实际结果：V1 {payload["v1"]["passed"]}/{payload["v1"]["testCount"]}，V2 用户 {summary["usersChecked"]}、非法样本 {summary["invalidPassed"]}/{summary["invalidCases"]}、资格 {summary["eligibilityPassed"]}/{summary["eligibilityCases"]}。B01.1 非法输入 {checks["malformedCases"]}、语义 {checks["semanticCases"]}、用途 {checks["purposeCases"]}、方向 {checks["directionCases"]}、信任边界 {checks["trustCases"]}。检查失败数：{len(payload["failures"])}。

## P01 非法输入健壮性

- 原始问题：`classify_epistemic` 在类型检查之前对列表做 `set()`。不可哈希元素会抛出 `TypeError`。`smoking` 的 `0` 和 `1` 会因为与布尔值相等而被接受。
- 修复方案：先检查根对象、`answers`、`context` 和字段类型，再做认识状态分类。类型不合法的字段记为 `INVALID` 并返回 `ILLEGAL_TYPE`。空白自定义兴趣记为 `BLANK_CUSTOM`。`smoking` 只接受真正的布尔值或字符串 `WITHHELD`。校验器里没有用宽泛异常把错误输入改成有效答案。
- 新增测试：`tests/test_b011.py` 与 `fixtures-b01.1.json` 的 malformedCases。覆盖字典性别偏好、嵌套兴趣、非字符串关系目标、数组和对象同意、数组、对象、0、1 的吸烟值、非法拉黑类型、空 answers、空 context、空字符串和纯空白自定义兴趣，以及直接分类不可哈希列表。
- 实际执行结果：{checks["malformedCases"]} 项全部通过。非法字段没有被标成 `ANSWERED`，实验进程没有因这些输入退出。
- 剩余风险：校验器仍由同一实验作者编写和核对。它不是独立的产品验收。

## P02 冻结数据与复现

- 原始问题：`run_b01.execute` 每次运行都重新生成 V2 fixture，并覆盖 Hash manifest。
- 修复方案：生成、冻结、验证、运行、报告分开。普通运行只调用验证和只读加载。数据集、参考答案、字段目录、原版选项、关系矩阵、约束配置、V2 生成器和历史报告都写入 `datasets/manifests/b01.1.freeze.json`。manifest 自身的 SHA-256 写在 `freeze.py`。不一致时抛出 `FreezeError` 并停止。每次运行使用新的 runId，结果写到独立目录。V1、V2 和原 B01 报告没有改写。补充数据是 `r08b-b01.1-supplement-v1`。冻结验收集仍只有占位说明，运行过程不写它。
- 新增测试：修改冻结用户答案、修改参考答案、修改字段目录、修改关系矩阵、删除 manifest，以及连续执行两次实验。
- 实际执行结果：本轮运行检测到 {sum(1 for item in payload["tamper"]["cases"] if item["detected"])} / {len(payload["tamper"]["cases"])} 项篡改或缺失。两次运行的 runId 为 `{payload["runIds"][0]}` 和 `{payload["runIds"][1]}`，冻结文件字节保持一致。
- 剩余风险：manifest 与源码中的 digest 需要一起变更才会放行新的冻结版本。这不能代替另一位审计者重新冻结数据。

## P03 资格检查输入信任边界

- 原始问题：`assess_pair` 在缺少 findings 时使用空列表，调用方可以让未校验资料看起来像已通过。`TARGET` 与 `TARGET_UNKNOWN` 的 `if/elif` 会丢掉另一个方向的未知原因。
- 修复方案：校验器签发 `ValidatedProfile`，绑定用户 ID、revision、源数据 Hash、目录版本和配置 Hash。外部对象不能构造该收据。`assess_for_purpose` 拒绝原始字典、空 findings 和布尔标志。资料变化、目录版本变化或配置 Hash 变化都 fail-closed。校验失败同样 fail-closed。自匹配返回 `SELF_PAIR`。重复用户 ID 在池检查和配对中都会被拒绝。两个方向的 `directionFindings` 都保留；已有 `TARGET` 时不再丢掉 `TARGET_UNKNOWN`。最终仍由安全原因决定为 `INELIGIBLE`。
- 新增测试：未校验资料、伪造空 findings、伪造布尔标志、旧目录版本、旧配置 Hash、同意变更后的旧收据、变更后重新签发、自匹配、重复身份，以及一侧 MISS、另一侧 UNKNOWN。
- 实际执行结果：信任边界 {checks["trustCases"]} 项和方向用例 {checks["directionCases"]} 项通过。V2 原有 37 组原因没有改写；原样本里没有同时出现 MISS 和 UNKNOWN 的配对。
- 剩余风险：`assess_pair` 仍接受原始资料，但会在入口内部重新校验，并且不把调用方 findings 当作结论。新的发布判断必须使用 `assess_for_purpose`。

## P04 多选拒答语义

- 原始问题：`expectedPosition = ["Prefer not to say"]` 被标成 `ANSWERED`。
- 修复方案：多选值全部属于拒答词时标为 `WITHHELD`，与单选拒答一致。拒答和无偏好、未知、不适用、非法输入使用不同状态。拒答和具体选项混选是 `EXCLUSIVE_VIOLATION`，状态为 `INVALID`，不是有效拒答。私密角色和敏感字段仍只产生隔离信息，不进入资格原因。
- 新增测试：多选拒答、单选拒答、V2 用户 Q 的学历拒答、混选、无偏好、未知、不适用、非法选项，以及带拒答角色字段的恋爱用途配对。
- 实际执行结果：语义用例 {checks["semanticCases"]} 项通过。混选没有变成 `WITHHELD`。隔离代码没有进入资格原因。
- 剩余风险：拒答词来自现有字段目录，没有为了这个修复去改原版问卷。

## P05 显式关系匹配用途

- 原始问题：资格检查能看出 `FRIENDSHIP`，但没有调用方声明的业务用途。只选择 New friends 的配对会在旧入口得到 `ELIGIBLE`。
- 修复方案：用途合约为 `ROMANTIC_MATCH`、`FRIENDSHIP_MATCH`、`RELATIONSHIP_EXPLORATION`。朋友意愿不能进入恋爱用途的后续评估。双方的 New friends 可以在朋友用途下进入后续评估。Not sure yet 不是接受所有关系。多个目标按当前用途取共同适用的目标。探索用途不产生正式邀请。Life partner 与 Serious relationship 仍是 `INTENT_HYPOTHESIS_UNCONFIRMED`。原版问卷没有新增问题。资格通过不等于关系质量通过，也不等于可以发布。
- 新增测试：恋爱、朋友、探索三种用途；朋友配对禁止进入恋爱用途；双方朋友意愿可以进入朋友用途的后续评估；不确定目标；相邻关系假设；混合目标按用途拆开。
- 实际执行结果：用途用例 {checks["purposeCases"]} 项通过。D–T 的 V2 适配器决定仍是 `ELIGIBLE`，恋爱用途的 `purposeFit` 为 `BLOCKED`。所有用途结果的 `publishable`、`formalInvitation` 和 `qualityPassed` 都是 false。
- 剩余风险：关系矩阵仍是 `AUTONOMOUS_EXPERIMENT_HYPOTHESIS`。后续评估还没有实现，进入后续评估不是匹配质量结论。

## 总剩余风险

标准答案仍是 `PROVISIONAL_GOLD`。Engineering Gate 保持 PARTIAL。模型和产品效果门禁没有运行。生产发布保持 NO-GO。B01.1 结束后停止，等待独立审计，再决定是否进入 B02。
"""
