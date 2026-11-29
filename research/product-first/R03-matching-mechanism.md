# R03 匹配机制反推
状态：候选架构，未冻结。公开线索沿用 README 来源，本次未独立复核：Business Insider pitch deck、Surge、早期官网、TechCrunch、TryDitto 官网。Vibe Check、Hobby Match、Pre-date Reasoning、Date Simulation、First Impression、Conversation Flow、记忆反馈为研究线索；内部公式、顺序、提示词、持久 Agent 未证实。
## 八阶段
Eligibility（确定性成年、同意、封禁、双向意愿、已确认边界；未知关键条件待澄清）→ Candidate Discovery（结构化、语义、共同体验及互补召回；不预定算法）→ Vibe Check（证据支持的生活及关系理解）→ Hobby Match（类别、细分、参与互补、共同活动意愿）→ Date Simulation（情景假设而非预测）→ Bilateral Decision（两方向独立）→ Global Matching（全局协调，允许空匹配）→ Date & Learning（真实确认、安排、反馈）。
1000用户499500无序对；示意单人漏斗1000→180→50→15→3→1非参数。不得全量大模型对话作为默认。
## 虚构案例
A 28岁软件工程师，长期关系，烹饪音乐游戏阅读，质量优先，地铁45分钟，人均100–200元，不接受抽烟；B 26设计师，烹饪音乐阅读、长期关系、重视空间；C 27摄影师，旅行摄影运动、长期关系；D 25产品经理，游戏音乐影视，只想交朋友。假设成年授权及双向资格通过。B 有共同体验证据，C 互补待验证，D 不应作为恋爱推荐；不是排名实测。音乐创作与欣赏可形成共同活动假设，不能替用户同意。
## 推演与决策
每方向独立输出证据、机会、冲突、未知、澄清、建议。模拟不能创造事实、真实记忆或同意；第一印象与实际吸引力不可可靠预测。RECOMMEND/EXPLORE/WAIT/REJECT 为研究提案，双方推荐才进入全局候选的策略需验证；探索补证、等待不强推、拒绝尊重，硬边界不可覆盖。全局一般图非固定男女二分图；Blossom等可评估但不先固定目标函数；资源、等待、个人策略、真实可达性协调。
## 执行与反馈
约会候选地点需双方交通时间、预算、时间及活动意愿，实际确认后安排。A 真实反馈认为倾听更重要→候选偏好，用户确认后更新；B 只想朋友→本次关系事实，不泛化职业/人格。关系记忆、自身理解、偏好、策略学习分开。
## 七层九角色
产品交互、持久用户智能体、关系发现、推理、决策、执行、成长。User Agent、Profile Analyst、Discovery Agent、Compatibility Agent、Date Simulation Agent、Match Coordinator、Date Agent、Dating Coach、Learning Agent。横向证据、授权、安全、记忆、评估、模型网关、Match Lab。角色不等于微服务。
## 验收
产品覆盖、事实准确、边界零违规、证据真实性、召回、双向理解、模拟增量价值、可行性、双接受、见面、双继续意愿、学习、用户信任。模拟必须对照不模拟基线，真实质量不能由虚构实验代替。未执行模型、未修改代码、未确认原版算法。