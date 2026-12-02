# R09 前端页面地图

状态：`ARCHITECTURE_DESIGN`（待 ChatGPT 审查 + 负责人确认）  
客户端决策：H5 优先，见工程计划 `plans/v5/adr/ADR-005-h5-first-client.md`（`feature/v5-engineering` @ `5e2f0e2`）。微信小程序是后续分发，不进入本 MVP 页面地图。  
门禁：Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO`

证据：`5e2f0e2` 的 `web/src/main.tsx`、`web/src/landing/routes.tsx`、`web/src/app/routes.tsx`、`web/src/app/MatchingConsentPage.tsx`、`web/src/matchlab/MatchLab.tsx`。当前研究分支工作区还没有同意页文件，以工程提交为准。标记 `ORIGINAL_PRODUCT_EVIDENCE`。新增页标 `V5_AUTONOMOUS_DESIGN`。

栈：现有 Vite + React H5。R10 不另起客户端工程。`OPEN_DECISION-NOTIFY-CHANNEL`：短信只作召回通知的默认假设来自既有产品研究；是否在 MVP 发送、文案与供应商未在本图锁定。事实界面仍在 H5。

## 1. 信息架构

```mermaid
flowchart TD
  Landing["/ 落地"] --> Login["/login"]
  Login --> Onboarding["/onboarding"]
  Onboarding --> Home["/home"]
  Home --> Consent["/matching-consent"]
  Home --> Reveal["/reveal/:matchId 遗留卡"]
  You["/you"] --> Consent
  You --> Account["/account"]
  You --> Block["/blocklist"]
  Knowledge["/knowledge 新"] --> Ditto["/ditto 新"]
  Home --> Knowledge
  Invite["/invitations/:id 新"] --> Date["/dates/:id 新"]
  Date --> Feedback["/feedback/:id 新"]
  Feedback --> Learn["/learning 新"]
  Ops["/ops 管理员"] --> Lab["/match-lab 实验台"]
```

登录守卫：非 mock 且无 token → `/login`。未完成问卷 → `/onboarding`（`RequireLogin` / `Onboarded`）。Mock 构建可用 `?demo=1` 灌样本，生产构建不能依赖这条路径。

## 2. 用户页

| 路径 | 标记 | 页面 | 主要状态 | API 依赖 |
| --- | --- | --- | --- | --- |
| `/` | `REUSE` | 落地 | 匿名 | 无 |
| `/manifesto` | `REUSE` | 宣言 | 静态 | 无 |
| `/terms` `/privacy` `/cookies` | `REUSE` | 法律文本 | 静态。与匹配同意不是同一份决定 | 无 |
| `/login` | `REUSE` | 手机验证码登录 | 发送冷却、验证码错误、锁定 | `POST /api/auth/sms/send`、`POST /api/auth/login` |
| `/onboarding` | `REUSE` | 问卷 | 逐题、可保存进度、未满 18 岁拒绝、完成 | `PUT/GET /api/onboarding/*`、`POST /complete` |
| `/home` | `REUSE` | 登录后首页 | 无本周卡、有遗留卡、照片问题 | `GET /api/me`、`GET /api/matches/current`、`GET /api/profile` |
| `/where` | `REUSE` | 地点 | 搜索空、已选 | `GET /api/places/search`、`PUT /api/profile/location` |
| `/you` | `REUSE` + 入口 | 我的 | 链到同意、账号、屏蔽 | `GET /api/me`。`5e2f0e2` 的 `YouPage` 已增加同意入口 |
| `/edit-profile` | `REUSE` | 编辑资料 | 字段锁定 | `GET/PUT /api/profile` |
| `/onboarding/edit/:field` | `REUSE` | 单字段 | 校验失败 | 问卷/资料写接口 |
| `/deep-info` | `REUSE` | 深信息 | 可跳过与已填 | 资料 |
| `/blocklist` | `REUSE` | 屏蔽 | 空名单、满 20 条、缺联系方式 | `/api/blocks` |
| `/account` | `REUSE` | 账号 | 停用、恢复、注销确认 | `/api/account/*`、`POST /api/auth/logout` |
| `/voice` | `REUSE` | 情景采集 | 作答、停止、推断未当匹配事实展示 | `/api/voice/*` |
| `/matching-consent` | `NEW` 页 + `REUSE` API | `MatchingConsentPage` | 见第 4 节 | `GET/POST/DELETE /api/me/matching-consent` |
| `/reveal/:matchId` | `REUSE` | 遗留揭晓 | 无资格、保留、可接受 | 遗留匹配卡 |
| `/match/:matchId/date` | `REUSE` | 遗留选时段 | 空时段、未知时段 | `POST /api/matches/{id}/slots/confirm` |
| `/match/:matchId/feedback` | `REUSE` | 遗留反馈 | 已提交、不安全 | `POST .../feedback`、`.../report` |
| `/demo` | `REUSE` 非生产 | 演示面板 | 演示关闭则不可用 | `/api/demo/*` 关闭时 404 |
| `*` | `REUSE` | 404 | — | 无 |

`NEW` 产品页（未实现，H5 内路由）：

| 路径 | 页面 | 状态 | API |
| --- | --- | --- | --- |
| `/consents` | 分用途同意 | `MATCH` 只展示并跳到 `/matching-consent`；个人学习与全局训练各自授予/撤回 | `/api/v5/me/consents/*` |
| `/knowledge` | 可信知识 | 已确认、未确认、未知、冲突、已拒绝 | `GET /api/v5/me/knowledge/claims` |
| `/knowledge/proposals/:id` | 确认提案 | 摘要一致可确认；过期修订；拒绝 | confirm / reject |
| `/ditto` | Message Ditto | 开场、等待、隔离、预算停、已停止 | `/api/v5/me/ditto/*` |
| `/matching` | V5 本周结果 | 门禁关闭的空态、真空匹配、有邀请 | `GET /api/v5/me/matching/current` |
| `/invitations/:id` | 双确认 | 待我确认、我已确认对方未确认、互相、拒绝、过期、撤回 | 邀请 API |
| `/dates/:id` | 约会 | 建议、我的提案、双方确认、取消、签到 | 约会 API |
| `/feedback/:id` | 方向反馈 | 只写我的方向；未见面与拒绝分开 | `POST /api/v5/me/feedback` |
| `/learning` | 个人学习 | 假设待确认、策略版本、未授权 | `/api/v5/me/learning/*` |

`/home` 在 V5 门禁关闭时继续走遗留卡，并展示「新匹配未开启」。不要用假候选人填充。`OPEN_DECISION-LEGACY-CARD`。

## 3. 运营页

实验台已经存在，默认不是生产运营台。Match Lab 需要管理员，且实验室开关默认关闭（`AGENTS.md`：只打开开关不够，环境还须 `local` / `ci` / `isolated`）。

| 路径 | 标记 | 用途 | API |
| --- | --- | --- | --- |
| `/match-lab` | `REUSE` | 总览 | `GET /api/match-lab/overview` |
| `/match-lab/profiles` | `REUSE` | 实验画像 | profiles |
| `/match-lab/candidates` | `REUSE` | 候选 | recall |
| `/match-lab/score` | `REUSE` | 分数。不得写成恋爱概率 | score |
| `/match-lab/reasoning` | `REUSE` | 推理试验 | reasoning |
| `/match-lab/global` | `REUSE` | 全局试验 | global |
| `/match-lab/feedback` | `REUSE` | 反馈试验 | feedback |
| `/match-lab/learning` | `REUSE` | 学习试验 | learning |
| `/match-lab/strategy` | `REUSE` | 策略试验 | strategy |
| `/match-lab/replay` | `REUSE` | 重放 | replay |
| `/match-lab/safety` | `REUSE` | 安全视图 | safety、production-gate |

`NEW` 运营 H5（仍是同一 Vite 应用，管理员角色，生产匹配保持关闭）：

| 路径 | 状态 | API |
| --- | --- | --- |
| `/ops` | 门禁条：`LEGACY_ONLY`、`NO-GO`、付费关 | `GET /api/v5/admin/safety-gates` |
| `/ops/runs` | 只读隔离运行；创建按钮只提交 dry-run | `/api/v5/admin/runs` |
| `/ops/ledger` | 成本账本，无提示词全文 | budget、ledger |
| `/ops/evaluation` | 三类评价分开显示，禁止合并成一个通过 | evaluation runs |
| `/ops/legacy-weeks` | 只读链到遗留周次。不提供 V5 发布 | 遗留 `GET /api/admin/weeks` |

运营页每条运行都显示 `publishesMatch=false`。没有这个字段就不渲染「已发布」。

## 4. 异常与关键流

### 4.1 空匹配

```mermaid
stateDiagram-v2
  [*] --> LoadCurrent
  LoadCurrent --> Disabled: V5 门禁关闭
  LoadCurrent --> Empty: selected=false
  LoadCurrent --> LegacyCard: 遗留周卡存在
  Disabled --> Explain: 文案「新匹配未开启」
  Empty --> Explain: 展示 emptyReason 不编造对象
  LegacyCard --> Reveal: 进入 /reveal
```

- 接口 200 且 `selected=false`：空态，主按钮不是「接受」。
- `emptyReason=MATCHING_DISABLED`：说明产品门禁，不写成「本周没有合适的人」。
- 网络失败：保留上次成功画面并标「未能刷新」，不把缓存卡当成新发布。
- 401：回 `/login`。

### 4.2 同意

`MatchingConsentPage` 已实现三种展示：`GRANTED`、`REVOKED`、其余（含加载前）按尚未授权。

| 状态 | 界面 | 下一步 |
| --- | --- | --- |
| 加载失败 | Toast「授权更新失败」，不把本地猜成已授权 | 重试 GET |
| `UNKNOWN` | 「尚未授权」+ 授予 | POST |
| `GRANTED` | 版本号 + 撤回 | DELETE |
| `REVOKED` | 「已撤回」+ 可再授予 | POST |
| 提交中 | 按钮禁用，防重复点 | 等待同一请求 |

页面文案已写明：撤回立即停止新匹配，不改写已经发生的约会或反馈。服务条款页不自动勾选匹配同意。个人学习、全局训练不出现在这一个开关上。`/consents` 未实现前，不要在同意页塞进第二个含义。

### 4.3 知识纠正

| 情况 | 界面 | API 结果 |
| --- | --- | --- |
| 未确认提案 | 并列「这是我说的 / 这不是」 | 未调用 confirm 前匹配不可用 |
| 摘要一致 | 确认成功，修订 +1 | 200 |
| 用户改过字但摘要仍是旧的 | 禁止提交，先重新生成摘要 | 不发请求 |
| 过期修订 | 展示新版本，旧确认按钮失效 | `409 STALE_KNOWLEDGE` |
| 未知 | 显示「还不知道」，不显示中性分 | 无数值 |
| 冲突 | 要求人选择，不自动合并 | `CONFLICTED` |
| 拒绝 | 进入已拒绝，可再用新提案 | `USER_REJECTED` |

模型气泡里的陈述带「待确认」样式，不能用已确认样式。

### 4.4 Message Ditto

| 情况 | 界面 |
| --- | --- |
| 首条 | 可见进度，可停止。不做无限问卷（产品研究对「AI 停不下来」的约束） |
| 等待模型 | 可停止；停止后不再追加提案 |
| 提案 | 卡片跳到 `/knowledge/proposals/:id`，聊天内不自动入库 |
| 提示隔离 | 回复「这条我不能照做」，`proposals` 为空 |
| 预算 | 「今天先到这里」+ `429`，已确认知识不动 |
| 付费关闭 | 若只返回确定性追问，界面标注「不是模型理解」 |
| 工具被拒 | 不展示伪造的对方资料或匹配结果 |

`OPEN_DECISION-DITTO-SCOPE`：首个增量是澄清已有问卷，还是开放闲聊。页面地图按「有界澄清」画；开放闲聊要另一次产品确认。

### 4.5 双确认

```mermaid
stateDiagram-v2
  [*] --> Offered
  Offered --> MineOnly: 我接受
  Offered --> Declined: 我拒绝
  Offered --> Expired: 超时
  MineOnly --> Mutual: 对方接受
  MineOnly --> Declined: 任一方拒绝
  Mutual --> Date: 进入约会
```

- 只显示我的动作和「对方尚未确认」，不显示对方的知识原文。
- 没有「模型已替你接受」。
- 单方接受的页面主文案是「还差对方确认」，不进入约会页。
- 过期：灰色终态，不记成「对方拒绝了你」。
- `expectedBind` 失败：错误条「这次邀请已失效」，刷新详情，不重复提交旧键以外的盲重试。

### 4.6 约会建议

| 区块 | 规则 |
| --- | --- |
| 建议 | 标记为建议。刷新失败不清除已确认时段 |
| 我的时段 | 提交提案，状态「等待对方确认同一方案」 |
| 双方确认 | 仅当 `slotDigest` 相同且两人都确认，才显示已约定 |
| 改期 | 回到提案，旧确认失效 |
| 取消 | 必选原因。时间冲突与关系否定分列 |
| 签到 | 窗口外按钮不可用，对应 `409 CHECKIN_WINDOW` 的遗留语义；V5 用服务端窗口 |

遗留 `/match/:matchId/date` 继续服务遗留卡。V5 `/dates/:id` 不复用那条状态机的「一方确认即完成」。

### 4.7 反馈

- 未见面、见过、愿意再约、感到不安全，是不同控件，不能合成一个星级提交。
- 方向固定为我对这次互动的评价。页面不提供「代对方填写」。
- 不安全与举报走显式入口（遗留 report + V5 `reasonClass=SAFETY`），不埋在评分里。
- 重复提交：遗留 `409 FEEDBACK_EXISTS` 显示「已经提交过」。
- 反馈成功页不写「系统会因此更懂你」，除非个人学习授权已授予且用户确认了后续假设。

## 5. 页面与门禁的对应

| 用户可见承诺 | 允许的页面行为 |
| --- | --- |
| 语义已通过 | 不允许。任何页脚不得写准确率 |
| 越用越准 | 不允许。学习页只说「确认后才会改变你的偏好提案」 |
| 本周已匹配 | 仅遗留卡在遗留发布成功时。V5 空态不算匹配 |
| 生产可发布 | 运营页固定 `NO-GO` |

## 6. 响应式

ADR-005 的 MVP 以手机 H5 为验收宽度。运营页允许在宽屏上两列，但第一版不单独做桌面信息架构。`OPEN_DECISION-DESKTOP`：运营台是否在 R10-M11 增加宽屏布局，不阻塞用户路径。

触控：确认、撤回、接受、拒绝的主按钮间距按现有 `PrimaryButton` 模式，破坏性操作二次确认（注销、撤回全局训练、拒绝邀请）。

## 7. 本轮明确不做

- 不新增页面组件，不改 `MatchingConsentPage.tsx`。
- 不把 Match Lab 放进普通用户导航。
- 不做小程序页面。
- Production Release 保持 **NO-GO**。
