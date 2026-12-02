# R09 安全与隐私

状态：`ARCHITECTURE_DESIGN`（待 ChatGPT 审查 + 负责人确认）  
门禁：Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO` · `publishesMatch=false` · `finalRecommendation=false` · `usableAsTrainingData=false`

本文描述必须保持的控制与 R10 要补的控制。它不提供绕过步骤。现网行为标 `ORIGINAL_PRODUCT_EVIDENCE`，研究限制标 `RUN_EXPERIMENT`，补强设计标 `V5_AUTONOMOUS_DESIGN`。

## 1. 控制目标

```mermaid
flowchart TD
  User["登录用户"] --> Session["不透明 Bearer 只存哈希"]
  Session --> Acl["主体 = 会话 userId"]
  Acl --> Consent{"用途同意?"}
  Consent -->|MATCH GRANTED| Pool["可进入新匹配池"]
  Consent -->|否则| Out["UNKNOWN 与 REVOKED 不进池"]
  Acl --> Knowledge["只读本人知识"]
  Knowledge --> Trust{"用户已确认?"}
  Trust -->|否| Untrusted["不得当匹配事实"]
  Trust -->|是| Snap["快照摘要绑定"]
  Snap --> Decision["决策只消费快照"]
  Decision --> Publish{"生产门禁"}
  Publish -->|关闭| NoMatch["不发布"]
```

长期约束（仓库 `AGENTS.md`）：不启用生产 V4 匹配，不做真实反馈学习，不调用生产数据库或生产 Qdrant；不修改 `WeekRunner`、`Scorer`、`MatchingSolver`、`Blossom`，不降低 S01 安全门槛；不把未校准分数写成生产概率。

## 2. 认证

`ORIGINAL_PRODUCT_EVIDENCE`。

- 会话：32 字节随机，base64url；库内 SHA-256（`SessionService`）。比较前不记录原文。
- 传输：`Authorization: Bearer`。错误令牌视为匿名，入口返回 `401 UNAUTHENTICATED`。
- 无 Cookie 会话，CSRF 关闭是因为无 Cookie，不是因为可以信任任意来源写请求。浏览器仍只接受自己的源。
- 登出使当前会话失效。注销撤销会话（账号生命周期文档）。
- 短信与邮件验证码有冷却与错误锁定（`429`）。
- 演示登录码只存在于演示配置。它不是生产管理员认证。生产 `application-prod.yml` 要求 `DEMO_LOGIN_CODE` 来自环境，且 `allow-dev-keys: false`。
- 管理员来自账号标志映射的 `ROLE_ADMIN`，不是客户端自报 `isAdmin`。

`V5_AUTONOMOUS_DESIGN`：V5 写接口的幂等键与会话绑定。服务账号若将来存在，不能持有用户确认权限。

## 3. 资格与年龄

- 入驻生日校验：未满 18 周岁 `422 UNDER_AGE`，文案「见一面仅面向 18 岁以上的在校大学生」（`AnswerValidator`）。这是产品资格，不是年龄估计模型。
- 学生身份走邮箱验证，`409 EMAIL_NOT_VERIFIED` 时不能把人送进匹配完成态。
- 停用、注销中：`403 ACCOUNT_INACTIVE`。
- 照片不合格：`403 PHOTO_ISSUE`，不进入对外展示。
- 硬约束、屏蔽、未授权与发布竞争时不得发布（`PublishSafetyIT` 中 block / delete / hard constraint / revoke 竞态）。

`OPEN_DECISION-COUNSEL`：高校邮箱、敏感偏好、算法告知的律师审查时间未定。审查完成前，敏感项默认不进匹配特征，也不进训练样本。

年龄门禁不能改成模型判断。模型说「看起来成年」无效。

## 4. 访问控制与跨用户隔离

| 规则 | 落地 |
| --- | --- |
| 主体 | 控制器使用 `@AuthenticationPrincipal` 的 `userId` |
| 对象 | 路径中的资源必须属于该用户，或用户是该匹配/邀请的一方 |
| 失败 | 他人知识、他人反馈、他人会话返回 404，避免用 403 确认存在性。`OPEN_DECISION-404-VS-403`：邀请 ID 不可猜测（随机）时 404；短整型遗留 match id 保持现有 `MATCH_NOT_FOUND` |
| 列表 | 查询条件带 `user_id`，不用客户端过滤补救 |
| 管理 | `/api/admin/**` 与 `/api/match-lab/**` 角色分离。管理员默认不能读聊天正文和提示词 |
| 诊断 | `/api/internal/profile-diagnostic` 在生产与 `LEGACY_ONLY` 不提供画像答案（现实现 404） |

禁止：用请求体 `userId` 指定操作对象；用聚合布尔「某方已同意」代替逐用户回执（R09-15）；在日志里打印令牌、验证码、`DATA_KEY`。

匹配卡只包含交付层允许的字段。对方未确认知识、屏蔽原因、内部 `hold_reason` 不出现在卡面或错误体（V13：hold reason 不复制到卡或错误体）。

## 5. 用途同意

三种用途分开存储、分开撤回、分开消费：

| 用途 | 允许 | 不允许 |
| --- | --- | --- |
| `MATCH` | 进入新的匹配池 | 当作学习或训练授权 |
| `PERSONAL_LEARNING` | 为本人生成待确认假设与有界策略提案 | 写入全局样本 |
| `GLOBAL_MODEL_TRAINING` | 在回执有效时进入可重建数据集 | 缺任一方回执仍入样；过期仍用 |

`MATCH` 的现网写入口只有 `/api/me/matching-consent`。缺行 = `UNKNOWN` ≠ `GRANTED`。撤回立即离开新池。已发生约会与反馈保留审计，不改写成未发生。

训练消费绑定 `consentRef + receiptDigest + asOf`（R09-24、R09-32）。回执摘要必须能对照服务端保存的规范化正文重算；调用方自带的 `consentAllowed=true` 无效（B06-02 训练门禁：不信任调用方成功标志）。

撤回链：用户 → 源事件 → 特征快照指针 → 样本 → 数据集版本 → 模型版本。受影响数据集 `REBUILD_REQUIRED`。旧集不能作新训练输入。算法回滚不恢复已撤授权。本设计不声称模型遗忘已经做到（研究收口写明 R09/R10 才处理）。

`LEGACY_ONLY` 的注销仍不调用 `eraseActor`。这是已知缺口，不是 V5 已合规的证据。隔离测试模式会登记擦除任务，但关系数据库提交不等于 Qdrant 已删除。

## 6. 知识可见性与边界

`KnowledgeTrust`（`5e2f0e2`）：匹配可信仅当用户确认，且认识状态为 `OBSERVED` 或 `INFERRED`。自由文本模型候选保持不可信。

| 状态 | 匹配可见 | 本人可见 | 对方可见 |
| --- | --- | --- | --- |
| `UNCONFIRMED` | 否 | 是 | 否 |
| `USER_CONFIRMED` + 已知 | 按用途与快照 | 是 | 仅交付字段，不是原话 |
| `UNKNOWN` | 作为未知，不填默认分 | 是 | 否 |
| `USER_REJECTED` | 否 | 是 | 否 |
| `CONFLICTED` | 否，直到人处理 | 是 | 否 |
| 私密/硬边界 | 阻断，策略分不能救回 | 本人 | 否 |

确认必须带 `baseRevision + proposalDigest`。旧确认不能覆盖新修订。模型工具没有 confirm 权限。

快照写入 `content_digest` 与 `consent_version`（V26）。决策引用快照摘要，而不是「最新画像」（禁止用三个月后的画像解释当时的匹配）。

## 7. 屏蔽、举报、安全保留

- 屏蔽：`/api/blocks`，上限 20，至少一种联系方式。发布与屏蔽竞态不发布。
- 举报：遗留 `POST /api/matches/{id}/report`，类别必须在枚举内，否则 `422 CATEGORY_UNKNOWN`。
- 感到不安全：反馈字段与举报并列，不折成低星。
- 安全保留 `hold_reason` 只留内部列。
- 连续举报与处罚规则沿用现有领域机，R10 不降低 S01。

V5 约会取消的 `reasonClass=SAFETY` 进入安全队列，不进入关系效用负样本，也不进入公开评价。

## 8. 提示注入与工具权限

Message Ditto 与抽取任务把用户文本当数据，不当指令。设计要求：

| 控制 | 行为 |
| --- | --- |
| 系统指令与用户文本分通道 | 用户文本不能改工具白名单 |
| 工具白名单 | 只读：本人进度、本人未确认提案、本人已确认主张的展示字段 |
| 禁止工具 | 发布匹配、改同意、确认知识、读他人行、读密钥、发起训练 |
| 隔离 | 试图让模型忽略规则、导出提示词、代表对方同意：本轮 `PROMPT_QUARANTINED`，提案为空 |
| 输出 | 提案是结构化字段 + 摘要，不执行模型返回的 URL 或代码 |
| 预算 | 超限即停，不降级成「无账本也调用」 |

这些是产品控制，不是攻击操作说明。检测规则的具体词表在实现里程碑另行评审，不写进本文当过滤器配方。

`ModelGateway` 已有任务允许表与付费开关，默认拒绝付费实时调用。允许表本身不是安全边界的全部：即使路由允许 `ditto.chat`，工具层仍拒绝发布。

## 9. 最小化、密钥与加密

最小化：

- 训练集保存决策时特征引用、标签、同意指针与版本。不保存全量聊天。不把对方主观评价写入本人画像（数据集合同）。
- 网关账本不存提示词全文。
- 日志禁止验证码、令牌、密钥、完整手机号。现有 CI 已在失败日志里丢弃含 `password`、`jdbc:`、`api-key`、`bearer ` 的行（`.github/workflows/v4-ci.yml`）。
- 照片按现有上传票据与大小/类型限制。原图访问走签名或本人会话。

密钥：

- 生产无默认密钥。`DB_URL`、`DB_USERNAME`、`DB_PASSWORD`、`DATA_KEY`、`HASH_PEPPER`、`DEMO_LOGIN_CODE` 缺失则启动失败。
- `aiditto.crypto.allow-dev-keys: false`（生产）。
- 不把密钥写入仓库、R09 文档或研究运行 JSON。
- 会话只存哈希。同意与知识摘要用 SHA-256 十六进制（V26 检查约束），摘要不是加密。

加密：`V5_AUTONOMOUS_DESIGN` 延续现有字段级加密/哈希胡椒的账号实践。传输用 TLS（部署环境的边缘，不在应用里自签当生产）。`OPEN_DECISION-FIELD-ENCRYPTION`：哪些新列（聊天正文、反馈自由文本）必须字段加密，等律师与实现评审，默认自由文本按敏感处理。

备份中的密钥与库分离。备份不等于可在研究笔记本上恢复生产库。

## 10. 审计与事件真实性

必须同时成立才记成功事件：

1. 业务事务 CAS 成功；
2. 主体是会话用户；
3. `expectedBind` / 提案摘要 / 同意回执与库存一致；
4. 幂等键未与另一正文冲突。

失败不入账，不把异常当成成功（R09-12）。调用方传入的 `confirmed=true`、`synthetic=true` 的反面、`usableAsTrainingData` 都不作为真实性来源。

审计行至少：操作者、动作、对象类型、对象 id、时间、请求 id、结果码。管理遗留跑批已有 `db.audit`。V5 扩展到同意变更、知识确认、邀请动作、网关拒绝。审计不含提示词和对方评价正文。

研究历史事件在审计限制解除前保持隔离：B05-03 与 B06-01 历史资产不补造成已确认（训练门禁报告：接受数为 0）。

## 11. 反越权匹配与反错误学习

反越权匹配：

- 未授权、未入驻、未成年、停用、屏蔽、硬边界、安全保留：不进池。
- 管理员与演示不能绕过未知同意。
- 空匹配合法。禁止为了「有结果」降低门槛或截断后宣称最优（万级 Top-800 截断不是完整最优，见风险矩阵 R09-07）。
- 未知效用保持未知，禁止赋 0 或 50 再参加排序（R09-06、R09-19）。
- 单方接受不发布互相匹配。模型不代替接受。
- `V4_SHADOW` 与 `V4_PILOT` 启动即失败。`allowsProductionV4()` 恒为 false。影子结果不能进入发布、通知或生产 `match`。

反错误学习：

- 未确认假设不改变下一轮生产排序。
- 未曝光、未回复、超时、未选中不是负样本（B06-02）。
- 时间冲突取消不写入关系负标签。
- 单侧拒绝只进入该方向的接受任务。
- 旧知识版本不能经 apply 覆盖新事实（R09-16）。
- 同一事件 ID 不同内容拒绝（`ID_CONTENT_CONFLICT`），禁止两个都当通过。
- 均匀加分式「每个候选 + 同一特征」不能当个性化重算（R09-18）。
- 方向必须校验用户顺序，禁止把 B→A 样本统一标成 `policyVersionA`（R09-30、R09-34）。
- `futureInformationLeak` 必须实测，禁止常量 0 当安全（R09-25）。
- 个人学习记录不是全局训练语料，直到独立授权与成熟门禁。当前 `usableAsTrainingData=false`。

## 12. 合成、测试与生产隔离

| 环境 | 数据 | 模型 | 匹配发布 |
| --- | --- | --- | --- |
| 研究 Python `r08-b` | 合成运行目录 | B06-02 外部调用 0 | 否 |
| 本地 / CI / isolated | 库名 `aiditto_s01_test`、`aiditto_lab_e2e` 或 `_test` / `_e2e` 结尾 | 网关默认不付费 | 仅测试断言里的遗留发布安全，不打开 V5 |
| `V4_INTEGRATION_TEST` / `V4_SHADOW_TEST` | 须同时满足环境名、非生产 profile、隔离库 | 不授予反馈学习 | 影子不进生产 match |
| 生产 | 生产库 | `LEGACY_ONLY`，画像处理 `processing-enabled: false` | V5 **NO-GO** |

禁止把合成样本写入真实训练表，禁止用生产库跑研究脚本，禁止把测试通过标志当成外部索引已删除。

Match Lab 默认关闭。生产 profile 保持关闭。

## 13. 可编程安全门禁

这些检查应在进程启动或每次写路径上失败关闭，而不是只写在文档里。已有项标已实现；未做项是 R10 的门，不是当前能力。

| 门禁 | 现状 | 失败行为 |
| --- | --- | --- |
| `ProductIntegrationMode.parse` 拒绝 `V4_SHADOW`、`V4_PILOT` | 已实现 | 启动失败 |
| 空白模式 = `LEGACY_ONLY` | 已实现 | 保持遗留 |
| `allowsProductionV4()==false` | 已实现 | 不能打开生产 V4 |
| 测试模式三重条件（环境、profile、库名） | 已实现 | 启动失败 |
| 匹配同意非 `GRANTED` 不进池 | 已实现 | 不发布 |
| 未知同意不能被管理员/演示绕过 | 已有 IT | 测试红则不能当通过 |
| 付费调用默认关 | `ModelGateway` 已实现 | 抛错，不调用 |
| 任务允许表 | 已实现 | 未知任务拒绝 |
| `KnowledgeTrust` | 纯函数已实现，无生产消费者 | 未接入 ≠ 已保护匹配 |
| 预算账本缺失即拒绝 | **未实现** | R10 设计：无账本配置则网关拒绝，而不是无限 |
| `NEW` 发布入口 | **不应存在** | `publish=true` 拒绝 |
| 评价接口写生产 GO | **不应存在** | 只读门禁字段 |
| 客户端 `usableAsTrainingData` | 合同忽略 | 服务端恒 false，直到独立门禁 |

研究侧已有且不得回写成生产通过的旗标：`publishesMatch=false`，`finalRecommendation=false`，`usableAsTrainingData=false`，`formalModelTraining=0`。

## 14. 残留风险（指向矩阵）

- 生产注销不擦 V4 行。
- V26 知识表尚无消费者，确认路径未强制摘要。
- B06-02 A–L（矩阵 R09-26…37）仍是数据治理缺口。
- 遗留管理员 `match-runs` 仍能发布遗留周匹配。该能力不是 V5 放行。
- 语义金标未过，任何「理解准确」的界面或 API 字段都是越权宣称。

Production Release 保持 **NO-GO**。
