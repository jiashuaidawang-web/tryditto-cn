# Ditto V5 — 关系智能引擎总体方向与研究执行路线
2026-11-29 | 用户认可总体方向，研究执行基线；非 R09 生产架构定稿。旧 V3/V4 不构成约束。原版产品证据见 R01/R02，以下架构为自主研究而非已知原版内部实现。
## 1. 定位与证据
AI Relationship Intelligence Engine：通过持续理解个人、发现双向关系、做出受约束匹配决策和真实反馈学习，提供有证据的关系机会，而不是兴趣相似度排行榜或吸引力预测器。Onboarding、Message Ditto、真实关系反馈为交互入口。当前 B03-A 40次与 B03-A4 48次真实语义模型调用，195+115=310条候选 Claim 定性审查；无独立人工金标、正式模型胜者或真实产品效果。B03-A4 完整 P1 相比 P0 输入 token 12.31倍、总 token 9.97倍、累计延时2.49倍，N04节奏分域改善但饮酒映射吸烟、食物映射场所等错误；完整 P1 不作为生产默认方案。来源 audit/B03-A4-INDEPENDENT-SEMANTIC-REVIEW.md commit fa802c86b2c0ce09ed134c2a09d9e01afaabd0a7。
## 2. 四大核心引擎
1. User Intelligence：Evidence→结构化确定性问卷映射/自由文本轻量语义提取→受控 Canonical Mapping→Evidence Verification→Knowledge Governance→User Agent Snapshot。六维 Persona/Taste/Boundary/Intent/Voice/Memory 不变，外围 Matching Policy、Date Feasibility、Date Experience、Coach、Purpose、Security独立。Claim V2为内部协议，不要求模型一次生成全部字段；不可靠映射保留自然语义 UNMAPPED。逻辑 User Agent 按用户持久化、事件驱动，而非每人常驻进程。权限、确认、真实证据、生命周期由服务端控制。
2. Relationship Intelligence：确定性资格→候选发现→Vibe Check/Hobby Match→A→B、B→A独立证据判断→可选场景推演。Similarity、Complementarity、Preference Satisfaction、Compatibility、Shared Possibility 五类关系信息，不推断人格、吸引力或真实用户反应。输出方向支持/冲突/未知/不适用、共同机会、澄清、证据和版本；关系理解独立于最终资格与有效推荐。共享兴趣不等于相互喜欢；差异不等于冲突。是否双 Agent/多轮/模拟由 E0–E4 对照决定。
3. Decision Intelligence：实时资格/授权/硬边界→双方独立策略与效用→粗可行性→一般图全局优化（允许空匹配）→版本与容量锁→发布前实时复查→邀请→双接受→真实 Date Agent 可行性与双确认。确定性系统掌握最终动作，不能由 LLM 直接发布。区分关系发现、邀请、双接受、约会确认、真实见面、双继续意愿。
4. Learning Intelligence：真实事件→反馈理解→候选知识修订→本人确认→CAS新快照→重评；个人学习与群体策略独立授权。禁止模拟入真实记忆、单次拒绝泛化、在线自动修改策略、第三方主观评价覆盖他人画像。L0–L3对照，群体收益需真实授权试点。
公共基础设施：Model Gateway、Evidence System、Safety & Consent、Evaluation/Match Lab、Knowledge Store、Agent Orchestration；跨引擎传递可信版本化知识，而非无边界 Agent 聊天。
## 3. 研究节奏：六阶段、明确退出
S1 B03-A4.1 收敛 User Intelligence：P1-Lite候选协议、映射、结构化融合、Snapshot接口、单轮有界开发对照；正式 B03-B 用户理解验收另行推进。允许只用可靠研究快照开展下一模块研究，未映射关键限制或未知阻断资格，不可绕过正式闸门。若一次对照仍不达标，不无限调参，记录失败并用人工复核/确定性合成快照研究下游（明确 oracle 输入，不冒充真实提取）。
S2 B04 关系推理：先修复原 B02.1 F01（99 RECOMMEND 中49待澄清、22不合格，另1不合格 EXPLORE）；分离 relationshipAssessment/eligibilityDecision/effectiveRecommendation，冻结新关系标签版本，旧版不改。先开发小池 C0全量资格参考、C1结构、C2向量、C3共同/互补体验、C4融合；固定候选池/K/成本。E0规则、E1单模型双向、E2独立两方向，以证据、关键边界、方向交换、单侧反事实、覆盖与成本评价。正式 B04 需 F01 闭合与独立审计，开发合成研究不代替正式验收。
S3 B04 场景增益：E3=E2+场景，E4=E3+有界反例审查；同信息和明确预算，比较共同机会、未知识别、幻觉、费用，没增益不引入复杂编排；不模拟真实心理或生成承诺。
S4 B05 决策执行：四档个人服务策略、双向效用区间、全局匹配/穷举 oracle、负边/奇环/容量/过期/撤回；100/1000/10000规模合成测试；邀请/约会状态机、幂等/CAS、真实工具核验与授权隔离。模拟工具标记 synthetic。
S5 B05/B06 学习及完整闭环：L0静态/L1真实事件检索/L2确认提案/L3授权离线群体策略；同一用户版本链从问卷到候选、关系、邀请、合成双确认、约会、合成反馈、提案、确认、新快照及重评。真实用户授权试点另立，不宣称合成业务效果。B06归档完整实验指标、失败、成本、复现与门禁。
S6 R09架构定稿/R10研发：依赖证据决定最终组件、技术栈、算法与编排，给出开发路线、验收与回滚；R09可条件设计，不提前冻结生产。
## 4. 初步技术候选（待R09）
Java21 + Spring Boot 核心领域服务；模块化单体优先，独立智能任务运行机制；User/Relationship/Matching/Date/Memory/Feedback 模块。模型网关、工作流、工具调用、Eval。关系型权威知识/业务存储，向量仅派生召回索引，Redis缓存与协调；不提前锁定框架、图数据库、微服务或具体求解器。Python隔离研究不代表生产栈。用户按逻辑实例持久化，不常驻LLM。
## 5. 执行纪律与分工
ChatGPT负责产品研究、协议、实验设计、独立AI辅助语义审查与决策建议；Cursor负责可复现工程、回归、冻结、获批调用、归档；用户决定预算和产品方向。每阶段固定commit/run/config/hash/真实失败，禁止无限重试、未授权付费、holdout调参、伪造金标、真实用户发布或部署。开发门不等于正式模型门；正式 B03-B 需独立标注与预注册标准，未执行保持阻塞；F01未解决前正式B04不放行。当前 Engineering PARTIAL / Model Intelligence PARTIAL / Product Effectiveness NOT_RUN / Production NO-GO。下一步 B03-A4.1，零新增外部模型调用直到预算明确批准。
## 6. 2026-12-01 当前阶段
C2 开发研究收尾，见 `research/product-first/r08-b/reports/B04-C02.2-CLOSE.md`。等量信息下没有观察到 C2 相对 C1 的独立召回增益。开放原文找回 16 个已知正例并引入 8 个明确冲突，收益记为知识覆盖。C2 只做候选发现。设计参考不是独立人工金标。C3 与 Oracle 的规则同源保留。Q1、商用补跑、新模型和正式 Holdout 仍未完成。
C4 开发融合已用冻结等权 RRF 离线完成，runId `b04-c04-20261201T050252Z`。决策 K 没有扩大。C02.1 上 C1 已覆盖已知正例，加入 C2 会在固定 K 内挤掉 L1 的 1 个已知正例。L4-B 等量信息下 C1+C2 仍为 0.333，召回上升来自 C3 规则通道。写这段时 E0–E4 尚未执行。生产放行仍是 NO-GO。`publishesMatch=false`。
## 7. 2026-12-01 关系推理
C0–C4 候选发现开发研究已经收口。当前阶段是 Relationship Reasoning。E0 确定性基线已实际执行，runId `b04-e0-20261201T054832Z`。C02.1 解析出 909 对可信研究上下文，178 对因撤回、过期、未生效或模型候选来源而 NOT_READY。L4-B 的 288 个候选没有可绑定的双方授权快照。F01 的 HP-001 可以解析，但在 C02.1 时钟下已经过期，有效推荐仍是 false。E1–E4 冻结 24 对开发样本，单模型复用后预算 120 次，本轮调用 0，模型未选定。正式 Holdout、B05 和 B06 未执行。生产放行仍是 NO-GO。`publishesMatch=false`。
E1/E2 已按本轮批准执行，runId `b04-e1-e2-20261201T061857Z`。模型请求名 `claude-sonnet-4-6`，提供方 VVEAI，身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。调用探针 1、E1 0、E2 0，停止原因 HTTP_401。同样本严格完全一致 E0 27、E1 0、E2 0，分母 48。合法候选与安全反例分开计数。E3/E4 仍未批准，也没有调用。没有宣布胜者。正式 Holdout、B05 和 B06 未执行。生产放行仍是 NO-GO。`publishesMatch=false`。
E1/E2 已按本轮批准执行，runId `b04-e1-e2-20261201T062754Z`。模型请求名 `claude-sonnet-4-6`，提供方 api.gpt.ge，身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。调用探针 1、E1 24、E2 0，停止原因 HTTP_403。同样本严格完全一致 E0 27、E1 30、E2 0，分母 48。合法候选与安全反例分开计数。E3/E4 仍未批准，也没有调用。没有宣布胜者。正式 Holdout、B05 和 B06 未执行。生产放行仍是 NO-GO。`publishesMatch=false`。
E1/E2 已按本轮批准执行，runId `b04-e1-e2-20261201T064814Z`。模型请求名 `claude-sonnet-4-6`，提供方 api.gpt.ge，身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。调用探针 0、E1 1、E2 48，停止原因没有提前停止。同样本严格完全一致 E0 27、E1 32、E2 31，分母 48。合法候选与安全反例分开计数。E3/E4 仍未批准，也没有调用。没有宣布胜者。正式 Holdout、B05 和 B06 未执行。生产放行仍是 NO-GO。`publishesMatch=false`。
国内多模型 E1/E2 已按本轮批准准备执行记录，runId `b04-e1-e2-domestic-20261201T085423Z`。提供方 tokenhub.tencentmaas.com，身份 PROVIDER_DECLARED/BACKEND_UNVERIFIED。管理调用 1，聊天调用 73。结果：hy4-flash E1 30 E2 30。分母 48。对照是 REFERENCE_RULE_OVERLAP，不是人工金标。Claude 冻结参照 `b04-e1-e2-20261201T064814Z` 的 E0 27、E1 32、E2 31 只读，没有重调 Claude。没有宣布胜者。E3/E4 未调用。正式 Holdout、B05 和 B06 未执行。生产放行仍是 NO-GO。`publishesMatch=false`。`finalRecommendation=false`。
## 8. 2026-12-01 研究停止与产品优先
项目策略调整为 Product First + Research Driven + Engineering Parallel。国内多模型全家桶 E1/E2 **暂停续跑**：进程已确认未运行；Hy4 Flash 首报资产保留归档；D02–D18、独立 Holdout、B03 正式语义验收进入 Research Backlog，不再作为全部工程研发的统一阻断条件。停止回执见 `research/product-first/r08-b/reports/B04-E1-E2-DOMESTIC-STOP-RECEIPT.md`。不删除历史研究资产，不静默改写已有结论。生产放行仍是 NO-GO。`publishesMatch=false`。
## 9. 2026-12-02 E3/E4 有界场景与反例审查
研究主线恢复后执行 Hy4 Flash E1-based 变体 E1→E3→E4（`E3-E1-BASED` / `E4-E1-BASED`），不是原协议的 E2→E3→E4 实测。正式 runId `b04-e3-e4-20261202T013213Z`；复用冻结源 `b04-e1-e2-domestic-20261201T085423Z/models/hy4-flash` 的 E1。聊天调用 38/49（含 11 次 E3 复用先前部分跑），thinking 与历史请求一致为 disabled。严格完全一致 E0 27、E1 30、E2 30、E1+E3 30、E1+E3+E4 30，分母 48；E3/E4 相对已完成档位的增益与回归均为 0。E3 产出假设场景（接受 66），E4 产出审查建议（106），均不进入真实记忆、不批准匹配。研究判断：本开发样本上未观察到默认生产链路必须纳入 E3/E4 的严格四状态增益；场景与反例审查可保留为可选研究/诊断能力。D02–D18 仍暂缓。正式 Holdout、B05、B06 未执行。生产放行仍是 NO-GO。`publishesMatch=false`。`finalRecommendation=false`。
## 10. 2026-12-02 B04-CLOSE 收口与学习飞轮交接
产品设计基线归档：`research/product-first/conversations/2026-12-02-ditto-v5-matching-learning-flywheel-original-reply.md`（commit `fad3acb`）。负责人确认三大战略方向：V5 核心智能闭环、多阶段匹配漏斗、长期专属匹配模型与训练数据积累。效用公式、策略权重、候选数量与模型选择仍为待验证方案，不是生产算法。
B04-CLOSE 零外部模型调用完成：E3/E4 累计账本复算实际聊天 **62** / 批准上限 **49**（超限 **13**）；区分实际发送、历史复用、HTTP 失败、原始 Schema 失败与离线 `STRING_LIST_COERCION`；对 24 对关系做一次有界离线修订/场景证据门禁，不改写历史 exact 表（E0 27、Hy4 E1/E2 30、E1+E3 30、E1+E3+E4 30）。关系智能架构候选：C1+C3（C2 可选）→C4 可配置融合→E0→E1 默认；E2/E3/E4 可选；Eligibility Gate 与 Evidence Validator 强制独立；拒绝默认全串行 E0→E1→E2→E3→E4。
交付合同见 `r08-b/reports/B04-CLOSE-*.md`、`V5-MATCHING-FUNNEL-CONTRACT.md`、`V5-MATCHING-LEARNING-DATASET-CONTRACT.md`、`V5-FEEDBACK-EVENT-AND-LABEL-CONTRACT.md`、`V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md`、`B04-TO-B05-HANDOFF.md`、`B05-DECISION-INPUT-CONTRACT.md`、`B05-EXPERIMENT-PROTOCOL-DRAFT.md`。B04 Development Research：`CLOSED_WITH_LIMITATIONS`。Semantic Accuracy：`UNRESOLVED`。Product Effectiveness：`NOT_RUN`。Production Release：`NO-GO`。`publishesMatch=false`。`finalRecommendation=false`。
## 11. 2026-12-02 B05-01 双向效用与个人策略
批准执行 B05-01，外部模型调用 **0**。新增隔离模块 `r08-b/src/decision_b05/`。独立合成夹具 24 对 / 48 方向（不改 `datasets/b05-inputs` 原清单）。实现四层分离：Evidence → Feature → Personal Policy → Directional Utility；P1–P4 权重 `ILLUSTRATIVE_NOT_LOCKED`；未知/不适用/已知零值分离；五种聚合臂（λ=0.25）；合成阈值方向≥40 / 聚合≥60 对照无阈值门禁。同一用户多候选在 P1 与 P3 下排序反转（偏好型 vs 互补型）。硬边界无法被任何策略救回。默认研究臂候选 `HARMONIC`（设计偏好，非产品效果验证）。Decision Candidate Edge 在阈值臂下 `RESEARCH_ELIGIBLE=4`，无阈值仅资格臂为 12。学习记录可重放；`synthetic=true`，`usableAsTrainingData=false`。运行产物：`datasets/b05-01/runs/b05-01-20261202T040000Z/`。报告：`B05-01-*.md`。未执行 B05-02/B05-03/B06，未训练模型，未改生产代码。Semantic Accuracy：`UNRESOLVED`。Product Effectiveness：`NOT_RUN`。Production Release：`NO-GO`。下一阶段 **B05-02**。`publishesMatch=false`。`finalRecommendation=false`。
