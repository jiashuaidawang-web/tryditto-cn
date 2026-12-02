# V5 Project Status

Volatile facts only. Long-lived constraints: root `AGENTS.md`, `.cursor/rules/`, and locked architecture index [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md).

## Snapshot

| Field | Value |
| --- | --- |
| Architecture | **Ditto V5 Production Architecture V1.0** (`ARCHITECTURE_V1.0_LOCKED`) |
| Architecture SHA | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` |
| Current milestone | **R10-M0** Architecture Sync & Safety Rebaseline |
| Current task | **R10-M0_ACCEPTED_WITH_RECORDED_LIMITATIONS** (CI `46845079048` @ `38a6b7e`); next candidate **R10-M1** (needs separate start permit) |
| Last completed control-plane milestones | M00 control plane; M01 foundation **scaffold** (consumers empty) |
| Next milestone candidate | **R10-M1** Identity / Eligibility / Purpose Consent — **blocked** until M0 audit + start permit |
| Do not | Blind continue old **M02** as default next task (maps to R10-M2 later) |
| Engineering parent | `feature/v5-engineering` @ `5e2f0e23a01995908a1ee68d0f6decdfde72410b` |
| This branch | `feature/v5-r10-m0-rebaseline` |
| Research contract | `research/r08-b-model-validation` @ locked SHA above |
| Production matching | **NO-GO** / `LEGACY_ONLY` |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| `publishesMatch` / `finalRecommendation` / `usableAsTrainingData` | `false` |
| Fake completion % | not used |

## Honesty about M00/M01

- M00: plans/rules/branch policy delivered.
- M01: ModelGateway facade, matching-consent H5, KnowledgeTrust stub, Flyway V26 knowledge draft with **empty consumers**.
- M01 ≠ trusted knowledge loop, Message Ditto chat, V5 matching path, or global learning online.

## Blockers

Production release blocked by acceptance gates. R10-M1 blocked on M0 independent audit.

## Pending owner decisions (unchanged OPEN items)

1. Client remains H5-first (default).
2. Keep LEGACY weekly matcher for demo while V5 builds (default yes).
3. Compliance counsel timing for sensitive fields.
4. Paid/domestic model research budget.
5. Items in architecture OPEN_DECISION list (solver, C2, weights, Java 21, etc.).

## Next actions

1. Complete R10-M0 exits A+B evidence under `plans/v5/execution/r10-m0/`.
2. Await ChatGPT independent audit of M0.
3. Only after start permit: R10-M1.
4. Do not resume domestic model family / paid calls without approval.

## Pointers

- Architecture baseline: [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md)
- Acceptance: [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md)
- Risks: [RISK-REGISTER.md](RISK-REGISTER.md)
- Research backlog: [RESEARCH-BACKLOG.md](RESEARCH-BACKLOG.md)
