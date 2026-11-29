# R06 匹配决策与约会执行
2026-11-29 | 自主设计草案，待产品确认，不代表原版内部算法，不冻结生产参数。
## 0 输入及证据
本轮读取 README、R01–R05、DECISIONS、OPEN-QUESTIONS、RESEARCH-STATUS 九份文档。R01/R02 原版证据：四档 matchingStyle、约会地点/Walk Transit Drive/10–120分钟、首次人均预算、关系目标、共同活动意愿、等待首页及邀请入口。每周服务节奏有历史产品线索，具体调度、阈值、接受流程、支付和真实反馈未实测，不宣称原版实现。R04 Claim/Evidence、R05 PairAssessment/DirectionAssessment/ExperienceOpportunity/Scenario 沿用。V3/V4不限制新设计。
## 1 目标与边界
六层结果：Relationship Discovered、Match Offered、Mutual Acceptance、Date Scheduled、Date Completed、Mutual Continuation；分别记录，不以邀请或单方接受冒充真实见面。继续意愿不是个人价值。R06 消费有效关系评估，负责个人策略、效用、全局协调、可行性、邀请工作流、Date Agent；R07 消费真实事件，不用模拟训练为事实。
## 2 决策资格与双向状态
输入 PairAssessment validated、snapshot revisions、eligibility receipt、双方策略及容量、可行性、当前授权。实时确定性检查成年、封禁、双向意愿、Blocklist、已确认硬边界、撤权。禁止或关键未知不得发布；证据过期/评估失败/未运行不冒充通过。R03/R05 双 RECOMMEND 才进入可发布候选的提案沿用；EXPLORE→最少必要澄清及重评；WAIT→本轮等待；REJECT→不推荐。任一方 REJECT 优先，其次 WAIT，再 EXPLORE。未知非关键软偏好不自动拒绝；关键边界未知需澄清。实际用户接受独立于模型推荐。
## 3 四档个人匹配策略
More dates, faster：在共同安全及证据底线以上更重视及时机会；A steady mix：质量与等待均衡；Fewer, better matches：更强调已确认重要偏好及关系证据；Wait for the one：允许长期不发邀请，优先高证据质量。不是恋爱速度、承诺等级或个人价值；不承诺真实频率。四档映射为 minEvidence、minUtility、waitWeight、cooldown/capacity 等候选策略参数（具体阈值待R08）。双方各自满足自己的策略才可进入求解，不能取平均降低一方要求。等待奖励有上限，不改变硬边界、最低证据及个人策略；用户主动调整策略才重评，不自动降档。邀请激励与质量解耦，不覆盖资格或排序底线。
## 4 关系效用：可解释基线
方向 i→j：将用户确认的适用软偏好权重 w（非LLM任意分数）分为 supported S、conflict C、unknown U；无偏好/不适用不进分母，拒答按权限处理。T=S+C+U；T>0 时 coverage=(S+C)/T，lower=S/T，upper=(S+U)/T，knownFit=S/(S+C)（分母0为未定义）。区间是支持比例边界而非概率，不保证真实吸引力。T=0 为 NO_APPLICABLE_PREFERENCES，不能当满分/零分；需独立关系目标和共同体验证据，采用单独基线或不比较。权重来自确认偏好与经实验校准策略；不因更多填写获得额外质量。避免重复证据计分。共同体验作为独立有证据的机会特征，未知参与意愿不当确认；关系目标兼容及资格单独处理。
示例 A→B S=6,C=1,U=3，coverage .7，区间 [.6,.9]，knownFit 6/7；B→A S=8,C=1,U=1，coverage .9，区间 [.8,.9]。A lower .6 不可用 B .8 平均掩盖。候选对称聚合 min(lowerA,lowerB) 或 harmonic mean 对照，前提各方向独立阈值；无适用项走独立策略。初始 edge value 可为 bilateralQuality + boundedWaitBonus + feasibleOpportunityBonus - opportunityCost；各项量纲、归一化及权重待R08，质量与等待不可重复计入，效用不是概率。也可采用分层/字典序目标；不冻结旧V4 cardinality-first。
## 5 全局协调
一般无向图 G(V,E)，节点为用户，边为双推荐且双方策略/资格/必要可行性通过的关系；每轮默认每人最多1个待确认邀请（研究提案，可按产品授权变更）。x_ij∈{0,1}，每节点 sum incident x≤capacity；允许全空；最大化 sum x*netUtility，净效用与不匹配基线比较，非正边可不选。候选保留边及理由，求解后再实时复查。无向非二分，不按男女固定分组。比较 greedy、最大权匹配（Blossom）、带容量/额外约束的整数优化；最大数量优先仅作实验对照，不强制凑对。
手算示例 A-B 92、A-C 86、B-D 85、C-D 40（假设均过门槛，示意净效用非模型分数）。贪心 A-B+C-D=132；全局 A-C+B-D=171；若 C-D 不过阈值则贪心仅92。公平性：记录 eligible wait（仅在活跃可匹配期间累计）、曝光/邀请分布、长等待尾部、无候选/资格/策略/容量/资源原因；有界等待奖励及轮转、候选发现覆盖、分群公平审计（合法最小数据）；不以个人价值或人口属性直接增减权重。等待不是对别人配对的权利。
## 6 每轮调度及重算
周期参数配置，研究默认每周批次而非原版确定时间；freeze roster→候选发现→R05有效评估→可行性粗筛→双方策略门→全局求解→锁定容量/版本→发布前实时复查→事务创建邀请及outbox→通知。异步幂等，runId/pairId/offerId、版本CAS、每人活跃邀请唯一约束；求解超时仅采用经校验可行解，否则不发布；取消或撤权立即使待发布/未接受邀请失效，已确认约会按安全取消流程通知，不披露私人理由。拒绝/超时释放容量，禁止同一轮反复骚扰或自动重推同一对象；补配需本人仍授权、冷却及重新求解。缓存绑定快照/策略/授权，过期失效。用户无匹配时提供非羞辱性原因类别、可选澄清/调整策略。
## 7 Date Feasibility
两阶段：匹配前粗筛共同可达区域及预算/活动可能性，不要求提前获取精确地址或日历；未知标 pending，不把未知当可行或不可行，关键不可行阻断。匹配后真实工具核验：公共场所 POI、双方出行方式与出发区域/时段路线、预计通勤、实际人均费用及币种、营业/预约情况、双方空闲时段、活动意愿、可达性及安全偏好。可行集合 V={v: travelA(v,t)≤limitA, travelB(v,t)≤limitB, costA/B within confirmed limits, open(v,t), availabilityA/B, activity accepted}；缺失条件 UNKNOWN，不能虚构路线价格或预约。预算区间原版是偏好，是否上限由用户确认，不能推断财富；未选择活动不代表拒绝。双方出行方式独立，不用直线距离替代路线。只展示公共会面点，不披露家庭/工作精确地址或完整日历。优先公共地点，可提供2–3方案及不参加选项，不自动订位付款或分享联系方式；任何外部动作需明确授权及实际确认，失败如实报告。
示例：虚构 A 45分钟/人均200上限，B 40分钟/120上限；咖啡60 A20 B25可行；书店90 A35 B20可行；演出160超B预算；烹饪180且B50超预算和时间。均是假设工具数据，非真实地点/价格/路线。
## 8 两个状态机
MatchOffer: DRAFT→RESERVED→OFFERED→PARTIAL_ACCEPTED→MUTUAL_ACCEPTED；终态 DECLINED/EXPIRED/CANCELLED/INVALIDATED。双方独立 acceptance(A/B, offerVersion, timestamp)，不允许模型代签；先接受不必向对方披露，不响应不是拒绝或偏好标签；任何变更重新确认；拒绝不强制说明。MUTUAL_ACCEPTED 创建 DatePlan（幂等）。DatePlan: PLANNING→PROPOSED→PARTIAL_CONFIRMED→CONFIRMED→COMPLETION_PENDING→COMPLETED_REPORTED；RESCHEDULE_REQUESTED→新 plan version，重新双确认；终态 CANCELLED/EXPIRED，完成反馈可为单方/双报告/冲突/未知，不能以时间经过或定位自动认定完成。确认前再查授权/可行性，支持任意时刻取消、安全报告、阻断联系。联系信息仅按双方授权分享。预订状态独立 NOT_REQUESTED/PENDING/CONFIRMED/FAILED/CANCELLED，不能将约会确认冒充商家订位。
## 9 逻辑契约及事件
DecisionInput: pairAssessmentRef, snapshots, eligibility, policyA/B versions, feasibility, capacity, waitState, configVersion. DecisionRecord: runId, pairId, gateResults, directionalUtilityBounds, evidenceCoverage, objectiveComponents, decision, reasonCodes, solver/config versions, evaluatedAt/expiresAt, revalidation. MatchOffer: offerId, pairId, runId, version, expiry, perUserResponse, status, authorizedDisclosureRef. DatePlan: planId, offerId, version, venueRef, timeZone/time, activity, cost estimates/source/asOf, route estimates/source/asOf, confirmations, booking status, plan status. R07 events: OFFERED, ACCEPTED_BY_USER, DECLINED_BY_USER, EXPIRED, MUTUAL_ACCEPTED, PLAN_CONFIRMED, CANCELLED, DATE_REPORTED, CONTINUATION_REPORTED, CONSENT_REVOKED; eventId, actor, source, timestamp, version, allowedPurpose, causationId; distinguish real user statements/system facts/unknown/contradictions. No simulation event in real ledger. Delete/revoke propagate.
## 10 验收及实验
硬门测试：未成年、撤权、封禁、Blocklist、明确硬边界、过期快照、重复邀请、竞争、重试、通知失败、取消/改期、单方确认、预订失败、权限泄露；测试中零违规为必要非充分生产标准。求解：小图穷举真值、贪心vs最大权、容量、可行性、超时及重放；质量/等待/覆盖率分开；政策：四档同样本对照、不同策略双边阈值、等待不越界；真实效果按邀请、双方接受、约会确认、实际见面、双继续意愿逐层分母及缺失数据统计，不将失访算拒绝，记录取消率、安全事件、长等待分位数、成本、用户信任。R08冻结样本/指标/阈值并测试，不以合成结果宣称真实业务增益。没有运行模型、求解器实验或真实约会；所有数字为示意。
## 11 决策与开放问题
提案：双向资格与效用分离，方向性证据区间、双方各自策略闸门、允许空匹配、一般图全局优化、真实可行性两阶段、邀请与约会双状态机、用户本人确认。待验证：权重及阈值、策略频率/容量/冷却、等待奖励与公平指标、路线及POI服务、实际价格/预算确认、通知/隐私/安全流程、原版真实执行及反馈。下一阶段 R07 Memory & Learning。仅研究文档，不改业务代码或部署。
