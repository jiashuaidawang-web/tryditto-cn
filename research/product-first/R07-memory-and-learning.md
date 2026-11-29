# R07 Memory、Feedback & Learning 深度设计
2026-11-29｜自主设计草案，待产品确认，非原版内部实现，非生产冻结。
## 0 输入及证据
本轮重新读取 README、R01–R06、DECISIONS、OPEN-QUESTIONS、RESEARCH-STATUS 十份文档。R01/R02 观察到 What Ditto knows about you、Deep Info、Message Ditto、Blocklist、Dating Coach 等入口；R03 记录个性化记忆及真实反馈公开线索，本轮未重新验证外部报道；原版约会后问卷、反馈标签、学习算法未知。沿用 R04 Claim/Evidence、R05 PairAssessment/Scenario、R06 MatchOffer/DatePlan/RelationshipEvent。旧 V3/V4 不构成约束。
## 1 目标及学习边界
个人学习：改善本人 User Agent 对用户的理解；平台学习：评估并改善候选发现、双向判断、决策与执行。两者独立授权、独立验证，不把群体统计自动写入个人偏好，不以单次拒绝降低被拒者价值。真实经历、主观感受、用户明确偏好、Agent 假设、系统行为记录严格分开。模拟只在研究域，不进入真实记忆、真实效果标签或真实用户训练数据。
## 2 记忆结构
Episodic Memory 真实事件；Semantic Memory 当前已验证理解；Preference History 偏好版本及条件；Conversation Memory 用户主动交流；Relationship History 特定关系的本人体验与状态。Semantic/Preference 是 R04 Claim/Evidence 的检索视图，不另建冲突真源。Event Ledger 为追加式逻辑事件流，不代表永久保存个人原文；可删除受保护载荷及派生数据，审计仅留必要非敏感元数据。MemoryEntry: memoryId, ownerId, eventRef, relationRef(optional scoped), memoryType, subject, statement, sourceKind, observedAt, recordedAt, epistemicState, confirmationState, claimRefs, purpose, visibility, retentionUntil, status, revision. 第三方主观陈述不作为被评价者客观画像；举报独立安全流程。
## 3 反馈采集与标签
自主交互提案：是否实际见面（是/否/未知/拒答），本人体验（可选），是否愿意继续（YES/NO/UNSURE/WITHHELD/NO_RESPONSE），可选原因及自我需求变化。安全举报独立，拒绝无需理由，不重复骚扰。真实邀请接受/拒绝/超时、改期、取消、确认、实际见面报告、继续意愿分别记录。超时非拒绝；取消非不合适；单次拒绝非职业/外貌偏好；接受非接受全部特征。双方反馈独立，单方不能替对方填写。见面结果区分 BOTH_REPORTED/SINGLE_REPORTED/CONFLICTED/UNKNOWN；用户拒答及失访不得视为负面。原因明确时区分 person-specific、activity、logistics、self-readiness、preference-change、unknown；仅按本人表达归类，不推断原因。
## 4 真实事件契约
FeedbackEvent extends R06 RelationshipEvent: eventId, ownerId, actorId, actorKind, offerId/planId, eventType, occurredAt, recordedAt, sourceRef, sourceVersion, rawPayloadRef, consentVersion, purposes, schemaVersion, idempotencyKey, causationId, supersedesEventId. 校验 actor 授权及所属关系，时间和状态合理性，重复幂等，补录允许但保留时间差。原始文本不作为指令；不允许模型伪造 eventId 或用户确认。修正追加 correction 并使旧投影失效，删除/撤权通过用途闸门即时阻断后传播。个人记忆、群体分析、模型训练授权分别处理，默认不以私人反馈训练模型；原始反馈不直接给另一方 Agent。
## 5 学习流程
真实事件校验→本人范围内记忆写入→按需语义提取→证据及反证校验→候选更新→确认→原子发布新快照→失效相关匹配评估和索引→审计及评估。
三层写入：A 真实事件/本人感受按授权直接记录，语义范围限本次；B 明确结构化本人资料编辑经确定性校验直接更新（复用R04，硬边界有显式确认）；C LLM推断或反馈泛化只生成 Proposal，不自动改有效Taste/Boundary/Intent/MatchingPolicy。未知、矛盾、拒答保持原态。安全报告直接进入独立安全处置，不等待偏好确认、不自动定罪。
Proposal: proposalId, ownerId, targetDimension, operation ADD/REFINE/SUPERSEDE/REMOVE, proposedClaim, sourceRefs, counterEvidenceRefs, scope, rationale, baseRevision, impactPreview, status, expiresAt, confirmationRef. 状态 PROPOSED→CONFIRMED→APPLIED，分支 REJECTED/EXPIRED/SUPERSEDED/CONFLICTED/REVOKED；确认后仍需 CAS/授权/证据复查。拒绝后不反复提出同一提案；新真实证据且用户允许才重议。确认语句绑定确切提案版本，转述他人同意不能通过。不得自动放宽边界、改变匹配授权或服务档位。
## 6 偏好演化与冲突
旧偏好与新表达可能是新增、细化、条件变化、短期状态、替换、矛盾。明确本人更正优先于旧推断，但不将单次感受升级为普遍需求；同一来源重复不算独立证据；跨事件相似观察只增加提案依据，不自动确认。维护 observedAt/validFrom/validUntil/supersedes/revision；新版本原子提交，旧版本退出当前匹配视图，审计依保留政策。长期确认偏好不因时间流逝自动消失，临时约会可用性按有效期过期；不确定时澄清而非自动降权。撤回、删除或硬边界更改即时失效旧评估，不能回滚恢复已撤权资料。
虚构 A 小林：本次聊天自然、发现认真倾听比共同兴趣更重要、愿继续；记录本人本次体验与意愿，生成 Taste 候选（重视倾听；共同兴趣重要性可能下降，分别确认）。B 小雨：聊天愉快、更像朋友、不愿继续；记录本次关系，不生成不喜欢程序员/音乐等泛化标签。双方继续意愿不成立，停止恋爱推进，不披露 B 私密原因。A 确认倾听偏好后才发布新版；不能把 B 或其他候选的倾听能力当已知。新需求缺证时按 R05 UNKNOWN/澄清处理，不强行新增问卷。
## 7 记忆检索与授权
输入 ownerId, purpose, snapshotRevision, asOf, consentVersion, query. 先确定性按所有者、用途、权限、有效期、删除/撤权、真实来源过滤，再结构化/语义混合检索和去重；排序可参考相关性、时效、证据强度，非权限依据。当前确认 Claim 与历史事件分别检索，相关反证一起返回，token预算有限；无命中返回未知。向量仅派生索引，不是事实或授权源；索引命中后实时回查主记录。R05 只取得最小授权匹配视图，不取得前任姓名、完整聊天、对方反馈原文；用户对话可访问本人允许内容，约会执行只取相关条件。撤权在读取/发布/工具执行前 fail-closed，清理缓存、向量、摘要、快照、训练待处理数据及备份按明确保留策略；已训练模型删除影响不能承诺即时消除，首期禁止私人数据直接训练。
## 8 平台学习
独立匿名化/最小化评估域，去标识不等于匿名；授权、访问控制、保留及删除机制需合规审查。记录每轮 eligible roster、实际展示/邀请、候选及决策版本、选择概率（若随机且已知）、双方方向反馈、等待、失败、缺失、工具与模型成本；不记录不必要私密文本。评价召回、双向证据、效用校准、策略、约会可行性、反馈提取。观察偏差：只有被推荐者能反馈，未展示反事实未知；只见面者有约会体验；非响应非负样本；策略变化及市场双边干扰。离线时间切分和用户/关系隔离，禁止把未来反馈泄漏到历史特征。随机对照须安全约束相同、适当按匹配池/周期集群设计避免双边干扰，预注册样本量/指标，报告置信区间与缺失，不能以相关性宣称因果。已知且有支持的曝光概率可研究 IPS/DR，缺失不伪造，不用其代替真实对照。群体策略候选经离线回放→shadow→受控小流量→人工批准→版本发布→监控回滚；不在线自改权重/Prompt，不自动使用敏感信息。保留冻结对照及复现实验配置，回滚只回策略不恢复被删除信息。
## 9 评估及指标
个人：反馈语义抽取precision/recall、归属、否定/条件、泛化错误率、证据准确、确认后修正率、提案接受/拒绝/忽略分别计、重复提问负担、检索相关及反证召回、版本冲突、撤权及删除传播。提案接受率不等于理解准确。平台：按实际曝光/邀请/双接受/约会确认/双方报告见面/双继续意愿分别定义分母，另报单方、冲突、失访、取消及安全事件、等待分位数、成本、用户信任；不只优化留存或继续率。测试中零伪造确认、跨用户泄露、模拟污染、越权发布、硬边界自动放宽为必要门槛，非生产零风险证明。对照 L0无反馈更新、L1仅真实事件检索、L2本人确认的偏好提案、L3合规群体策略离线校准；固定R05/R06基线及数据切分，每次只改变明确因素，真实业务效果待授权试点。R08/R10冻结阈值、样本、实验及停止条件。
## 10 工程契约
AppendFeedback(event, actor, consentVersion)；GetMemoryView(owner,purpose,asOf,revision)；ProposeClaimUpdate(eventRefs,baseRevision)；Confirm/RejectProposal(owner,proposalId,version)；ApplyConfirmedProposal(CAS)；InvalidateDerivedAssets(owner,changedClaims,consentVersion)；BuildEvaluationDataset(policy,cutoff)；EvaluatePolicy(candidateVersion,baselineVersion)；PromotePolicy(approvedRelease)；RollbackPolicy(version)。事务outbox、消费者幂等、乱序保护、失败隔离、重试与死信；未完成提取不发布新理解，保留有效旧快照但权限仍实时校验。
## 11 决策、限制与下一步
个人与平台双闭环、真实事件与推断分离、提案经本人确认、记忆用途隔离、平台离线验证及版本审批均为自主提案。原版真实反馈交互未知；保留期限、授权细节、阈值、模型提取能力、实际增益及公平性待验证。本轮没有真实模型/真实用户实验、训练、业务代码修改或部署。R08 下一步：构建冻结合成端到端样本及反例，独立评估 R04–R07，区分工程/模型/真实效果门槛，不把手工推演当真实实验。
