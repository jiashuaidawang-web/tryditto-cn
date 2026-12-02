# R09 Security and Privacy

版本：`r09-security-and-privacy-0.1`  
继承：`AGENTS.md`、`.cursor/rules/v5-safety-gates.mdc`、S01 年龄门槛。

## 1. 控制域

| 域 | 要求 |
| --- | --- |
| 认证 | 既有会话；管理端强鉴权（演示验证码 ≠ 生产管理员） |
| 资格/年龄 | 程序独立执行；失败不可匹配 |
| ACL | 默认本人；跨用户仅交付后最小字段 |
| 用途授权 | 三键独立；缺省≠授予 |
| 知识可见 | 未确认不进匹配；对方主观评价不入本人 Persona |
| 边界/拉黑 | L1 硬过滤，分数不可救 |
| 举报 | 独立工单；可触发限制 |
| Prompt injection | 工具白名单；系统指令隔离；输出 schema |
| 工具权限 | 按任务 scope；禁发布匹配工具给对话 Agent |
| 最小化 | 网关出站脱敏；训练不含全量私聊默认 |
| 密钥 | 不入库明文；不提交仓库 |
| 加密 | 传输 TLS；敏感字段加密 `OPEN_DECISION` |
| 审计 | 授权/交付/学习确认可追溯 |
| 事件真实性 | digest registry；禁调用方成功标志冒充删除 |
| 防越权匹配 | Delivery 重验；撤销即时 |
| 防错误学习 | Learning/Training Gate；合成隔离 |

## 2. 环境隔离

| 环境 | 数据 |
| --- | --- |
| 研究 Python | 合成/冻结研究；`usableAsTrainingData=false` |
| local/ci/isolated | 可开测试模式；非生产 profile |
| 生产 | `LEGACY_ONLY`；V5 匹配默认关直至门禁 |

Match Lab / V5_PILOT：保持 fail-closed。

## 3. 安全门禁执行

门禁由**程序**执行，不靠模型自报：EligibilityGate、EvidenceValidator、DeliveryGate、LearningEvidenceGate、TrainingEvidenceGate、IntegrationMode fail-closed。

## 4. 合规 OPEN

OD-S01 敏感画像字段保留；OD-S02 保留期；OD-S03 跨境模型供应商合同。
