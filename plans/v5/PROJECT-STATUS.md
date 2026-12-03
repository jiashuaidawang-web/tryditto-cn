# V5 Project Status

Volatile facts only. Long-lived constraints: root `AGENTS.md`, `.cursor/rules/`, and locked architecture index [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md).

## Snapshot

| Field | Value |
| --- | --- |
| Architecture | **Ditto V5 Production Architecture V1.0** (`ARCHITECTURE_V1.0_LOCKED`) |
| Architecture SHA | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` |
| Current milestone | **ADMIN-01** (Admin V1.0 control-plane foundation) after R10-M3 |
| Current task | **ADMIN-01** — `ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT` (pending push + independent audit) |
| Last accepted | **R10-M3_ACCEPTED_WITH_RECORDED_LIMITATIONS** |
| Next | Independent Admin audit after commit/push + green CI; then controlled real-model path only if LongCat prereqs cleared. **Do not start M4.** |
| ADMIN-01 branch | `feature/v5-admin-01-control-plane` |
| ADMIN-01 starting SHA | `783c91928c0db6f2791f6b1681b90cc732d5c282` |
| Engineering tip |  |
| ADMIN-01 CI in_progress | `PENDING_PUSH` — no Actions run URL yet |
| M3 CI in_progress | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47034605956 success @ `5cc4ac9` |
| Do not | Force-push; move architecture tag; prod match; real model; self-ACCEPT Admin; claim Production GO |
| Engineering parent (pre-FF) | `1ed34e91c0ed9d0f6f1a8e3d0631ebf783d50491` |
| Research contract | `research/r08-b-model-validation` @ locked SHA above |
| Production matching | **NO-GO** / `LEGACY_ONLY` |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| `publishesMatch` / `finalRecommendation` / `usableAsTrainingData` | `false` |
| Fake completion % | not used |

## Honesty about M00/M01/M0/M1/M2/M3/ADMIN-01

- M00/M01: scaffold only.
- M0: control plane + V5 CI in_progress rebaseline accepted with recorded limitations (Qdrant IT NOT_RUN).
- M1: purpose-consent authority + H5 `/consents` + V27/V28 + unified CURRENT consumption gate + three-way policy bind. Not V5 matching, not training.
- M2: trusted knowledge lineage, proposal revision binding, snapshot consume check, V31 superseded-snapshot key, isolated backup guard. Not M4 use, not production restore.
- M3: Message Ditto offline closed loop, R0 clarification, message evidence, shared M2 confirm, synthetic budget ledger, exclusive turn execution authority (incl. fail-recovery). Not semantic accuracy, not real provider charges, not Admin, not M4.
- ADMIN-01: independent `admin/` SPA + `/api/v5/admin/*` + Flyway V33–V35 + RBAC/audit + RuntimeConfigResolver → DittoConversationFlow + BudgetLedger reuse. **Not** ACCEPTED yet; CI in_progress `PENDING_PUSH`; no MFA/SSO; connect-test offline; no real LongCat; LongCat 联调 prerequisites remain; Production NO-GO.

## Product route (ADR-006)

- Formal mainline: H5 + Java backend + **independent Admin SPA**.
- ADMIN-01 implements control-plane foundation **before M4** and before paid live product 联调.
- WeChat mini-program / Taro / WeChat login: deferred. Account system unchanged for end users.
- Model vendors replaceable; LongCat-2.5 is first联调 candidate only (registry seeded; live path closed).

## Blockers

Production release blocked by acceptance gates. ADMIN-01 awaits push, green CI, and independent audit. M2 lineage restore and CURRENT consumption after restore are not verified. Qdrant IT still NOT_RUN until vector capability / M4. Real model path remains kill-switch closed. LongCat live prerequisites (~10) remain open.

## Pending owner decisions (unchanged OPEN items)

1. Client remains H5-first (default).
2. Keep LEGACY weekly matcher for demo while V5 builds (default yes).
3. Compliance counsel timing for sensitive fields.
4. Paid/domestic model research budget.
5. Items in architecture OPEN_DECISION list (solver, C2, weights, Java 21, etc.).
6. `OPEN_DECISION-ERASURE-SCOPE` — M1 does not claim full production erasure.

## Next actions

1. Commit ADMIN-01 implementation + evidence; tip SHA → fill TBD fields.
2. Push `feature/v5-admin-01-control-plane`; record green `v5-ci` (incl. `admin-frontend-build`, `admin-browser-e2e`, `AdminControlPlaneIT`).
3. Independent audit → ACCEPTED* or reject. Do not self-ACCEPT.
4. Do not start M4 or paid LongCat联调 until prerequisites cleared.

## Pointers

- Architecture baseline: [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md)
- ADR-006: [adr/ADR-006-independent-admin-and-product-route.md](adr/ADR-006-independent-admin-and-product-route.md)
- Admin design: [admin/](admin/)
- ADMIN-01 evidence: [execution/admin-01/](execution/admin-01/)
- Acceptance: [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md)
- Risks: [RISK-REGISTER.md](RISK-REGISTER.md)
- M3 independent acceptance: [execution/r10-m3/R10-M3-INDEPENDENT-ACCEPTANCE.md](execution/r10-m3/R10-M3-INDEPENDENT-ACCEPTANCE.md)
