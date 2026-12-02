# R09 Risk and Requirements Matrix

版本：`r09-risk-and-requirements-matrix-0.1`  
继承：`r08-b/reports/R09-ENGINEERING-REQUIREMENTS-AND-BACKLOG.md`（R09-01…25）。  
追加：R09 提示词中的 B06-02 审计项 A–L → R09-26…37（**非**冻结报告内已字母化专节；见学习平台 §6 来源说明）。  
有文档 ≠ 关闭问题。

## 1. R09-01…25（摘要追踪）

| ID | 发现 | 目标设计文档 | 实现里程碑 | 验收 |
| --- | --- | --- | --- | --- |
| R09-01 | 无独立语义金标/Holdout | EVAL | 语义专项 | 预注册通过 |
| R09-02 | 证据授权快照绑定不足 | DB/Knowledge/Security | 知识+匹配 | digest+consent 强制 |
| R09-03 | 多作用域特征映射 | Matching/Rel | 关系 | 单测+审计 |
| R09-04 | E3/E4 幻觉入链风险 | Matching | 关系 | 默认链不含 |
| R09-05 | 模型预算治理 | Model Gateway | R10-M0+ | 账本强制 |
| R09-06/19 | UNKNOWN 赋值 | Matching/Learning | 决策 | 永不 0/50 |
| R09-07 | 万用户全图未验证 | Matching | 求解 | 全图或近似界 |
| R09-08 | 可终止求解 | Matching | 求解 | 终止保证 |
| R09-09 | 多用途/容量 | Matching | 求解 | 约束测试 |
| R09-10 | 候选历史不全 | DB | 匹配 | 全量持久化 |
| R09-11 | 交付收据绑定 | Matching/Event | 交付 | expected_bind |
| R09-12 | 事件提交态 | Event | 事件 | CAS 后事件 |
| R09-13 | 事务边界 | Event/DB | 全程 | 评审+IT |
| R09-14 | 并发幂等 | Event | 交付/学习 | 同键异内容拒 |
| R09-15 | 逐用户授权 | Consent/Learning | 授权 | 非聚合布尔 |
| R09-16 | 旧版本保护 | Learning/Knowledge | 学习 | reject stale |
| R09-17 | 确认绑定提案 | Learning | 学习 | digest |
| R09-18 | 特征重算 | Rel/Learning | 关系/学习 | 按候选知识 |
| R09-20 | 真实重放 | Event/Eval | 学习 | e2e 重放 |
| R09-21 | 训练撤回删除 | Learning/Security | 全局数据 | 删除流程 |
| R09-22 | registry 仅 ID | Learning | 学习 | ID+digest |
| R09-23 | 学习事件关系绑定 | Learning | 学习 | 双方/方向/决策 |
| R09-24 | 授权消费时点 | Consent/Learning | 学习 | ref+receipt+asOf |
| R09-25 | 禁止常量 0 假安全 | Eval | 全程 | 指标实测 |

## 2. B06-02 → R09-26…37

| ID | 对应 | 设计 | 里程碑 | 验收 |
| --- | --- | --- | --- | --- |
| R09-26 | A 治理 vs 训练过滤 | Learning | 全局数据 | 过滤器单测 |
| R09-27 | B temporal 标签可用 | Learning | 全局数据 | split 泄漏套件 |
| R09-28 | C labelAvailableAt | DB/Learning | 全局数据 | 非空门禁 |
| R09-29 | D frozenPayload 绑定 | Event/Learning | 学习 | 篡改拒 |
| R09-30 | E 方向用户顺序 | Learning | 学习 | 属性测试 |
| R09-31 | F 特征 digest 重验 | Feature Store | 学习 | 重放 |
| R09-32 | G 回执权威签发 | Consent | 授权 | 伪造失败 |
| R09-33 | H sourceEventRefs 完整 | Learning | 学习 | 合同测试 |
| R09-34 | I policyVersion 方向 | Learning | 学习 | 双向夹具 |
| R09-35 | J 双方特征合同 | Learning | 全局数据 | schema |
| R09-36 | K 重放覆盖 | Eval | 多里程碑 | 清单门禁 |
| R09-37 | L lineage 全量 | DB/Learning | 全局数据 | count 对齐 |

## 3. 追加工程风险

| ID | 风险 | 设计 | 里程碑 | 验收 |
| --- | --- | --- | --- | --- |
| R09-38 | 盲目续 M02 忽略 R08-B | R10-M0 | R10-M0 | 首包=再基线 |
| R09-39 | 改冻结求解器 | Reuse/AGENTS | 全程 | 规则+CI |
| R09-40 | V26 空消费者当完成 | Audit | 知识 | 集成测有消费者 |
| R09-41 | 真实模型成本失控 | Gateway | 网关 | 预算硬停 |
| R09-42 | 性能静默 Top-K 截断 | Matching | 求解 | 指标暴露 truncation |
| R09-43 | 隐私删除外部 DONE 假完成 | Security | 合规 | 端到端删除证明 |
| R09-44 | 运营无成本可视 | Ops | 运营 | Admin ledger |
| R09-45 | 研究合成冒充效果 | Eval | 全程 | 门禁文案 |
| R09-46 | 研究分支 V26=shadow 与工程分支 V26=knowledge 冲突 | DB/Audit OD-08 | R10-M0/M2 | 合并线新版本号；不改历史 checksum |
| R09-47 | `v4-ci.yml` 未触发 `feature/v5-engineering` | Deploy | R10-M0 | 分支纳入 CI 或显式豁免记录 |
| R09-48 | Home「Message Ditto」实为 alerts 片，无对话 API | Product/FE | R10-M3 | 有界对话闭环替换标签 |
| R09-49 | `demo-mode` 默认 true；SMS 无运营商客户端 | Security | R10-M1/上线前 | 生产关 demo；运营商验收 |
| R09-50 | Flywheel S 与 DMM S 同号混读 | Learning | 文档+实现 | 两套阶梯分字段存储 |

Production Release 在关键项未验收前保持 **NO-GO**。
