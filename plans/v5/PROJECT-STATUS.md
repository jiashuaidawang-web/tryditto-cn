# V5 Project Status

Volatile facts only. Long-lived constraints: root `AGENTS.md`, `.cursor/rules/`, and locked architecture index [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md).

## Snapshot

| Field | Value |
| --- | --- |
| Architecture | **Ditto V5 Production Architecture V1.0** (`ARCHITECTURE_V1.0_LOCKED`) |
| Architecture SHA | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` |
| Current milestone | **R10-M1** accepted → next **R10-M2** (not started) |
| Current task | **R10-M1_ACCEPTED_WITH_RECORDED_LIMITATIONS** (CI `46872083876` @ `ad08c93`) |
| Last accepted | **R10-M1_ACCEPTED_WITH_RECORDED_LIMITATIONS** |
| Next | **R10-M2** Onboarding → Trusted User Knowledge — wait for ChatGPT prompt |
| Do not | Blind continue old **M02**; force-push; move architecture tag; prod match |
| Engineering parent | `feature/v5-engineering` @ `f4fee53` (FF from M1; eng CI `46873307267` success) |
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
- M1: purpose-consent authority + H5 `/consents` + V27/V28 + unified CURRENT consumption gate + three-way policy bind. Not V5 matching, not training, not M2 knowledge loop.

## Blockers

Production release blocked by acceptance gates. M2 awaits formal prompt. Qdrant IT still NOT_RUN until vector capability / M4.

## Pending owner decisions (unchanged OPEN items)

1. Client remains H5-first (default).
2. Keep LEGACY weekly matcher for demo while V5 builds (default yes).
3. Compliance counsel timing for sensitive fields.
4. Paid/domestic model research budget.
5. Items in architecture OPEN_DECISION list (solver, C2, weights, Java 21, etc.).
6. `OPEN_DECISION-ERASURE-SCOPE` — M1 does not claim full production erasure.

## Next actions

1. Eng mainline FF merge + green eng CI (this delivery).
2. Await ChatGPT R10-M2 prompt.
3. Do not resume domestic model family / paid calls without approval.

## Pointers

- Architecture baseline: [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md)
- Acceptance: [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md)
- Risks: [RISK-REGISTER.md](RISK-REGISTER.md)
- M1 evidence: [execution/r10-m1/](execution/r10-m1/)
- Independent acceptance: [execution/r10-m1/R10-M1-INDEPENDENT-ACCEPTANCE.md](execution/r10-m1/R10-M1-INDEPENDENT-ACCEPTANCE.md)
