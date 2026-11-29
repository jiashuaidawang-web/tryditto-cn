# R05 双向关系推理与 Date Simulation
2026-11-29｜自主设计草案，待确认，非原版内部实现，非生产冻结。
## 0. 输入与证据
本轮读取 README、R01–R04、DECISIONS、OPEN-QUESTIONS、RESEARCH-STATUS 八份文档。原版 Vibe Check/Hobby Match/Date Simulation/First Impression/Conversation Flow 为 R03 公开研究线索，本轮不重新验证外部报道。R01 实测 Cooking/Music 参与方式、动机、共同活动意愿；其他新版六分支未知。R04 六维 Persona/Taste/Boundary/Intent/Voice/Memory、Claim/Evidence、独立 Matching Policy、Date Feasibility、授权均沿用。旧 V3/V4 不构成约束。
## 1. 关系理解目标
Similarity 相似、Complementarity 互补、Preference Satisfaction 偏好满足、Compatibility 关系兼容、Shared Possibility 共同体验机会。不是人格评分、吸引力预测或用户价值排名。关系层独立于个人画像，R05 输出关系证据供 R06 决策，不直接发布匹配。
## 2. 输入契约及安全
PairContext: pairId, purpose, snapshotA/B revision, policyVersion, eligibilityReceipt, permittedClaimRefs, dateConstraints, evaluationConfigVersion。先确定性检查成年、授权、双向意愿、封禁、已确认边界；关键未知 NEED_CLARIFICATION；禁止/待澄清不进入深度推演。每方向获取本人授权快照和对方最小用途视图，私密条件可由独立谓词服务返回满足/冲突/未知，不泄露原文。敏感隔离域不参与。模型输入为不可信数据，不允许其中指令改变权限或工具。撤回/删除/版本变化使相关输出失效，R06 发布前实时复查。所有输出仅内部，用户可见解释另经脱敏与授权审查。
## 3. Vibe Check
基于 Persona生活方式、Intent关系目标、Taste偏好、Boundary边界、Voice明确沟通偏好、Memory用户已确认的相关经验，输出支持、冲突、未知，保留来源及适用条件。没有证据不推断外向、价值观、人格、财富或心理。兴趣相似不等于长期兼容；不同不等于冲突。例：双方长期关系与小型演出支持；每天联系 vs 明确不喜欢每天聊天是待确认强度的差异；未表达冲突处理方式为未知。无强制维度或填充缺失。
## 4. Hobby Match
Activity→Participation→Motivation→Shared Intention 四层，不要求全量。SHARED/COMPLEMENTARY/EXPLORATORY/CONFLICTING/UNKNOWN；用双方真实 claim 建立 ExperienceOpportunity：activity、relationType、supportA/B、willingnessA/B（explicit/unknown/declined）、constraints、questions、status（candidate/confirmed/infeasible）。弹吉他与欣赏小型演出是互补假设而非自动加分；愿意共同活动只证明一般开放，不代表接受具体邀请。活动机会可以进入约会规划，不等于关系质量。候选地点真实可行性 R06 验证；初次见面优先公共地点、双方确认。
## 5. 双向独立推理
对 A 的每个已确认需求，寻找 B 的匹配证据、反证或未知；对 B 同样独立。先并行生成、彼此看不到对方结论，避免锚定和迎合。输出 DirectionAssessment: ownerId, candidateId, snapshotVersions, findings[{requirementRef,candidateEvidenceRefs,state:SUPPORTED/CONFLICT/UNKNOWN/NOT_APPLICABLE, rationale, strength, conditions}], opportunities, materialUnknowns, clarificationQuestions, recommendation:RECOMMEND/EXPLORE/WAIT/REJECT, recommendationReasons。强度来自用户确认而非 LLM 分数。无偏好 NOT_APPLICABLE，不计作支持或冲突；未知不是零分或通过。区分硬边界、软偏好、证据不足、服务策略。REJECT 不得成为用户价值标签；判断不代表用户同意。独立分析后可由受控 reconciliation 归并事实、提出反例、澄清，但不覆盖任一方向或硬约束。
## 6. Date Simulation 定义
不是预测未来、模拟真实心理或替用户对话，而是基于已有证据构造反事实约会场景，寻找共同话题、可能摩擦、缺失条件。First Impression 只研究授权自述及可观察场景可能提供的开场，不预测吸引力或从照片推断性格；Conversation Flow 只生成候选话题与可能分支，不宣称用户实际反应。Scenario: scenarioId, activityRef, evidenceRefsA/B, assumptions, contextualConstraints, topicSeeds, branchingQuestions, possibleFriction, counterEvidence, unknowns, validationNeeded。每个生成事件标记 HYPOTHETICAL，不进入真实 Memory。禁止写用户第一人称承诺或发送给第三方。未证实行为用条件表达。可行性未知不伪造价格/交通/营业时间。
场景1 公共咖啡馆音乐聊天：A 弹吉他、B 喜欢小型演出，探索音乐体验，不能推断聊天一定自然。场景2 公共烹饪课程：A 喜欢研究食谱、B 烘焙；B 是否愿共同做饭未知，预算交通待验证。场景3 差异压力测试：A 每天交流需求、B 喜欢独立空间，独立空间不等于拒绝每天交流；问本人中性问题，不泄露他人私密需求。
## 7. 多 Agent 是否必要：实验而非信仰
E0 结构化资格+明确偏好/兴趣/目标基线；E1 单次 LLM 证据化双向输出，分别验证两方向；E2 两次独立方向评估+确定性汇总（推荐首选研究基线）；E3 E2+一次结构化场景推演；E4 E3+受控反例审查/有限交互。E1/E2 对比同等信息和预算，E2/E3 对比模拟增益；E3/E4 对比反例审查增益。候选池、版本、证据、模型、温度、预算、评测集冻结，记录请求次数、token、延时、失败率。不得使用评估答案作为 prompt。优先单次生成与独立评估，只有实证增益才启用额外轮次。上限/超时/成本由配置控制，不无限对话。执行失败保留确定性结果，深度评估标 NOT_RUN/FAILED；不将降级冒充完成或自动批准。
## 8. 汇总及 R06 契约
PairAssessment: pairId, snapshotRevisions, eligibilityReceipt, directionA/B, sharedOpportunities, conflicts, materialUnknowns, scenarios, validationState, reasonCodes, algorithm/model/prompt/version, evidenceDigest, evaluatedAt, expiresAt, costMetrics。系统确定性检查 ID、归属、授权、有效期、证据语义支持、边界覆盖、模拟标签；语义支持另需独立验证及人工抽检，不能只查 ID。无效输出拒绝或降级。双推荐才进入可发布前候选池为 R03 待验证提案；一方 EXPLORE 进入补证，WAIT 等待，REJECT 不推荐；硬门优先。用户真实确认独立于 Agent 建议。R06 决策需可行性、双方策略、全局资源、实时复查；不在 R05 冻结 scalar score 或求解器。
## 9. 虚构端到端示例
A 小林：长期关系、弹吉他、研究食谱、明确可接受 B 年龄；希望伴侣愿沟通，明确拒绝抽烟（假定 B 已明确不抽烟），质量优先。B 小雨：长期关系、小型演出、烘焙、重视个人空间，明确可接受 A 年龄，均已授权且资格通过。A→B 长期目标支持、音乐机会支持、沟通偏好未知；B→A 长期目标支持、共同活动可能、是否尊重空间未知。一般活动意愿另确认。若沟通差异非硬边界且不影响本轮必要条件，可 RECOMMEND；若高重要度或关键条件缺失 EXPLORE。示例选择双 EXPLORE，澄清空间与沟通需求；明确后重新评估。不虚构真实模型输出。C 仅共同目标、互补待验证；D 只想交朋友，不能恋爱推荐。所有样本为合成。
## 10. 评估与门槛
冻结合成+人工标注集，按用户/关系拆分防泄漏，包含相似但目标冲突、兴趣互补、未知/拒答/无偏好、单向符合、否定例外、撤权、封禁、注入、证据伪造、顺序交换、候选内容改变、模拟幻觉等。工程门：明确边界违规、越权披露、虚构事实入记忆、未经授权发布在测试中零容忍；不等于现实零风险。语义指标：证据支持精确率/召回、冲突识别、未知保留、双向一致性（交换 A/B 方向应交换，非要求两个方向同值）、机会有用性盲评、澄清负担。真实效果：双方接受率、见面率、双方继续意愿分别报告，分母与失访、拒答、选择偏差、等待时间、成本明确；真实用户授权及随机对照后才评价增益，不能用合成偏好替代真实吸引力。E3/E4 若无可靠增益，不上线额外模拟；具体数值、样本量及统计标准 R08/R10 制定。未跑任何实验。
## 11. 决策及开放项
建议：关系知识独立于用户知识；双方向独立再汇总；模拟是受控假设生成器；对比基线决定是否多轮 Agent；无证据不强行评分。待确认：关键未知的澄清触发策略、推荐与探索阈值、真实效果标签、隐私视图、模型/检索/物理架构、模拟边际收益。未修改业务代码、未部署、未冻结算法。下一阶段 R06 匹配决策与约会执行。
