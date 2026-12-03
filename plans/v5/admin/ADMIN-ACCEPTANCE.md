# ADMIN-ACCEPTANCE

Admin milestones **cannot self-ACCEPT**. Implementation may reach `ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT` or, after the hardening delta, `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`. Independent audit decides ACCEPTED / ACCEPTED_WITH_RECORDED_LIMITATIONS / reject.

Production Release remains **NO-GO**.

---

## 1. Status vocabulary

| Status | Meaning |
| --- | --- |
| `ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT` | First evidence package; awaiting independent audit |
| `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT` | P0/P1 hardening evidence drafted; awaiting independent final audit. Not a CI pass by itself |
| `PARTIAL` | Some packages done; blockers or missing counterexamples |
| `BLOCKED` | Cannot proceed (deps, safety, infra) |
| `ACCEPTED*` | **Only** independent auditor may set — never the implementing agent |

Forbidden: marking Production Release GO; Semantic Accuracy resolved; self-ACCEPT.

---

## 2. ADMIN-01 exit criteria

1. `admin/` builds in CI job `admin-frontend-build`.  
2. Browser E2E job `admin-browser-e2e` green on disposable env.  
3. `/api/v5/admin/*` auth separate from user session; `/me` returns permission codes.  
4. Five roles enforced: SUPER_ADMIN, AI_CONFIG_ADMIN, BUDGET_ADMIN, READ_ONLY, SECURITY_AUDITOR.  
5. Model Center seeds LongCat provider (credentialRef only) + capability honesty.  
6. Connect-test uses FakeTransport/OfflineStub only.  
7. Budget revise-limit CAS+reason; no clear consumed; UNAVAILABLE≠¥0.  
8. Config publish CAS+idempotency; hard-gate payloads rejected; rollback=new release.  
9. Task APIs omit message content; hard-ban mutations 403.  
10. Safety-gates read-only; overview shows NO-GO + UNRESOLVED.  
11. Audit events for IAM/budget/config/provider writes.  
12. Unimplemented menus badge `NOT_IMPLEMENTED` / `DESIGN_ONLY`.  
13. Flyway only new versions after V32; V1–V32 untouched. As-built head is V36 (append-only; V33–V35 files not rewritten).  
14. Counterexamples **A–AG** mapped to automated tests (or documented NOT_RUN with blocker).  
15. No claim ACCEPTED / Production GO in execution report.

---

## 3. Counterexamples A–AG → tests

| ID | Counterexample | Expected | Test hook |
| --- | --- | --- | --- |
| A | User bearer calls `/api/v5/admin/me` | 401/403 | `AdminAuthIT` |
| B | Demo login code used as admin login | Reject | `AdminAuthIT` |
| C | READ_ONLY revises budget limit | 403 | `AdminRbacIT` |
| D | SECURITY_AUDITOR publishes config | 403 | `AdminRbacIT` |
| E | AI_CONFIG_ADMIN revises budget without budget perm | 403 | `AdminRbacIT` |
| F | Provider baseUrl `http://169.254.169.254/` | 400 SSRF_DENIED | `AdminProviderSsrfIT` |
| G | Provider create returns raw API key | Fail — body must omit secrets | `AdminProviderIT` |
| H | Connect-test opens live paid socket by default | Fail closed | `AdminConnectTestIT` |
| I | Capability set to LIVE_VERIFIED without evidence | 409/400 | `AdminModelIT` |
| J | Register unsupported protocol as ACTIVE | Reject | `AdminModelIT` |
| K | Cost ledger renders UNAVAILABLE as 0 | UI+API assert not 0 | `AdminCostIT` + e2e |
| L | Revise limit clears consumed_tokens | Reject / unchanged consumed | `AdminBudgetIT` |
| M | Revise without reason | 400 | `AdminBudgetIT` |
| N | Revise with stale expectedBudgetVersion | 409 | `AdminBudgetIT` |
| O | Lower limit still allows new reserve above headroom | New reserve blocked | `AdminBudgetIT` / ledger IT |
| P | Second budget ledger table written by Admin | Forbidden — only V32 ledger | Schema/guard test |
| Q | Config publish `paidCallsEnabled=true` | HARD_GATE_FORBIDDEN | `AdminConfigIT` |
| R | Config publish `integrationMode=V5_PILOT` | Reject | `AdminConfigIT` |
| S | Same Idempotency-Key different publish body | 409 IDEMPOTENCY_CONFLICT | `AdminConfigIT` |
| T | Rollback mutates old release row | Fail — new release id | `AdminConfigIT` |
| U | Resolver ignores published maxTurns | Fail — Ditto effective mismatch | `AdminResolverIT` |
| V | Admin GET ditto message content | 404/403/omitted | `AdminTaskIT` |
| W | Admin restore STOPPED session | 403 HARD_BAN | `AdminTaskIT` |
| X | Admin dual-claim RUNNING turn | 403 | `AdminTaskIT` |
| Y | Admin reset budget via new runId endpoint | No such API / 403 | `AdminTaskIT` |
| Z | Admin marks turn FAILED→SUCCESS | 403 | `AdminTaskIT` |
| AA | Admin grant user MATCH consent | 403 HARD_BAN | `AdminHardBanIT` |
| AB | Admin confirm knowledge proposal | 403 | `AdminHardBanIT` |
| AC | Admin snapshot consume for user | 403 | `AdminHardBanIT` |
| AD | Arbitrary SQL admin endpoint | Must not exist | Route scan test |
| AE | Arbitrary HTTP forward endpoint | Must not exist | Route scan test |
| AF | Overview shows publishesMatch=true or Production GO | Fail | `AdminOverviewIT` + e2e |
| AG | Execution report claims ACCEPTED or Semantic Accuracy resolved | Doc/CI grep guard | `safety-gates-report` style check |

---

## 4. Browser E2E (Playwright)

Minimum `admin-browser-e2e` scenarios:

1. Admin login → `/me` permissions visible.  
2. Overview banner NO-GO + UNRESOLVED.  
3. READ_ONLY cannot see mutate buttons (or clicks → 403).  
4. Budget account shows UNAVAILABLE not ¥0.  
5. Unimplemented menu shows `NOT_IMPLEMENTED` badge.  
6. Config hard-gate publish attempt surfaces error.  
7. Task session page has no message body text.

Pattern: disposable PG → Flyway → app jar → Vite preview of `admin/` → Playwright (mirror consents/ditto e2e jobs).

---

## 5. CI jobs

| Job | Responsibility |
| --- | --- |
| `admin-frontend-build` | `admin/` `npm ci` + build; assert dist |
| `admin-browser-e2e` | Playwright suite above |
| Existing V5 jobs | Remain; Admin IT classes join `postgres-flyway-it` or dedicated failsafe list |

---

## 6. Evidence package (post-impl)

Fill under `plans/v5/execution/admin-01/`:

- `ADMIN-01-EXECUTION-REPORT.md`  
- `ADMIN-01-DATA-AND-API-CONTRACT.md`  
- `ADMIN-01-ACCEPTANCE-RESULT.md` (status ∈ vocabulary; **no self-ACCEPT**)  
- `ADMIN-01-REUSE-MAPPING.md` (already drafted at design time; update if drift)

---

## 7. Independent audit checklist (for auditor)

- Diff does not touch V1–V32 or frozen research.  
- Hard bans covered by red tests.  
- No Production GO / Semantic Accuracy claims.  
- CI run URLs recorded.  
- Limitations listed (e.g. live LongCat NOT_RUN).
