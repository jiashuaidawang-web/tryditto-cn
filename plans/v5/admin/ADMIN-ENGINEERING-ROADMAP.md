# ADMIN-ENGINEERING-ROADMAP

Admin program runs **alongside** R10 milestones. **Do not renumber M0–M13.**

---

## 1. Alignment map

| Admin slice | Primary deliverable | R10 alignment | Depends on |
| --- | --- | --- | --- |
| **ADMIN-01** | Foundation: `admin/` SPA, `/api/v5/admin/*`, IAM (5 roles), 运营总览 (basic metrics), AI 模型中心 / 模型预算中心 / 系统配置中心, Agent Message Ditto `READ_ONLY`, 安全与审计中心, 用户管理 minimal `READ_ONLY` | **After M3**, **before M4** | M3 accepted w/ limitations; ADR-006 |
| **ADMIN-02** | 用户管理 depth + 用户智能管理 read (still no proxy confirm/consent) | Parallel M4–M5 | ADMIN-01 audit-passed |
| **ADMIN-03** | 关系智能管理 + 匹配决策管理 dry-run visibility | Parallel M6–M7 | Decision dry-run APIs |
| **ADMIN-04** | 学习智能管理 views; dataset pointers | Parallel M9–M10 | Learning accrual tables |
| **M11+ ops/eval** | Evaluation runs UI, richer observability, pilot prep | **R10-M11+** (existing roadmap) | Eval protocols; still NO-GO until Production Release Acceptance |

Legacy labels M02–M09 remain mapped inside R10-M2+ per `MASTER-PLAN.md`. Admin numbers are a **separate** ADMIN-* series.

---

## 2. ADMIN-01 work packages

1. Flyway V33–V36 admin foundation (V36 append-only hardening; V1–V35 not rewritten)  
2. Admin auth + RBAC seed  
3. API skeleton + permission filter  
4. `admin/` Vite+Ant Design shell + 12-menu IA (unimplemented badges)  
5. Model Center registries + FakeTransport connect-test  
6. Budget read + revise-limit  
7. Config registry + resolver for Ditto knobs  
8. Task summaries + tool audit  
9. Safety gates + audit list  
10. CI: `admin-frontend-build`, `admin-browser-e2e` + IT negatives  

Exit recorded for the FINAL delta: `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT` (not ACCEPTED). CI for that delta is `PENDING_PUSH`.

---

## 3. ADMIN-02…04 (sketch)

| Slice | Menus deepened | Still forbidden |
| --- | --- | --- |
| ADMIN-02 | `MENU_USERS`, `MENU_USER_INTEL` | Consent/confirm/snapshot consume/full messages |
| ADMIN-03 | `MENU_RELATION_INTEL`, `MENU_MATCH_DECISION` | V5 publish; Production GO |
| ADMIN-04 | `MENU_LEARNING_INTEL` | Marking synth as training-ready |

---

## 4. Relationship to real-model 联调

ADMIN-01 enables **control plane readiness**. Live LongCat spend requires separate prerequisites (M3 list: metering, consent/export, stop gates, structured output, billing states, etc.). ADMIN-01 connect-test stubs do **not** satisfy those.

---

## 5. What this roadmap does not do

- Renumber or skip M4–M13  
- Move architecture tag / rewrite frozen research  
- Replace Match Lab admit rules  
- Claim Semantic Accuracy
