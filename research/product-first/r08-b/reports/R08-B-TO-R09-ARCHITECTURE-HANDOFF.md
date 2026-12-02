# R08-B → R09 Architecture Handoff

本轮不锁定最终技术选型，不新增生产代码。

## 四大引擎职责与交互

User → Relationship → Decision → Learning →（确认后）User。  
跨引擎传递版本化可信知识，而非无边界 Agent 聊天。

## 产品主流程输入

Onboarding / Message Ditto / 多阶段漏斗 / 双向关系推理 / 双向效用 / 全局匹配 / 邀请双确认 / 约会智能 / 个人学习 / 全局训练数据飞轮。

## 基础设施候选（待 R09）

Model Gateway、Token 预算、关系缓存、向量索引、事件存储、数据治理、模型注册、评价体系、事务与并发、生产安全门禁。

Java21 + Spring Boot 仍为候选；Python 隔离研究不代表生产栈。

## 既有工程资产

评估复用：V3/V4；`feature/v5-engineering` M00/M01。  
M02 不在本轮继续；生产 MatchingSolver/WeekRunner/Scorer/Blossom 未改。

## 学习数据飞轮

从第一天即可按合同积累：决策时知识、关系特征、策略、候选集、选择/未选择原因、曝光、接受/拒绝、约会结果、反馈、窗口、版本。真实训练另需 GLOBAL 授权与成熟门禁。

详细必修项见 `R09-ENGINEERING-REQUIREMENTS-AND-BACKLOG.md`。
