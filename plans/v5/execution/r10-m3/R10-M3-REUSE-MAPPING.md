# R10-M3 reuse

| Existing piece | Decision | Why |
| --- | --- | --- |
| `PurposeConsentService.authorizeCurrentConsumption` | REUSE | Only CURRENT consumption. `allows`, `statusAllows`, `checkConsumable`, `HISTORICAL`, and `RECEIPT_INTEGRITY` are not grants. |
| `ConfirmProposalFlow`, `KnowledgeRevisionService`, `TrustedSnapshotService`, `KnowledgeStore` | REUSE | Message Ditto creates an unconfirmed proposal. Confirmation and revision stay on the M2 path. No second knowledge table. |
| `KnowledgeAuthorityVerifier` onboarding source | ADAPT | `ONBOARDING_ANSWER` stays. `DittoMessageEvidenceSource` is added. Unknown source types fail closed. |
| `KnowledgeDigests` v4 | REUSE | `v5-proposal-digest-4` bytes stay. v5 adds `v5-proposal-digest-5` for per-evidence revisions. |
| `ModelGateway` / `LlmGateway` / `ModelTask.DITTO_CHAT` | ADAPT | The route name already existed. Message Ditto does not call it on the product path. A probe exists only behind an explicit test flag, paid calls, and non-live mode. Legacy V4 calls are unchanged. |
| `llm_call_log` | NOT THE LEDGER | V6 call log is not `LogicalTaskBudget` / `BudgetReservation` / `ModelInvocation` / `CostLedger`. Those are new in V32. |
| Voice page and old message reminders | NOT A SESSION | `/voice` stays. `/ditto` is the conversation. |
| `UserLock`, short transactions | REUSE | The lock is not held across the stub checkpoint. |

New: session, message, turn, idempotency, skip, tool audit, budget account, reservation, invocation, cost ledger, clarification catalog, prompt registry, output contract, tool allowlist, quarantine hints, R0 flow, H5 `/ditto`.
