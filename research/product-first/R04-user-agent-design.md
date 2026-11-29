# R04 User Agent 深度设计
2026-11-29 | 自主设计草案，待产品确认；不代表原版内部实现，不冻结生产架构。
输入：R01、R02、R03 独立报告及 README。旧 V3/V4 不构成约束。
## 1. 定义
每人一个逻辑 User Agent：独立身份、持久状态、证据、授权、关系服务策略、按事件唤醒的推理及行动。不是常驻 LLM、单一 prompt、向量或画像表。六核心沿用 Persona/Taste/Boundary/Intent/Voice/Memory；Voice 是此前 Expression 的统一命名，不是声音克隆。
五层：Evidence（问卷、对话、授权照片、真实反馈）→ Understanding（六维）→ Policy（授权、隐私、策略、工具权限）→ Reasoning（理解、关系假设、澄清）→ Action（参与匹配、辅助、提出更新）。执行必须经过确定性授权闸门。
## 2. 六维模型
Persona：Basic Facts、Interests、Participation、Motivation、Lifestyle、Self Description、Confirmed Traits；直接表达与假设区分。烹饪为朋友做饭说明社交场景，不证明外向或要求伴侣烹饪。
Taste：Exact、Range、Relative、Semantic、Visual、Conditional、No Preference、Unknown、Withheld；偏好对象、强度、适用场景、例外、证据、确认、有效期、权限。自身兴趣不等于伴侣偏好；强度不是硬过滤的充分条件。
Boundary：平台安全约束在独立控制域，Agent 持有只读引用；Blocklist 确定性禁止；明确用户边界、条件边界、待澄清边界；关键事实未知返回 NEED_CLARIFICATION，不视为通过或失败。硬边界不被分数覆盖。
Intent：多关系目标、开放方向、不确定性、关系需求、时间有效性；Not sure 非全接受；Matching Policy 独立，不推断恋爱节奏。
Voice：自我介绍、表达样本、明确沟通偏好、展示授权、辅助方式；单条文本不能推断性格，不冒充用户、不未经同意向他人发送。
Memory：Episodic、Semantic、Preference History、Conversation、Relationship History；真实事件和生成假设分离；单次拒绝不可泛化；详细学习机制留 R07。
外围域：Matching Policy、Date Feasibility、Coach Needs、Consent、Evidence、Version；身份验证/运营独立，敏感字段默认隔离待审查。
## 3. 最小知识单元（概念协议，非物理 schema）
Claim: claimId, userId, dimension, subject, predicate, object, polarity, modality, qualifiers, evidenceRefs, epistemicState, confirmationState, disclosureScope, allowedPurposes, observedAt, validFrom, validUntil, supersedes, revision, policyVersion。证据 ID 由服务端绑定真实来源；模型不得自行创造引用。epistemicState=OBSERVED/INFERRED/UNKNOWN/CONFLICTED；confirmationState=UNCONFIRMED/USER_CONFIRMED/USER_REJECTED；有效状态另存 ACTIVE/SUPERSEDED/REVOKED/EXPIRED。用户直接回答可作为已表达事实，不证明外部客观真实性。非答/拒答/无偏好/不适用显式区分。模型置信度不等于证据真实性。每个推断携带理由及反证，不直接升级硬边界。
Evidence: immutable source reference, source type, owner, capture time, versioned question/option, exact authorized excerpt or protected pointer, purpose/visibility, retention and revocation. 不永久保留已删除的原文；删除/撤权传播至派生 claim、索引、缓存及快照，保留必要非敏感审计记录。
示例：用户选择 Cooking for friends + Down to do this on a date；两条直接表达 claim（为朋友做饭、愿意探索烹饪约会），一条推断（可能喜欢共享烹饪），不得自动生成外向或伴侣必须会做饭。
## 4. 产品追溯 Q01–Q42
Q01 称呼 Persona/身份域；Q02 性别 Persona/资格（自述）；Q03 约会对象 Taste/资格；Q04 生日身份域，Persona 仅年龄；Q05 年龄 Taste；Q06–08 地点、方式、时间 Date Feasibility；Q09–10 族裔及偏好隔离；Q11–12 私密角色独立审查、默认不启用；Q13 身高 Persona；Q14 身高 Taste；Q15–23 兴趣及八分支 Persona（活动、参与、动机），明确共同活动意愿写 Intent 的活动子域，不能默认 Taste；Q24 照片授权媒体域，允许派生可证实的非敏感内容；Q25 活体安全域；Q26 关系目标 Intent；Q27 Matching Policy；Q28 职业 Persona；Q29 Date Feasibility；Q30 运营；Q31 Boundary/Taste/Persona 按语义；Q32 学历 Persona；Q33 Taste；Q34–37 政治宗教隔离；Q38 Voice/公开表达；Q39 Coach Needs；Q40 邮箱安全域；Q41 授权视觉 Taste 研究；Q42 Blocklist 安全闸门。无强制填充六维，不因资料缺失新增原版题目。
## 5. 分析链路
接收版本化原始回答→确定性校验和映射→按需 LLM 文本语义提取（对象、否定、例外、条件、不确定性）→证据引用/权限/类型/矛盾校验→生成候选 claim→明确用户事实可自动入库、推断单列；边界新增或变化及歧义须确认→原子发布版本快照→更新授权索引及消费端。
结构化选项不需 LLM 重写；模型不可修改授权、直接改边界、伪造证据或调用未授权工具。自由文本视为数据，防提示注入。失败保留原始资料、标记待处理，不发布未经校验结果；不阻断无关已验证事实。幂等 eventId，版本并发 CAS，重复或过期事件不覆盖新值。
## 6. 生命周期
CREATED（注册）→ COLLECTING（问卷）→ READY_FOR_REVIEW（基础信息及授权检查）→ ACTIVE（满足当前资格并授权）↔ PAUSED（用户暂停/待澄清），REVOKED（撤回立即禁止匹配，可重新授权走新检查），DELETED（终止并删除派生）。画像就绪与匹配资格是两个正交状态；安全/授权状态优先，不因大模型失败放宽。任务级状态 independently pending/running/validated/failed；旧快照不可替代实时资格复查。
事件：onboarding submitted, profile edited, user message, feedback recorded, confirmation accepted/rejected, consent changed, blocklist changed, deletion requested。定时匹配读取固定快照，发布前重新验证双方当前权限和边界；撤权令已排队任务及缓存失效。
## 7. Agent 对话与更新
例：用户说“我喜欢做饭，但不需要对方会做饭；抽烟绝对不行；偶尔忙不回消息可以理解”。抽取 Persona 喜欢烹饪、Taste 明确不要求烹饪、Boundary 不接受抽烟（确认语义）、沟通偏好带例外；不推断对方不爱做饭才合适。对方抽烟未知则澄清，不编造。用户可以查看理解、纠正、撤回、暂停；只有明确授权的公开自述可向匹配对象展示。内部匹配用途不等于跨 Agent 原文披露。
## 8. 对外能力契约（逻辑接口）
GetSnapshot(user, purpose, revision)：只返回该目的允许的最小信息；ProposeUnderstanding(event, evidenceRefs)：仅生成候选；Confirm/RejectProposal(user, proposalId, expectedRevision)：本人确认；CheckEligibility(pair, currentPolicy)：确定性资格与边界；AssessCandidate(snapshotA, scopedB, pairContext)：证据化方向判断；AskClarification(owner, missingCondition)：中性问题；RecordRealFeedback(event)：真实事件；Revoke/Delete：实时闸门及传播。任何推理输出均不得表示用户真实同意。
R05 输入：双方授权快照、最小候选证据、确定性资格结果、个人策略、可行性条件；输出 A→B/B→A 支持证据、冲突、未知、澄清、共同体验假设、建议，不泄露私密文本。Pair-level 判断与 User Agent 状态独立，不将模拟写入真实记忆。
## 9. 验收设计
A 结构化字段映射覆盖所有启用题目，未启用字段显式隔离；B 自由文本抽取评估 precision/recall、否定/例外、归属、证据引用，冻结独立测试集；C 零越权披露、伪造证据、硬边界覆盖、撤权后发布；D 不在意/未知/拒答/不适用区分；E 版本重放、冲突、删除、并发、失败回退；F 用户可查看修正确认；G 各方向独立、不把假设当事实；H 合成测试和真实模型实验分开，真实用户评估另立授权方案。具体数值门槛待 R08/R10；未运行任何实验，不宣称 GO。
## 10. 决策与开放项
提案：六维是业务视角，claim/evidence 为统一最小信息单元；非匹配信息独立；模型可替换，证据和权限由应用控制。Voice 命名统一。开放：真实敏感字段合规、硬软年龄身高策略、确认 UX、记忆保留期、模型抽取质量、索引与物理存储、成本、完整最新分支及真实反馈。未修改业务代码、未部署。下一阶段 R05 双向关系推理与 Date Simulation；本稿待产品确认。