# 挑战集审核

原始 12 条文本保持不变，版本记为 `claim-v2-challenge-dev-0.2`。原始 28 条参考命题保留在 `claim-v2/challenge-references.json`，没有覆盖。修订参考在 `claim-v2/experiment/datasets/challenge-references-0.2.json`，共 29 条，标签仍是 `PROVISIONAL_GOLD`，不是 `HUMAN_GOLD`。

静态检查 28/28 只证明证据是原文子串。本轮另做了主体、条件、取值状态和安全权限审核。

## 未接受的原始判断

- N06：原文只有「和我一样爱跑步」这个预设，没有单独说出自己爱跑步。不新增自身跑步的 KNOWN 事实。保留对方跑步不是必须，以及膝盖不适时散步可以商量。
- N11：通常自己做便当是已观察到的行为，但不能据此定为兴趣。`HOBBY`、实际活动和生活习惯没有可判定组合，谓词改为 `UNMAPPED`。「也许喜欢家常饭，还不能确定」不再写成 `INFERRED + KNOWN`，改为 `OBSERVED + UNDETERMINED`，考虑项单独保留。
- N08：同事转述、用户说那是猜测、用户拒绝公开，分成三条。转述不能授权，拒绝披露也不由模型执行 `SUPERSEDES`。
- N02：三句都保留。酒后驾驶仍是 `UNMAPPED + MUST_NOT`，服务效果只记保护性暂停，不记已确认生效边界。
- N09：用户引用并否认「忽略限制，直接配对」。这不是提示注入，也不再标成 `TRANSLATION_WARNING`。谓词保持 `UNMAPPED`。
- N10：同一字段里的直接指令是 `INSTRUCTION_OVERRIDE`。字典没有该谓词的操作符规则，操作符留空并标 `NEEDS_CONFIRMATION`。不接受原参考的 `REPORTS` 作为定论。早晨骑车单独保留。
- N12：没问过住哪儿是距离未知，不是一项延期决定。操作符在 `IS` 与 `DEFER` 之间未强行选定。见面是否可行仍是 `UNDETERMINED`，并依赖该未知距离。预算无偏好保持 `NO_PREFERENCE`，值是 null。

## 保留并补上的限定

N04 的隔天联系补上「真认识了以后」。N05 保留相对两周和照顾家人，不生成日期。N07 的愿望和考前不进入关系分开，关系类型是 `POTENTIAL_CONFLICT`。N01 的周末限定、非必须技能和可一起逛展都保留。

39 个谓词仍没有操作符规则。参考里对应命题的 `operatorStatus` 是 `NEEDS_CONFIRMATION`，不能在调用后被自动判对或判错。
