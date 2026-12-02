# V5 Project Status

Volatile facts only. Long-lived constraints: root `AGENTS.md`, `.cursor/rules/`, and locked architecture index [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md).

## Snapshot

| Field | Value |
| --- | --- |
| Architecture | **Ditto V5 Production Architecture V1.0** (`ARCHITECTURE_V1.0_LOCKED`) |
| Architecture SHA | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` |
| Current milestone | **R10-M1** Identity, Eligibility & Purpose-specific Consent |
| Current task | **R10-M1_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT** (FINAL hardening after `R10-M1_CHANGES_REQUIRED`; await ChatGPT final audit) |
| Last accepted | **R10-M0_ACCEPTED_WITH_RECORDED_LIMITATIONS** (CI `46845819494` @ `26f3a2f`) |
| Next after M1 audit | **R10-M2** Onboarding → Trusted User Knowledge (do not start in this branch) |
| Do not | Blind continue old **M02**; auto-merge eng; self-ACCEPT M1; prod match |
| Engineering parent | `feature/v5-engineering` @ `26f3a2f535a2d638a81498a9f9168086f12533fe` |
| This branch | `feature/v5-r10-m1-identity-consent` |
| Research contract | `research/r08-b-model-validation` @ locked SHA above |
| Production matching | **NO-GO** / `LEGACY_ONLY` |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| `publishesMatch` / `finalRecommendation` / `usableAsTrainingData` | `false` |
| Fake completion % | not used |

## Honesty about M00/M01/M0/M1

- M00/M01: scaffold only.
- M0: control plane + V5 CI rebaseline accepted with recorded limitations (Qdrant IT NOT_RUN).
- M1: purpose consent authority + H5 `/consents` + V27/V28 + scoped consumption / receipt binding (FINAL). Not V5 matching, not training, not M2 knowledge loop.

## Blockers

Production release blocked by acceptance gates. M1 acceptance awaits ChatGPT independent source/CI audit after green V5 CI.

## Pending owner decisions (unchanged OPEN items)

1. Client remains H5-first (default).
2. Keep LEGACY weekly matcher for demo while V5 builds (default yes).
3. Compliance counsel timing for sensitive fields.
4. Paid/domestic model research budget.
5. Items in architecture OPEN_DECISION list (solver, C2, weights, Java 21, etc.).
6. `OPEN_DECISION-ERASURE-SCOPE` — M1 does not claim full production erasure.

## Next actions

1. Green V5 CI on M1 branch; record runId/testedCommit under `plans/v5/execution/r10-m1/`.
2. Await ChatGPT independent audit of M1.
3. Only after accept + permit: R10-M2.
4. Do not resume domestic model family / paid calls without approval.

## Pointers

- Architecture baseline: [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md)
- Acceptance: [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md)
- Risks: [RISK-REGISTER.md](RISK-REGISTER.md)
- M1 evidence: [execution/r10-m1/](execution/r10-m1/)
