# B04-C02 可信知识消费契约

版本：`b04-c02-dev-0.2`。内容摘要是 SHA-256，用来发现正文变化。它不是授权签名，也不改造生产授权。

## 绑定什么

每条进入快照的已授权 Claim 增加 `contentDigest` 和 `evidenceDigest`。内容摘要覆盖主体、谓词、object、polarity、知识状态、确认状态、关键性、强度、参与方式、动机、具体活动意愿、用途授权、来源、证据引用和范围。

方向回执继续绑定当前快照的修订和摘要。快照摘要已经包含这些 Claim 字段，所以回执间接绑到被消费的正文。

`verify_discovery_knowledge` 要求：

- 许可引用集合等于快照授权 Claim 集合。
- 每个引用恰好对应一条知识，且内容摘要、证据摘要、所有者和来源一致。
- 证据记录存在，并且属于该用户。
- Claim ID、证据 ID 不重复。
- 未出现在许可集合里的 Claim 不进入视图。

硬边界只留在资格侧的受控谓词里。交给召回的公开视图删除 `HARD_BOUNDARY`，`exposesHardBoundaryText=false`。未确认或未知的边界不会变成已确认事实。删掉快照里仍授权的边界，许可集合对不上，资格不能通过。

## 两个版本

`b04-c01-dev-0.1` 仍走原来的发现入口，历史 784 格不被改写。`b04-c02-dev-0.2` 必须通过上面的校验，召回函数只接受带 `VERIFIED_DISCOVERY_KNOWLEDGE` 标记的公开视图。

发现池和决策池仍然分开。发现结果不产生 `RECOMMEND`，`mayEnterCandidatePool` 仍是 false。
