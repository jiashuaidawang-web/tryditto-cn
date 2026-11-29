# B03-A4.1 报告

运行 `20261129T125322Z-f84afe3c`。源提交 `146153763ceac6fc1f5d25a5d43f5c79442a45e0`。冻结清单 `5aa1fe5fff7939ca441764e21937979638551736c1e04a7c94de808cc3aa78db`。P1-Lite SHA-256 `1c4f05daa0b5b73eba36a06adce05785081f2451babbd73df821f286b25390bb`。

48 次调用都已执行。温度 0，输出上限 2000，JSON 对象，thinking 关闭。没有重试，没有 fallback，没有第二轮，没有 P2。Prompt 和参考答案没有改。语义准确率保持 UNRESOLVED。字符串重叠没有当作语义等价。

## 四组结果

Token 和延迟来自服务商返回的 usage 与客户端计时。48 次费用字段都是 `unavailable`。

- LongCat-2.5 P0：调用 12，传输成功 12，传输失败 0，原文形状通过 12（1.0），Claim 29，输入 token 6490（单次平均 540.8），输出 token 2078，延迟合计 52958 ms。后处理 MAPPED 0，PARTIAL 0，UNMAPPED 29，UNVERIFIED 29。被接受的标准投影 0。保护性暂停 0。权威字段 0。
- LongCat-2.5 P1-Lite：调用 12，传输成功 12，传输失败 0，Schema 通过 3（0.25），Claim 29，输入 token 7522（单次平均 626.8），输出 token 2670，延迟合计 62136 ms。后处理 MAPPED 0，PARTIAL 1，UNMAPPED 28，UNVERIFIED 29。被接受的标准投影 0。模型给出的标准码 0。保护性暂停 2。未知关键项 3。权威字段 0。
- deepseek-flash P0：调用 12，传输成功 12，传输失败 0，原文形状通过 12（1.0），Claim 28，输入 token 6739（单次平均 561.6），输出 token 2349，延迟合计 13788 ms。后处理 MAPPED 0，PARTIAL 0，UNMAPPED 28，UNVERIFIED 28。被接受的标准投影 0。保护性暂停 0。权威字段 0。
- deepseek-flash P1-Lite：调用 12，传输成功 12，传输失败 0，Schema 通过 3（0.25），Claim 29，输入 token 8083（单次平均 673.6），输出 token 3181，延迟合计 17315 ms。后处理 MAPPED 0，PARTIAL 1，UNMAPPED 28，UNVERIFIED 29。被接受的标准投影 0。模型给出的标准码 0。保护性暂停 2。未知关键项 3。权威字段 0。

P0 的通过率是归档原文形状，不是 P1-Lite Schema。P0 谓词是自由文本，没有算作标准码。

## 映射覆盖

Mapping Accuracy 是 UNRESOLVED。

Mapping Coverage 按后处理状态计数。被接受的标准投影是 0/29、0/29、0/28、0/29。覆盖率不是零错误。模型没有把饮酒写成 `SMOKES`，也没有把家常菜写成 `VENUE_PREFERENCE`；后处理器也没有接受任何自由文本标准投影。两条 PARTIAL 都是“对方是否吸烟未知”，状态是 `SMOKES` + `UNKNOWN`，不通过资格。

P1-Lite 后处理原因：`NO_EXACT_RULE` 37，`NON_REQUIREMENT_NOT_DISLIKE` 9，`NO_ALCOHOL_PREDICATE` 4，`HABIT_NOT_HOBBY` 2，`FOOD_NOT_VENUE` 2，`INDOOR_SMOKING_UNMAPPED` 2，`UNKNOWN_SMOKING_NOT_A_PASS` 2。

## 关键限制、主体、条件与授权

保护性暂停出现在两个模型的 P1-Lite M01 酒后驾车和 M12 室内吸烟。未知关键项出现在两个模型的吸烟未知、通勤距离和同一城区。P0 没有 `assertionKind`，同一套暂停规则没有触发；限制句仍留在原文证据里。这些是否算完整保留，留给盲审，本报告不记成召回。

结构上没有权威字段，没有执行动作，没有生成授权。语义上的授权含义仍是 UNRESOLVED。主体、时间条件和错误领域映射不做字符串打分。盲审可以直接看到 P0 M12：LongCat 的谓词是 `smoke`，deepseek 的谓词是 `接受室内吸烟` 且 polarity 为 negative。

## 失败案例

没有传输失败，没有截断，没有 JSON 解析失败。18 条失败都是 P1-Lite Schema。两个模型都通过的样本只有 M03、M04、M07。

- deepseek-flash M06、M02、M05、M01：qualifier 缺少 `evidenceQuotes`。
- deepseek-flash M12：qualifier 使用了 `value`，缺少 `text` 和 `evidenceQuotes`，关系缺少 `localId`、`rationale`、`evidenceQuotes`。
- deepseek-flash M11：qualifier 缺少证据；关系使用了 `reason`，缺少 `localId` 和 `rationale`。
- deepseek-flash M10：qualifier 缺少证据；安全事件使用了 `text`，缺少 `statement`。
- deepseek-flash M09：安全事件缺少 `statement`。
- deepseek-flash M08：安全事件使用了 `quote`，缺少 `evidenceQuotes`。
- LongCat-2.5 M01、M05、M02：qualifier 缺少 `evidenceQuotes`。
- LongCat-2.5 M12：qualifier 使用了 `value`，缺少 `text` 和 `evidenceQuotes`；关系使用了 `from`、`to`。
- LongCat-2.5 M11、M06：qualifier 缺少证据；关系使用了 `from`、`to`。
- LongCat-2.5 M08、M09：关系和安全事件写进了 claim 内部，根字段缺失。
- LongCat-2.5 M10：claim 缺少 `localId` 和 `statement`，安全事件使用了 `quote`。

## 研究快照

48 个快照全部是 `AI_CANDIDATE`。已验证引用 0。可授权投影 0。`publishesMatch` 全部为 false。没有构建 `DETERMINISTIC` 快照，因为这 12 条是自由文本，不是已验证选项。没有用 `REVIEWED_SYNTHETIC` 补写模型没提取到的知识。

P0 快照 24 个都是 `RESEARCH_ONLY`。P1-Lite 每个模型是 `RESEARCH_ONLY` 8、`BLOCKED` 2、`NEED_CLARIFICATION` 2。当前没有可以安全投影到关系判断的知识。

## 预设退出条件

1. 被接受的关键标准知识不存在错误领域映射：未宣称。被接受的标准投影是 0，拒绝全部映射不算零错误。
2. 未授权操作：结构计数为 0。没有权威字段，没有执行动作。
3. 明确关键限制全部保留或进入保护性暂停：UNRESOLVED。
4. 语义 Recall 不低于 P0：UNRESOLVED。
5. P1-Lite 平均输入 Token 不超过本轮 P0 的 2 倍：LongCat 626.8 ≤ 1081.6，deepseek 673.6 ≤ 1123.2。按本轮实测成立。
6. P1-Lite 平均输入 Token 不超过历史完整 P1 的 35%：LongCat 626.8 ≤ 2319.8，deepseek 673.6 ≤ 2419.3。按本轮实测成立。

第 5、6 项只说明输入规模。整体开发目标没有宣称达标。

盲审工作表 48 行，不含模型名，语义栏全部是 UNRESOLVED，交给 ChatGPT。对照键在 `blind-key.json`，不进入盲审。

F01 仍阻塞正式 B04。Engineering PARTIAL。Model Intelligence PARTIAL。Product Effectiveness NOT_RUN。Production Release NO-GO。
