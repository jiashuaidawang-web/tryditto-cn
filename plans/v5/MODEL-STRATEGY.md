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

## Task routes (config keys)

| Task | Default MVP approach |
| --- | --- |
| `knowledge.extract` | Deterministic map first; LLM candidate only |
| `ditto.chat` | Bounded chat model |
| `relationship.assess` | E0 always; E1-style single call optional |
| `date.suggest` | Optional; human confirm required |
| `feedback.understand` | Proposal only |
| `evidence.review` | Server rules; LLM assist optional |
| `embedding` / `rerank` | Derived index only |

## Research vs production

| Asset | Status |
| --- | --- |
| Claude Sonnet 4.6 E1/E2 | Dev evidence only |
| Hy4 Flash E1/E2 | Dev evidence only; archived |
| Domestic D02–D18 | Backlog — does not block gateway |
| E2/E3/E4 as default path | Not approved |

`publishesMatch` stays false until Decision + Release gates pass.
