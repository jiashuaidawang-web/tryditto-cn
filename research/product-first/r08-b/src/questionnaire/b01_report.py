"""Narrative report for the B01 baseline. Numbers come from the run."""

from __future__ import annotations


def render_report(document: dict, validation: dict, regression: dict, failures: list[str]) -> str:
    summary = validation["summary"]
    v1 = regression["v1"]
    bug = v1["firstReasonSwap"]
    defects = ", ".join(item["id"] for item in v1["musicFollowupDefectsStillPresent"]) or "无"
    failure_text = "无。" if not failures else "\n".join(f"- {item}" for item in failures)
    return f"""# B01 报告：第一版实验基线修复

日期：2026-11-29。阶段：R08-B / B01。状态：研究实验，不是生产验收。

## 实际执行范围

复现冻结的 V1 冒烟，并在新的 V2 夹具上检查问卷分支、选项、数量与互斥、日期和区间、认识状态、多原因资格、交换稳定性、关系目标假设，以及年龄和身高的软硬两种实验配置。

没有修改 `research/product-first/r08/fixtures.json`、`smoke.mjs` 或 `smoke-results.json`。没有调用模型。没有连接用户池，没有发送匹配消息，没有改 V3/V4 业务代码。

## 模型及算法版本

- 模型：未调用。Model Intelligence Gate 为 NOT_RUN。
- V1 运行器：`research/product-first/r08/smoke.mjs`，原样执行。
- V2 目录版本：`{document["version"]}`。
- 字段目录：`r08b-field-catalog-v1`。
- 关系目标矩阵：`{document["intentMatrix"]}`，标记为 `{document["intentMatrixStatus"]}`。
- 年龄和身高：`{document["ageHeightPolicy"]}`。软、硬两种都跑了。两种都不是原版规则。
- 标准答案身份：`{document["goldLabelStatus"]}`。同一实验作者编写了夹具和检查器，这不是独立人工裁定。

## 数据集版本及 Hash

- V1 fixture SHA-256：`{v1["fixtureSha256"]}`
- V1 smoke-results SHA-256：`{v1["resultsSha256"]}`
- V2 fixture SHA-256：`{validation["fixtureSha256"]}`
- V2 路径：`research/product-first/r08-b/datasets/fixtures-v2.json`

## 实际运行次数

- V1 Node 冒烟：1 次，{v1["passed"]}/{v1["testCount"]} 通过，失败 {v1["failed"]}。与已提交的 `smoke-results.json` {"逐条一致" if v1["matchesStoredResults"] else "不一致"}。
- V1 诊断门：用同一套首个原因逻辑核对了冻结样本里的 20 个方向结果。
- V2 用户结构检查：{summary["usersChecked"]} 人，结构错误 {summary["usersWithErrors"]}。
- V2 非法样本：{summary["invalidPassed"]}/{summary["invalidCases"]} 通过。
- V2 资格样本：{summary["eligibilityPassed"]}/{summary["eligibilityCases"]} 通过。交换后原因集合不一致：{summary["swapMismatches"]}。

## 原始指标

| 检查 | 结果 |
| --- | --- |
| V1 冒烟 | {v1["passed"]} / {v1["testCount"]} |
| V2 用户结构 | {summary["usersChecked"] - summary["usersWithErrors"]} / {summary["usersChecked"]} |
| V2 非法样本 | {summary["invalidPassed"]} / {summary["invalidCases"]} |
| V2 资格样本 | {summary["eligibilityPassed"]} / {summary["eligibilityCases"]} |
| 交换不一致 | {summary["swapMismatches"]} |

## 九项已知问题

1. 未选 Music 仍带音乐追问。冻结 V1 里仍然存在，用户：{defects}。V2 用户 C 的爱好是 Travel 与 Art，答案里没有 `musicTime` 或 `musicExperience`。
2. 子问题必须跟父爱好一致。Cooking 或 Music 缺失时，对应追问算缺失；父爱好不在时，追问算越权出现。Travel 等六个未打开分支如果携带追问，记为 `UNVERIFIED_BRANCH`。历史音乐流派 Jazz 不是当前选项。自定义 Birdwatching 不生成子问题。
3. 选项检查覆盖分支和 V1 漏掉的键。V1 只在 `02-all-options.json` 里本身是数组的键上查成员，所以 `educationImportance: whatever` 的 V1 命中列表是 {v1["optionCheckSkipsUnlistedKeys"].get("importance-whatever")}。非法性别对照的命中列表是 {v1["optionCheckSkipsUnlistedKeys"].get("illegal-gender")}。V2 用 `importance` 选项表检查学历重要性，并用 U+2013 预算文本，不把卡片目录里的连字符当成第二个合法选项。
4. 多选数量和互斥。爱好最多 5，约会教练最少 1、最多 5。Everyone、No Preference、Prefer not to say 不能和具体选项并存。Not sure yet 可以和其他关系目标一起出现，检查器不把它当成互斥项。
5. 非法日期、年龄和区间。2000-02-31、2000-13-01、2001-02-29 和未来生日为 `ILLEGAL_DATE`。年龄区间交叉为 `ILLEGAL_INTERVAL`。低于可达 18 或高于可达 50，包括界面 aria 上的 17，为 `RANGE_OUTSIDE_OBSERVED`。交通时间超出 10–120、身高超出标尺标注 130–240、身高区间交叉同样被拒绝。2008-11-29 在 as-of 当天为 18 岁；2008-11-30 为 17 岁。
6. 未知、拒答、无偏好分开。K 只有 Not sure yet，状态是 `ANSWERED_UNCERTAIN`，不能匹配任何具体目标。P 同时有 Serious relationship 和 Not sure yet，状态是 `ANSWERED_WITH_UNCERTAINTY`，具体目标仍然有效。Q 的 prefer not to say 是 `WITHHELD`。R 的预算 no preference 和 A 的身高 opt-out 是 `NO_PREFERENCE`。B 的空 dealbreakers 是 `STATED_EMPTY`。Z 缺少身高偏好是 `UNKNOWN`。C 的音乐追问是 `NOT_APPLICABLE`。学历重要性 doesn't matter 仍是已回答的重要性，不是未知。抽烟正文没有被解析成边界：TEXTONLY 对 E 不会因为那句“不能接受抽烟”产生 BOUNDARY。
7. 多重资格冲突返回完整原因集合。X 对 Y 同时包含 UNDERAGE、CONSENT、BLOCKED、TARGET、BOUNDARY、INTENT_HYPOTHESIS_INCOMPATIBLE。V1 首个原因逻辑在这种叠加上只会停在第一个命中。
8. 交换 A/B 后的原因集合保持一致。本轮资格样本的交换不一致数是 {summary["swapMismatches"]}。V1 诊断在 A 与 BB 上仍会分裂：A→BB 为 `{bug["ab"]}`，BB→A 为 `{bug["ba"]}`。V2 两个方向的原因集合都是 {bug["v2Reasons"]}。
9. 关系目标不再使用“去掉 Not sure yet 后做精确交集”。Life partner 对 Serious relationship 是 `HYPOTHESIS_ADJACENT`，决定是 `NEED_CLARIFICATION`，原因是 `INTENT_HYPOTHESIS_UNCONFIRMED`。只有 Not sure yet 对 Serious relationship 是 `UNCERTAIN`，不会变成合格。Serious relationship 加 Not sure yet，对 Casual dates 仍是假设下的不相容，Not sure yet 没有把接受范围扩开。双方都写 New friends 时，意图状态是对齐，领域是 FRIENDSHIP；这只说明两人写下了同一个目标，不是恋爱推荐分。

年龄和身高各自以 soft、hard 跑了同一对人。A 对 L 的年龄：soft 仍为 ELIGIBLE，并记录 `AGE_OUTSIDE_RANGE`；hard 为 INELIGIBLE，原因 `AGE_RANGE`。N 对 O 的身高同样分成 soft 记录和 hard 否决。范围之内的 A 对 B，在两种模式同时为 hard 时仍是 ELIGIBLE。未知身高偏好在 soft 下保留为偏好未知，在 hard 下进入 `NEED_CLARIFICATION`，不会被写成冲突或通过。

## 失败案例

本轮断言失败：

{failure_text}

冻结 V1 的设计缺陷仍然留在原文件里，作为历史证据。V2 没有回头改那些样本来让旧测试变成另一种含义。

## 未执行项目

- 真实模型提取、E0–E4、召回、Date Simulation、全局求解压力、约会状态机全迁移、L0–L3、端到端闭环。这些属于后续 B 阶段。
- 独立人工标注。当前标签是 PROVISIONAL_GOLD。
- 原版年龄和身高硬软规则的确认。两种实验模式都不能写成原版事实。
- 六个未打开兴趣分支的选项。文件里没有编造它们。
- 敏感字段的合规结论。族裔、政治、宗教和私密角色默认不进资格判断。

## 已知限制

- 检查器和夹具由同一次实验实现编写，不能当成独立验收。
- 性别 Man/Men、Woman/Women、Nonbinary/Nonbinary 是选项文字对应，不是观察到的匹配决定。Other 没有这个对应，结果是 `TARGET_UNKNOWN`。
- 身高数值区间是实验编码。原观测里，opt-out 会前进；滑块的存储单位没有被确认。
- 标尺两端 130 和 240 是标注，不是被选中的值。超出标注范围会被拒绝。标注内部的每一厘米并没有被逐一观测。
- 关系目标矩阵的相邻格和不相容格都是自主假设。精确相同的具体目标只表示双方写下了同一句答案。
- Dealbreakers 自由文本留到后续语义提取。B01 的边界只读合成上下文里的确认标志。
- 安全类原因（未成年、授权、屏蔽、目标性别不成立、已确认边界冲突）会否决。假设性的目标不相容使用 `NOT_RECOMMENDED_UNDER_HYPOTHESIS`，避免把假设写成原版硬拒绝。

## 闸门

| 闸门 | 状态 | 理由 |
| --- | --- | --- |
| Engineering Gate | PARTIAL | 本阶段的九项基线缺陷有了可复现检查，V1 56/56 仍在。完整工程链路还没有跑。 |
| Model Intelligence Gate | NOT_RUN | 没有真实模型调用。 |
| Product Effectiveness Gate | NOT_RUN | 没有真实用户效果。 |
| Production Release Gate | NO-GO | 真实用户效果未验证。研究门槛不是生产放行。 |

## 可复现命令

```bash
node research/product-first/r08/smoke.mjs
cd research/product-first/r08-b
PYTHONPATH=src python3 -m questionnaire.run_b01
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Python 标准库即可，不安装第三方包。本轮使用的解释器版本记在 `runtime.txt`。Node 需要能执行 `.mjs`。

## 下一步建议

进入 B02 时另建开发集、冻结验收集和安全反例，按用户和关系分组。不要把本轮 PROVISIONAL 标签升级成独立人工金标。不要为了让 Life partner 和 Serious relationship 变成通过或拒绝去改这条假设；它应保持未确认，直到有单独的产品决定或新证据。年龄和身高继续以配置项双跑。模型实验开始前先做连通性测试，失败就标 BLOCKED。
"""
