# V5 Architecture

Canonical contract: [ARCHITECTURE-BASELINE.md](ARCHITECTURE-BASELINE.md) → locked research V1.0 @ `98dea7a` / `ditto-v5-architecture-v1.0`.

## Style

Modular monolith in `api/aiditto-domain` + `api/aiditto-app`, H5 in `web/`. Prefer packages over microservices until scale forces a split. Workers on demand. PostgreSQL authority; Qdrant derived.

## Four engines (locked)

1. **User Intelligence** — Persona / Taste / Boundary / Intent / Voice / Memory  
2. **Relationship Intelligence** — Similarity / Complementarity / Preference Satisfaction / Compatibility / Shared Possibility  
3. **Decision Intelligence** — L0–L6 funnel → constrained global match; empty match OK; hard boundaries  
4. **Learning Intelligence** — personal + global flywheels; day-1 training-data accrual under purpose-specific consent  

Logical User Agent = persistent state, not a resident LLM.

## Module packages (target)

| Package | Responsibility |
| --- | --- |
| `cn.aiditto.knowledge` / `domain.knowledge` | Evidence, Claim, Snapshot, proposals |
| `cn.aiditto.conversation` | Message Ditto |
| `cn.aiditto.relationship` (V5 path) | Discovery + assessment artifacts |
| `cn.aiditto.decision` | Strategy gates, solve jobs, offers |
| `cn.aiditto.dating` | DatePlan machine |
| `cn.aiditto.learning` | Feedback → proposals |
| `cn.aiditto.gateway` | Model Gateway facade over `LlmGateway` |
| `cn.aiditto.consent` / `safety` | Consent, block, fail-closed |
| existing `match` / `auth` / `onboarding` | Reused shell |

## Runtime principles

- Sync HTTP for user actions; async jobs for discovery/assess/solve/embedding rebuild.
- LLM calls never publish a match inside the same unchecked transaction.
- Integration default remains `LEGACY_ONLY`. Future `V5_INTEGRATION_TEST` / `V5_SHADOW_TEST` must mirror V4 env/DB isolation. No `V5_PILOT` / production V5 matching.
- Unified Model Gateway; paid kill switch default off; logical-task budget (design in MODEL-STRATEGY; implement before first paid spend).
- Third-party Agent/Workflow frameworks remain pluggable; LangChain4j/LangGraph4j not required this round.

## Intelligent engineering rules

Model cannot: authorize for user; confirm for user; write trusted knowledge; publish match; override hard boundaries; change production strategy; bypass budget; reset logical-task budget via new `runId`. Evidence summary ≠ trusted source. UNKNOWN ≠ 0/50. Vector index ≠ knowledge authority. Match / personal learning / global training consents are independent. Research/synth data cannot enter real training corpora. Domain logic stays decoupled from Agent frameworks.

## ADRs

- [adr/ADR-001-modular-monolith.md](adr/ADR-001-modular-monolith.md)
- [adr/ADR-002-no-default-multi-agent.md](adr/ADR-002-no-default-multi-agent.md)
- [adr/ADR-003-model-gateway.md](adr/ADR-003-model-gateway.md)
- [adr/ADR-004-pg-authority-vector-derived.md](adr/ADR-004-pg-authority-vector-derived.md)
- [adr/ADR-005-h5-first-client.md](adr/ADR-005-h5-first-client.md)

Major changes to engines, authority, training purpose, safety gates, match publish rules, runtime, Java/Boot major, core matching, new formal providers, or prod topology → new ADR + approval. Routine module detail does not re-open full architecture review.
