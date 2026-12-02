# R09 Frontend Page Map

版本：`r09-frontend-page-map-0.1`  
客户端：H5-first（`web/` Vite）。本轮不要求全量 UI 实现。

## 1. 用户端

| 路径（建议） | 功能 | 状态 | API | 备注 |
| --- | --- | --- | --- | --- |
| `/login` | 登录 | REUSE | Auth | |
| `/onboarding/*` | Onboarding | REUSE→接知识 | Onboarding/Knowledge | R01 证据深 |
| `/knowledge` | 查看/纠正/确认 | NEW | Knowledge | |
| `/matching-consent` | 授权 | **已有** `MatchingConsentPage.tsx` | Consent | 扩多用途 |
| `/home` | 周期状态 | REUSE | Matching status | 空匹配文案 |
| `/ditto` | Message Ditto | NEW | Ditto | 现状 Home 文案打开 alerts；本路径为设计目标 |
| `/match/result` | 结果/解释 | NEW | Matching result | 无匹配页 |
| `/invitations/:id` | 邀请接受/拒绝 | NEW | Invitation | 双侧独立 |
| `/dates/:id` | 约会建议/确认 | NEW | Date | 变更重确认 |
| `/feedback/:id` | 反馈 | NEW | Feedback | 分方向 |
| `/learning/proposals` | 个人学习确认 | NEW | Personal Learning | |
| `/settings/privacy` | 授权/删除 | NEW | Consent/Erasure | |
| `/safety/report` | 举报 | NEW | Reports | |
| `/history` | 历史 | NEW | 聚合只读 | |

## 2. 运营端（MVP 最小）

| 路径 | 功能 |
| --- | --- |
| `/admin/matches` | 审计匹配（只读+门禁） |
| `/admin/knowledge` | 异常知识工单 |
| `/admin/cost` | 模型成本 |
| `/admin/reports` | 举报处理 |
| `/admin/gates` | 评价门禁状态 |

既有 `AdminMatchController` 可过渡；完整 SPA = P1。

## 3. 异常 UX 要点

- 空匹配：明确「本周无合适匹配」≠ 系统故障。  
- 授权撤回：立即提示影响并退出池。  
- 知识冲突：并排展示证据，禁止静默覆盖。  
- 单侧等待：显示等待态与超时。  
- Message Ditto：展示「待你确认」提案，不装作已写入。

## 4. 依赖关系简图

```mermaid
flowchart LR
  Login --> Onboarding --> Knowledge --> Consent --> Home
  Home --> Ditto
  Home --> Result --> Invite --> Date --> Feedback --> Learn
  Consent --> Privacy
```
