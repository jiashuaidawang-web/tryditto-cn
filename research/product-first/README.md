# 产品驱动重构研究基线

2026-11-29｜研究草案，非生产算法冻结。V4 保留为历史基线，不要求新设计迁就旧实现。

## R01 产品证据

用户四批截图与 Cursor 调研：非学生路径；姓名、性别、约会对象、生日、年龄范围、地点与交通方式/最大时长、族裔及偏好、理想对象、自述、身高及偏好、兴趣及八类细分、照片至少2张且界面6槽、活体检查、关系目标、匹配节奏、职业、首次约会人均预算、来源、dealbreakers、学历及偏好、政治及重要性、宗教及重要性、公开第一句话、教练需求、邮箱验证。截图与现场路径版本可能不同，学生路径未验证。首页 Ditto/Where/You，Message Ditto、Profile、Deep Info、Blocklist、邀请入口。截图含个人照片及邮箱，不复制到新研究资产。原始研究目录 research/tryditto-original/reports/；截图归档在 feature/v4-shadow-matching 的 doc/ditto截图.zip.aa/.ab/.ac（用户报告，未重新核验）。

## R02 逐题用途与语义

事实不等于偏好，偏好不等于硬边界；不在意、未回答、拒绝披露分别处理。关系目标可多选五项（截图验证），匹配节奏四档为服务策略而非恋爱进展速度；预算是约会人均预算而非收入；交通时长用于可达性；兴趣树用于共同体验而非人格推断；学历 same as mine 不擅自解释为至少同等；政治/宗教重要性三档不直接转硬过滤，国内敏感字段默认不进入匹配，待合规审查。Dealbreakers 自由文本可能混合自身描述、正向偏好、否定边界，需解析及确认。教练需求不作为人格缺陷。来源用于增长分析；邮箱、活体用于账号安全；公开第一句话与私密匹配信息分离。

## R03 公开线索与假设

前轮引用的来源（本次未重新核验）：[Business Insider](https://www.businessinsider.com/read-pitch-deck-college-ai-matchmaking-dating-app-ditto-seed-2026-2)、[Surge](https://surge.peakxv.com/companies/ditto)、[早期官网](https://dev.ditto.ai/social)、[TechCrunch](https://techcrunch.com/2026/08/06/gen-z-dating-apps-like-ditto-ditch-swiping-in-favor-of-ai-matchmaking/)、[官网](https://tryditto.com/)。研究线索：Vibe Check、Hobby Match、Pre-date Reasoning、Date Simulation、First Impression、Conversation Flow、专家协作、个性化记忆及真实反馈。内部公式、提示词、模块顺序、独立 Agent 实现均未知。

## 核心设计决策

每人一个逻辑 User Agent，持久状态而非常驻模型进程。六核心：Persona 自身画像、Taste 伴侣偏好、Boundary 个人边界、Intent 关系目标、Expression 表达风格、Memory 关系记忆。外围：匹配策略、约会条件、教练需求、证据、授权、版本。原始事实、结构化理解、明确偏好、边界、待验证假设、未知及真实经验分开。Agent 不替用户同意，不把模拟写成真实记忆。

## R03 匹配与执行

八阶段：Eligibility → Candidate Discovery → Vibe Check → Hobby Match → Date Simulation → Bilateral Decision → Global Matching → Date & Learning。资格确定性执行，未知关键条件待澄清。兴趣四层：类别、细分、互补、共同活动可行。模拟输出证据、共同体验、冲突、未知、话题、约会机会、澄清问题、建议，不预测实际吸引力。双向独立决策 RECOMMEND/EXPLORE/WAIT/REJECT，均推荐才进入全局候选（研究提案）；实际用户确认仍必需。全局协调质量、等待、个人策略和实际可达性，允许不匹配。预算、交通、空闲时间、活动意愿共同决定见面可行性。

## R03 示例及实验要求

虚构 A 小林长期关系、烹饪音乐游戏阅读；B 小雨长期关系、音乐阅读烹饪、重视空间；C 小晴长期关系、旅行摄影运动；D 小禾游戏音乐影视、只想认识朋友。B 共同体验较多，C 互补待验证，D 不应作为恋爱推荐。模拟与真实反馈区分：A 见面后认为倾听重要，形成待确认偏好；B 不想继续不能推导为拒绝某职业。候选漏斗人数、预算例子、评分及规则均示意，不是原版参数。

## 架构草案

七层：产品交互、持久用户智能体、关系发现、关系推理、关系决策、真实关系执行、关系成长。九逻辑角色：User Agent、Profile Analyst、Discovery Agent、Compatibility Agent、Date Simulation Agent、Match Coordinator、Date Agent、Dating Coach、Learning Agent。公共能力 LLM Gateway、Evidence Store、Memory Store、Safety & Consent、Evaluation、Match Lab。角色不等于微服务。四核心资产：用户理解、关系理解、关系决策、关系学习。

## 验收原则

逐题用途覆盖、画像准确、边界零违规、证据真实性、候选发现、双向理解、模拟增量价值、约会可行性、双方接受、实际见面、双方继续意愿、长期学习、用户信任。必须有非模拟基线与真实反馈验证，不能用合成测试替代真实质量。

## 研究续接索引

R01/R02/R03 阶段性研究；R04 下一步 User Agent 深度设计（六核心、逐题映射、证据、记忆、生命周期、对话及确认）；R05 双向推理与模拟；R06 决策与约会；R07 反馈与成长；R08 虚构端到端；R09 V5 架构与技术选型；R10 开发路线及验收。各阶段独立落盘、注明证据与假设、记录决策及开放问题；未获批准不冻结生产算法。

## 开放问题与当前限制

学生路径、全部多选组合、版本差异、真实约会反馈流程、原版实际算法均未完整验证。V4 I02 业务映射22项与M02四项交集0（用户报告），生产及最终算法 NO-GO。本页是阶段性整理，不是 R01–R03 全文逐字归档；没有修改 GitHub 或生产环境。

## 归档补充
GitHub 已核验 feature/v4-shadow-matching 尖端 2b845abc85822cd33fe3df51556ad49a610dfa5e，提交说明明确截图压缩包有 aa、ab、ac、ad 四片；尚未解压核验。研究分支从该提交创建。ChatGPT 研究索引：https://chatgpt.com/space/page_44e7e60763e48191b65c0941c1fa757f


## 2026-11-29 R04 续接更新
历史研究独立报告：[R01](R01-original-product-evidence.md)、[R02](R02-question-intelligence-mapping.md)、[R03](R03-matching-mechanism.md)。[R04 User Agent 设计](R04-user-agent-design.md) 已提交草案，待产品确认。Voice 统一此前 Expression 命名；Claim/Evidence 为新提案。参见 [决策](DECISIONS.md)、[开放问题](OPEN-QUESTIONS.md)、[进度](RESEARCH-STATUS.md)。下一步 R05。此前关于未修改 GitHub 的表述仅指归档前，本研究分支已有文档提交；业务代码与生产未修改。


## R05 续接更新
[R05 双向关系推理与 Date Simulation](R05-relationship-reasoning.md) 草案已提交 823355390d4c1e6203cced7669d2c8b1f8a009a3。关系知识独立于个人知识；双向独立评估后汇总，模拟仅生成证据约束下的假设；E0–E4 对照决定深度推理和模拟的真实增益。下一步 R06，尚未运行实验或冻结生产算法。


## R06 续接更新
[R06 匹配决策与约会执行](R06-matching-and-date-execution.md) 草案已提交 900eef5f8b493b99b1370bbc4dc0114385a019b8。四档个人策略独立闸门、方向证据区间、一般图全局协调、允许空匹配、两阶段约会可行性、邀请及约会双状态机。下一步 R07。未运行实验或冻结算法。


## R07 续接更新
[R07 Memory、Feedback & Learning](R07-memory-and-learning.md) 草案已提交 53ad9bdc468b39fd853899d82891677eabb4499a。个人与平台双学习闭环，真实事件与推断分离，偏好提案经本人确认，记忆按用途检索，平台策略离线验证与审批发布。R08 下一步：端到端实验与算法验证。未运行真实实验或训练。


## R08 阶段一续接
[R08 端到端实验](R08-end-to-end-experiment.md) 82950e1996ea1ce7f9823364b1a4d91bb3dc420b；[样本](r08/fixtures.json)、[运行器](r08/smoke.mjs)、[实际结果](r08/smoke-results.json)。56/56 确定性局部冒烟；发现分支默认值缺陷，完整工程/模型/真实效果 NOT_RUN，生产 NO-GO。R08 保持开放，下一步修复并冻结独立评估集，R09仅可条件性设计。
