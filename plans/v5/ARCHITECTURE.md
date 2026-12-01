# V5 Architecture

## Style

Modular monolith in `api/aiditto-domain` + `api/aiditto-app`, H5 in `web/`. Prefer packages over microservices until scale forces a split.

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
- PostgreSQL is authority; Qdrant is rebuildable derived index.
- Integration default remains `LEGACY_ONLY`. Future `V5_INTEGRATION_TEST` / `V5_SHADOW_TEST` must mirror V4 env/DB isolation. No `V5_PILOT` until M08.

## Four engines

1. **User Intelligence** — evidence → map/candidate → verify → confirm → snapshot  
2. **Relationship Intelligence** — eligibility ≠ semantics; C1/C3; A→B/B→A independent  
3. **Decision Intelligence** — strategy → utility interval → general-graph match → offer  
4. **Learning Intelligence** — real events → proposals → user confirm → CAS  

## Agent policy

Default: workflows + state machines + tools. Logical User Agent is persistent state, not a resident LLM process. Do not invent overlapping Agent classes.

## ADRs

- [adr/ADR-001-modular-monolith.md](adr/ADR-001-modular-monolith.md)
- [adr/ADR-002-no-default-multi-agent.md](adr/ADR-002-no-default-multi-agent.md)
- [adr/ADR-003-model-gateway.md](adr/ADR-003-model-gateway.md)
- [adr/ADR-004-pg-authority-vector-derived.md](adr/ADR-004-pg-authority-vector-derived.md)
- [adr/ADR-005-h5-first-client.md](adr/ADR-005-h5-first-client.md)
