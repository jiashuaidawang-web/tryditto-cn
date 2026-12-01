# V5 Task Dependencies

Statuses: TODO | READY | DOING | REVIEW | DONE | BLOCKED | DEFERRED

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

## Later (stage-level)

M02 knowledge loop → M03 assess → M04 offer → M05 date → M06 learn → M07 integrate → M08 pilot → M09 enhance.
