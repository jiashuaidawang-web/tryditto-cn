# B04-C02 反例复现

日期：2026-11-30。基线：`f56db578b92cd19c1dab040abf880d1273c39993`。复现发生在修改消费契约之前，使用当时的 `assess_discovery_pair`、`structured_features` 和 `draft_experience_opportunity`。没有为了凑失败而改断言。

## 已复现

| 反例 | 实际结果 |
| --- | --- |
| 保留 Claim ID，把已授权活动 `cooking` 改成 `skydiving` | 仍 `DISCOVERY_ELIGIBLE`，原因空 |
| 把已确认硬边界的 polarity 从 `MUST_NOT` 改成 `PREFERS` | 边界对从 `DISCOVERY_REJECT` 变成 `DISCOVERY_ELIGIBLE` |
| 删除已确认硬边界，并同步收掉许可引用 | 边界对变成 `DISCOVERY_ELIGIBLE` |
| 把已确认活动改成 `UNCONFIRMED` | 仍进入 |
| 把已确认活动改成 `UNKNOWN` | 仍进入 |
| 替换 Evidence 引用 | 仍进入 |
| `structured_features` 读取未进入许可列表的活动 | `unlisted_secret` 出现在特征里 |
| 账号 `ownerId` 改成别人 | 仍进入 |
| 回执来源改成问卷、快照仍是复核合成 | 仍进入 |
| 账号 consent 缺失 | 仍进入 |
| 账号 consent 为 `UNKNOWN` | 仍进入 |
| 输入 `schemaVersion` 与快照不一致 | 仍进入 |
| 用户列表把 `c01-u01` 再放一次 | 枚举不报错，合格格从正常规模升到 823 |
| 枚举键是 `u01>u02`，输入内容却是反向那一份 | 该格仍进入 |
| 烹饪 `DOES` 加现场演出 `ATTENDS`，且全局愿意 | 旧启发式给出 `COMPLEMENTARY` |

快照授权记录只有 Claim ID、所有者、谓词和来源。完整 `knowledgeView` 的 object、polarity、确认状态和证据不在摘要里。召回函数直接读 claims 列表。

## 未复现为放行

这些反例在修改前已经被别的检查挡住，不能写成新的失败：

- 改活动的 `allowedPurposes`：`PURPOSE_NOT_AUTHORIZED`，不进入。
- 未确认且未知的硬边界：`structured_features` 的 `hardFilters` 仍是空的。
- 两份输入不是互反方向、pairId 不同、purpose 不同、主体被清空、自配：分别因回执、快照或 `SELF_PAIR` 不进入。

## 修复后

`b04-c02-dev-0.2` 的快照绑定知识内容摘要和证据引用摘要。同一组篡改不再进入，原因包含 `KNOWLEDGE_CONTENT_MISMATCH`。删掉已确认边界后，许可集合和快照授权集合不一致，原因是 `PERMITTED_CLAIMS_DO_NOT_MATCH_SNAPSHOT`。

账号归属、未识别同意、协议版本、回执来源和快照来源、重复回执、重复用户、枚举键不一致都会阻断。重复用户现在直接失败，不再变成更多合格格。

旧的 `draft_experience_opportunity` 仍会把没有活动关联的 `DOES/ATTENDS` 判成互补。C02 的 `experience_opportunities` 对烹饪和现场演出给出 `NO_KNOWN_RELATION` / `EXPLORATORY`。全量实验里，这种假互补的数量是 0。

`b04-c01-dev-0.1` 的历史输入没有内容摘要，不能事后证明当时的正文没被换过。该版本资产保持原样，新的召回只消费 0.2。
