# V5 Project Status

Volatile facts only. Long-lived constraints: root `AGENTS.md`, `.cursor/rules/`, and locked architecture index [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md).

## Snapshot

| Field | Value |
| --- | --- |
| Architecture | **Ditto V5 Production Architecture V1.0** (`ARCHITECTURE_V1.0_LOCKED`) |
| Architecture SHA | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` |
| Current milestone | **R10-M3** `R10-M3_ACCEPTED_WITH_RECORDED_LIMITATIONS` |
| Current task | Next = Admin V1.0 / ADMIN-01 (await ChatGPT prompt) |
| Last accepted | **R10-M3_ACCEPTED_WITH_RECORDED_LIMITATIONS** |
| Next | Ditto Admin V1.0 Architecture & ADMIN-01 — wait for ChatGPT design prompt. Do not start M4 or LongCat联调. |
| M3 CI | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47034605956 success @ `5cc4ac9` |
| Engineering tip | `88fd4dd858f0bf863bf642be4dcce391e24e5bd7` — eng CI https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47036044666 success |
| Do not | Force-push; move architecture tag; prod match; real model; ADMIN-01 code without prompt |
| Engineering parent (pre-FF) | `1ed34e91c0ed9d0f6f1a8e3d0631ebf783d50491` |
| M3 work branch | `feature/v5-r10-m3-message-ditto` (same tip as eng after FF) |
| Research contract | `research/r08-b-model-validation` @ locked SHA above |
| Production matching | **NO-GO** / `LEGACY_ONLY` |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| `publishesMatch` / `finalRecommendation` / `usableAsTrainingData` | `false` |
| Fake completion % | not used |

## Honesty about M00/M01/M0/M1/M2/M3

- M00/M01: scaffold only.
- M0: control plane + V5 CI rebaseline accepted with recorded limitations (Qdrant IT NOT_RUN).
- M1: purpose-consent authority + H5 `/consents` + V27/V28 + unified CURRENT consumption gate + three-way policy bind. Not V5 matching, not training.
- M2: trusted knowledge lineage, proposal revision binding, snapshot consume check, V31 superseded-snapshot key, isolated backup guard. Not M4 use, not production restore.
- M3: Message Ditto offline closed loop, R0 clarification, message evidence, shared M2 confirm, synthetic budget ledger, exclusive turn execution authority (incl. fail-recovery). Not semantic accuracy, not real provider charges, not Admin, not M4.

## Product route (registered, not implemented here)

- Formal mainline: H5 + Java backend.
- Next program after M3 integrate: Admin V1.0 design + ADMIN-01, then controlled real-model product联调.
- WeChat mini-program / Taro / WeChat login: deferred. Account system unchanged.
- Model vendors replaceable; LongCat-2.5 is first联调 candidate only (OpenAI Chat Completions / Responses — capability TBD).

## Blockers

Production release blocked by acceptance gates. M2 lineage restore and CURRENT consumption after restore are not verified. Qdrant IT still NOT_RUN until vector capability / M4. Real model path remains kill-switch closed.

## Pending owner decisions (unchanged OPEN items)

1. Client remains H5-first (default).
2. Keep LEGACY weekly matcher for demo while V5 builds (default yes).
3. Compliance counsel timing for sensitive fields.
4. Paid/domestic model research budget.
5. Items in architecture OPEN_DECISION list (solver, C2, weights, Java 21, etc.).
6. `OPEN_DECISION-ERASURE-SCOPE` — M1 does not claim full production erasure.

## Next actions

1. Mainline FF integrate complete (`1ed34e9` → `88fd4dd`) with green eng CI `47036044666`.
2. Wait for Admin V1.0 / ADMIN-01 ChatGPT prompt. Do not start M4.
3. Do not resume domestic model family / paid calls without approval.

## Pointers

- Architecture baseline: [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md)
- Acceptance: [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md)
- Risks: [RISK-REGISTER.md](RISK-REGISTER.md)
- M1 acceptance: [execution/r10-m1/R10-M1-INDEPENDENT-ACCEPTANCE.md](execution/r10-m1/R10-M1-INDEPENDENT-ACCEPTANCE.md)
- M2 acceptance: [execution/r10-m2/R10-M2-INDEPENDENT-ACCEPTANCE.md](execution/r10-m2/R10-M2-INDEPENDENT-ACCEPTANCE.md)
- M3 independent acceptance: [execution/r10-m3/R10-M3-INDEPENDENT-ACCEPTANCE.md](execution/r10-m3/R10-M3-INDEPENDENT-ACCEPTANCE.md)
- M3 evidence: [execution/r10-m3/](execution/r10-m3/)
