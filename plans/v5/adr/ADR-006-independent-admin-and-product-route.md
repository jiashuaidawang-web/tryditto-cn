# ADR-006 Independent Admin and Product Route

**Status:** Accepted as product-owner decision record for engineering control plane (2026-03-26 / registered in PROJECT-STATUS; formalized here for ADMIN-01).  
**Implementation:** ADMIN-01 code+evidence on `feature/v5-admin-01-control-plane` proposes `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT` only — **not** Admin ACCEPTED. FINAL CI `PENDING_PUSH` (runId `TBD`, testedCommit `TBD`). Prior run `47055267355` @ `8c32ca1` does not cover V36.  
**Does not:** move architecture tag `ditto-v5-architecture-v1.0`, rewrite frozen `research/` docs, or set Production Release = GO.

---

## Context

Frozen R09 frontend map described ops pages inside the same Vite H5 (`/ops/*`) with desktop IA deferred (`OPEN_DECISION-DESKTOP`). After R10-M3, product direction needs a real Admin control plane **before M4** and before controlled real-model 联调, without claiming the frozen research packaging was wrong historically.

Existing `/api/admin/*` is legacy week-ops + demo helpers behind `ADMIN_PHONES` → `ROLE_ADMIN`. Match Lab is research-only. Neither is Admin V1.0.

---

## Decision

1. **Product clients:** H5 user product + **independent Admin SPA** + **unified Java modular monolith** backend.  
2. **Deferred:** WeChat mini-program / Taro / WeChat login. **Account system unchanged** for end users.  
3. **Models:** Vendor-agnostic. **LongCat-2.5** is the **first 联调 candidate**, not an exclusive production winner.  
4. **Sequence:** **ADMIN-01 after M3 and before M4** (and before paid live product 联调).  
5. **Packaging:** New top-level `admin/` SPA (React + TypeScript + Vite + Ant Design). This is an **incremental product decision** relative to frozen same-Vite `/ops` research notes — it **does not** move the architecture tag or rewrite frozen research history. Future `/ops` H5 stubs may redirect or remain research-facing.  
6. **API namespace:** `/api/v5/admin/*` for Admin V1. Legacy `/api/admin/*` stays legacy week-ops.  
7. **Identity:** Real **admin principals** and RBAC are **separate** from user bearer sessions and from treating `ADMIN_PHONES` / demo login code as production Admin auth. Phone allowlist may bootstrap seed only.

---

## Consequences

- ADMIN design docs live under `plans/v5/admin/`.  
- New Flyway **V33+** for admin tables; V1–V32 untouched.  
- CI gains `admin-frontend-build` and `admin-browser-e2e`.  
- Safety hard bans and Production NO-GO unchanged.  
- Conflict with frozen “same Vite ops” packaging is acknowledged and resolved **forward** by this ADR without editing research blobs.

---

## Alternatives rejected

| Alternative | Why rejected |
| --- | --- |
| Only `/ops` inside `web/` for Admin V1 | Couples operator desktop IA to mobile H5; blocks Ant Design admin density |
| New admin microservice | Violates modular monolith ADR-001; ops cost |
| Reuse Match Lab as Admin | Research-only admit rules; wrong product surface |
| Keep `ADMIN_PHONES` as sole Admin IAM | Insufficient RBAC; demo confusion |

---

## References

- `plans/v5/admin/ADMIN-MASTER-BLUEPRINT.md`  
- `plans/v5/PROJECT-STATUS.md` (product route registered; ADMIN-01 `PENDING_FINAL_AUDIT`, CI `PENDING_PUSH`)  
- `plans/v5/execution/admin-01/` (as-built evidence; no self-ACCEPT)  
- `plans/v5/adr/ADR-001-modular-monolith.md`, `ADR-005-h5-first-client.md`  
- Frozen R09 frontend/ops notes remain historical; not edited
