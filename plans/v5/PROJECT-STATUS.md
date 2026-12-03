# V5 Project Status

Volatile facts only. Long-lived constraints: root `AGENTS.md`, `.cursor/rules/`, and locked architecture index [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md).

## Snapshot

| Field | Value |
| --- | --- |
| Architecture | **Ditto V5 Production Architecture V1.0** (`ARCHITECTURE_V1.0_LOCKED`) |
| Architecture SHA | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` |
| Current milestone | **R10-M3** `R10-M3_EXECUTION_COMPLETE_PENDING_AUDIT` (audit P1 fixes pending green CI + re-audit) |
| Current task | **R10-M3** audit fixes on `feature/v5-r10-m3-message-ditto` from `1ed34e91c0ed9d0f6f1a8e3d0631ebf783d50491` |
| Last accepted | **R10-M2_ACCEPTED_WITH_RECORDED_LIMITATIONS** |
| Next | Green CI for audit fixes, then ChatGPT re-audit. Do not start R10-M4. Do not self-declare ACCEPTED. |
| M3 CI (pre-audit-fix) | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47023513309 success @ `668e57c` |
| Do not | Merge to engineering mainline; force-push; move architecture tag; prod match; real model |
| Engineering parent | Fast-forward `b31f01f` → `3c7b243`; mainline CI `47000278617` success on that SHA |
| M1 branch | `feature/v5-r10-m1-identity-consent` @ same tip; product tested `ad08c93` |
| Research contract | `research/r08-b-model-validation` @ locked SHA above |
| Production matching | **NO-GO** / `LEGACY_ONLY` |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| `publishesMatch` / `finalRecommendation` / `usableAsTrainingData` | `false` |
| Fake completion % | not used |

## Honesty about M00/M01/M0/M1

- M00/M01: scaffold only.
- M0: control plane + V5 CI rebaseline accepted with recorded limitations (Qdrant IT NOT_RUN).
- M1: purpose-consent authority + H5 `/consents` + V27/V28 + unified CURRENT consumption gate + three-way policy bind. Not V5 matching, not training.
- M2: trusted knowledge lineage, proposal revision binding, snapshot consume check, V31 superseded-snapshot key, isolated backup guard. Not M4 use, not production restore.
- M3: Message Ditto session, R0 clarification, message evidence, shared M2 confirm, synthetic budget ledger. Not semantic accuracy, not real provider charges, not M4.

## Blockers

Production release blocked by acceptance gates. M2 lineage restore and CURRENT consumption after restore are not verified. Qdrant IT still NOT_RUN until vector capability / M4.

## Pending owner decisions (unchanged OPEN items)

1. Client remains H5-first (default).
2. Keep LEGACY weekly matcher for demo while V5 builds (default yes).
3. Compliance counsel timing for sensitive fields.
4. Paid/domestic model research budget.
5. Items in architecture OPEN_DECISION list (solver, C2, weights, Java 21, etc.).
6. `OPEN_DECISION-ERASURE-SCOPE` — M1 does not claim full production erasure.

## Next actions

1. Mainline fast-forward is `3c7b243` with green CI `47000278617`.
2. R10-M3 tip `668e57c` has green CI `47023513309`. Wait for independent audit. Do not merge automatically.
3. Do not resume domestic model family / paid calls without approval.

## Pointers

- Architecture baseline: [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md)
- Acceptance: [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md)
- Risks: [RISK-REGISTER.md](RISK-REGISTER.md)
- M1 evidence: [execution/r10-m1/](execution/r10-m1/)
- M1 acceptance: [execution/r10-m1/R10-M1-INDEPENDENT-ACCEPTANCE.md](execution/r10-m1/R10-M1-INDEPENDENT-ACCEPTANCE.md)
- M2 acceptance: [execution/r10-m2/R10-M2-INDEPENDENT-ACCEPTANCE.md](execution/r10-m2/R10-M2-INDEPENDENT-ACCEPTANCE.md)
- M3 evidence: [execution/r10-m3/](execution/r10-m3/)
- M3 acceptance result: [execution/r10-m3/R10-M3-ACCEPTANCE-RESULT.md](execution/r10-m3/R10-M3-ACCEPTANCE-RESULT.md)
