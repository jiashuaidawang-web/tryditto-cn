# V5 Task Dependencies

Statuses: TODO | READY | DOING | REVIEW | DONE | BLOCKED | DEFERRED

## Current focus

| taskId | title | status | dependencies |
| --- | --- | --- | --- |
| V5-R10-M0 | Architecture sync & safety rebaseline | DONE | Architecture V1.0 lock; accepted with recorded limitations |
| V5-R10-M1 | Identity / eligibility / purpose consent | DONE (ACCEPTED_WITH_RECORDED_LIMITATIONS) | CI `46872083876` @ `ad08c93`; eng FF integrate |
| V5-R10-M2 | Onboarding → Trusted User Knowledge | DONE (ACCEPTED_WITH_RECORDED_LIMITATIONS) | CI `46998593274` @ `a9b7876`; lineage restore after backup still open |
| V5-R10-M3 | Message Ditto — bounded agent runtime | DONE (ACCEPTED_WITH_RECORDED_LIMITATIONS) | CI `47034605956` @ `5cc4ac9`; offline only; live model / Admin / M4 open |
| V5-ADMIN-01 | Admin V1.0 foundation | DOING/REVIEW — `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT` (FINAL delta unpushed; runId `TBD`; testedCommit `TBD`; not ACCEPTED) | After M3 eng integrate; before M4 / real-model product联调; branch `feature/v5-admin-01-control-plane`; engineering mainline `783c919` not merged |
| V5-R10-M4 | Discovery / recall | TODO (do not start) | Depends on Admin V1.0 audit path + authorized model contract; Qdrant isolation still NOT_RUN |

## M00

| taskId | title | status | dependencies |
| --- | --- | --- | --- |
| V5-M00-T001 | Stop domestic run & document | DONE | — |
| V5-M00-T002 | Commit Hy4 Flash archive | DONE | T001 |
| V5-M00-T003 | Create plans/v5 | DONE | T002 |
| V5-M00-T004 | Cursor rules | DONE | T003 |
| V5-M00-T005 | Branch policy + cut engineering | DONE | T002 |

## M01

| taskId | title | status | dependencies |
| --- | --- | --- | --- |
| V5-M01-T001 | V5 package skeleton + integration stubs | DONE | M00 |
| V5-M01-T002 | Model Gateway facade over LlmGateway | DONE | T001 |
| V5-M01-T003 | Consent UX + API client | DONE | T001 |
| V5-M01-T004 | Flyway draft evidence/claim/snapshot | DONE | T001 |

## Later (R10 stage-level)

R10-M2 knowledge loop (maps old M02) → M3 Message Ditto → M4 discovery → M5 assess → M6 solve → M7 invite → M8 date → M9 personal learn → M10 global dataset governance → M11+ eval/pilot/ops.

**Do not** treat old M02 as the default next task after M01 (R09-50).
