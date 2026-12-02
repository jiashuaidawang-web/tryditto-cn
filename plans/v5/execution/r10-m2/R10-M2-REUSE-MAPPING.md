# R10-M2 REUSE / ADAPT / NEW

Starting SHA: `b31f01fd51b161852926e80b52524746b42e3588` (`feature/v5-engineering`).

| Asset | Decision | Notes |
| --- | --- | --- |
| `/api/onboarding/*`, `OnboardingService`, `AnswerStore`, `QuestionCatalog` | REUSE | Keep HTTP + validation; hook knowledge ingest after authoritative write |
| H5 onboarding pages / flow | REUSE | No questionnaire redesign |
| Age / `UNDER_AGE` | REUSE | Unchanged eligibility |
| `/api/profile` + V2 profile projection | REUSE | Parallel display asset; **not** USER_CONFIRMED authority |
| V14 `relationship_profile_version` / ProfileExtraction / ProfileLearning | REUSE (boundary) | Must **not** promote model drafts to V5 trusted knowledge |
| V26 `v5_evidence` / `v5_claim` / `v5_knowledge_snapshot` | ADAPT | V29 ALTER + indexes; consumers filled in M2 |
| `KnowledgeTrust` | REUSE | Rules not lowered |
| M1 `PurposeConsentService.authorize*` | REUSE | Sole CURRENT consumption gate for snapshots |
| `UserLock`, idempotency patterns | REUSE | Same concurrency / 409 digest conflict style as M1 |
| Questionnaire → Claim map | NEW | `OnboardingClaimMapping` deterministic structured only |
| `OnboardingConfirmFlow` / `ConfirmProposalFlow` | NEW | App services |
| `v5_knowledge_proposal` / confirmation / revision head / idempotency | NEW | V29 |
| `/api/v5/me/knowledge/*` | NEW | R09 API contract |
| H5 `/knowledge` | NEW | Knowledge center + proposal confirm/reject |
| MATCH week runner / Scorer / Blossom | FROZEN | Untouched; `publishesMatch=false` |

## Forbidden promotions

- V14 `is_current` ≠ user confirmation  
- Structured LLM / ProfileLearning proposal ≠ V5 KnowledgeProposal authority  
- Frontend-constructed Claim body ≠ server confirmation  
