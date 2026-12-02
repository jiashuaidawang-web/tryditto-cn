# V5 Model Strategy

## Principle

Models are replaceable. Task routing is config-driven. The 24-pair E1/E2 development set does **not** choose all production models.

## Gateway

Extend `cn.aiditto.ai.LlmGateway` via `cn.aiditto.gateway.ModelGateway`:

- model registry + purpose allowlist
- token budget, timeout, concurrency, circuit break
- audit / cost / prompt+model version IDs
- kill switch for paid calls (default deny without approval)
- mock mode for local/CI

Config today: `aiditto.model-gateway.paid-calls-enabled` defaults **false** (`application.yml` / `application-prod.yml`). Missing config must not enable paid paths.

## Task routes (config keys)

| Task | Default MVP approach |
| --- | --- |
| `knowledge.extract` | Deterministic map first; LLM candidate only |
| `ditto.chat` | Bounded chat model |
| `relationship.assess` | E0 always; E1-style single call optional |
| `date.suggest` | Optional; human confirm required |
| `feedback.understand` | Proposal only |
| `evidence.review` | Server rules; LLM assist optional (E3/E4 off by default) |
| `embedding` / `rerank` | Derived index only |

## Logical task budget ledger (R09-05) — design only in M0

Required fields before any paid spend:

| Field | Purpose |
| --- | --- |
| `logicalTaskId` | Cumulative budget key (not reset by new `runId`) |
| `runId` | Attempt / execution id |
| `routeKey` | Task route |
| `promptVersion` / `modelVersion` / `provider` | Reproducibility |
| `reservedBudget` | Pre-call reservation |
| `actualInputTokens` / `actualOutputTokens` | Usage |
| `cost` | Money; **UNKNOWN** if no price |
| `resultCode` / `attemptCount` / `traceId` | Audit |
| idempotency key | Deduplicate attempts |

Rules:

- All attempts audited; failures still booked against logical task.
- No ledger / unsafe ledger ⇒ paid calls stay closed.
- Do not log raw user free text, full prompts, or secrets into ordinary logs.
- M0 syncs design only — **no ledger business code this round**.
- Implement and accept before first real model spend.

## Research vs production

| Asset | Status |
| --- | --- |
| Claude Sonnet 4.6 E1/E2 | Dev evidence only |
| Hy4 Flash E1/E2 | Dev evidence only; archived |
| Domestic D02–D18 | Backlog — does not block gateway |
| E2/E3/E4 as default path | Not approved |

`publishesMatch` stays false until Decision + Release gates pass. Research/synth corpora are not real training data.
