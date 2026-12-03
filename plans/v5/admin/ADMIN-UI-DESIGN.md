# ADMIN-UI-DESIGN

Desktop-first Admin SPA. Not the mobile H5 product. Not Match Lab.

---

## 1. Layout

```
┌──────────────────────────────────────────────────────────────┐
│ Top bar: product mark | env banner | admin name/roles | logout │
├────────────┬─────────────────────────────────────────────────┤
│ Left nav   │ Breadcrumb                                      │
│ (12 L1)    ├─────────────────────────────────────────────────┤
│            │ Page title + status badge                       │
│            │ Content (tables / forms / tabs)                 │
│            │                                                 │
└────────────┴─────────────────────────────────────────────────┘
```

| Region | Behavior |
| --- | --- |
| **Left nav** | Exactly these **12** L1 labels (verbatim); collapse on narrow desktop; hide items lacking any read permission |
| **Top bar** | Env chip (`local`/`ci`/`isolated`/`prod`), integration mode, Production **NO-GO** pill (permanent until gates change outside Admin) |
| **Breadcrumb** | `菜单 / 页面 / 详情` |
| **Content** | Ant Design `Layout` + `Table`/`Form`/`Tabs`/`Drawer`; no card spam |

### Left nav L1 labels (locked)

1. 运营总览  
2. 用户管理  
3. 用户智能管理  
4. 关系智能管理  
5. 匹配决策管理  
6. 约会运营管理  
7. 学习智能管理  
8. AI 模型中心  
9. 模型预算中心  
10. Agent 与任务中心  
11. 系统配置中心  
12. 安全与审计中心  

Do not use `总览` / `用户运营` / `知识运营` (or other legacy shorts) as L1 replacements. Do not invent a 13th menu.

Route base: browser path prefix `/` inside Admin SPA (deployed separately). API base: `/api/v5/admin`.

---

## 2. Environment banners

| Condition | Banner |
| --- | --- |
| Any env | `Production Release = NO-GO` |
| `LEGACY_ONLY` | Green/neutral “legacy product path only” |
| Non-`LEGACY_ONLY` in non-prod | Amber “test/isolated mode — not production matching” |
| `paid-calls-enabled=false` | “Paid model calls closed” |
| `demo-mode=true` | Red “Demo mode — not production admin auth” |
| Semantic Accuracy | Always show `UNRESOLVED` on Overview/Safety |

Banners are **read-only**. No click-to-enable paid/live/pilot.

---

## 3. Page status badges

Every page header shows one of:

| Badge | Meaning |
| --- | --- |
| `IMPLEMENTED` | Wired to real `/api/v5/admin` + tests |
| `READ_ONLY` | Data visible; mutations disabled |
| `DESIGN_ONLY` | UI shell from design; API may 501 |
| `NOT_IMPLEMENTED` | Placeholder copy only |

Unimplemented menus still appear for IA completeness with `NOT_IMPLEMENTED` badge and disabled actions.

---

## 4. Dangerous operation confirm

Mutations that change money, routing, config publish, role grants, or budget limits require:

1. Ant Design `Modal.confirm` with explicit verb (“修订限额”, “发布配置”, “停用管理员”).  
2. Reason string (≥8 chars) where policy requires (`budget.revise`, config publish).  
3. Server-side re-auth of permission + CAS/`Idempotency-Key`.  
4. Success toast includes audit event id.

Never use browser `alert` only. Never one-click publish.

---

## 5. Data display rules

- Phone: mask middle digits.  
- Secrets/`credentialRef`: show ref name only.  
- Costs: if `price_status != KNOWN`, render status text — **never** `¥0.00`.  
- Synthetic invocations: badge `SYNTHETIC`.  
- Message bodies: not shown in ADMIN-01 Task Center.

---

## 6. Ant Design stack (lock after verify)

ADMIN-01 impl must run `npm` resolve and **pin** exact versions in `admin/package.json` lockfile. Design target band:

| Package | Target band | Lock rule |
| --- | --- | --- |
| `react` / `react-dom` | 19.x | Align with `web/` major if feasible |
| `typescript` | ~5.7 | Match repo tooling |
| `vite` | ^6 | Same major as `web/` |
| `@vitejs/plugin-react` | ^4 | — |
| `antd` | ^5.22+ (5.x) | Pin exact after `npm ci` |
| `@ant-design/icons` | ^5 | Match antd major |
| `react-router` | ^7 | — |
| `@playwright/test` | ^1.65 | Align with `web/e2e` |

**Do not** add Ant Design Pro scaffold unless needed; keep a thin App Layout.

After first successful `admin` build in CI job `admin-frontend-build`, copy resolved versions into this section as “Locked” with date — until then treat table as target band.

---

## 7. Auth UX

- Login page distinct from H5 (`/login`).  
- Failed permission → Ant Design `Result` 403, not blank page.  
- Session expiry → redirect login with return URL.  
- Header shows role codes from `/me`, never from localStorage role spoof.

---

## 8. i18n

Chinese primary labels for product terms; English IDs in monospace (`menuId`, permission codes). Optional English UI later — not ADMIN-01 blocker.

---

## 9. Accessibility / density

Desktop density: Ant Design `size="middle"` tables; sticky header; keyboard focus on confirm modals. No mobile-first redesign in ADMIN-01.
