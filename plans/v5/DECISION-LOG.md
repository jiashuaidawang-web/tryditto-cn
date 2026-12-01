# V5 Decision Log

Format: ID, date, decision, rationale, status.

| ID | Date | Decision | Rationale | Status |
| --- | --- | --- | --- | --- |
| V5-D001 | 2026-12-01 | Product First + Research Driven + Engineering Parallel | Research expansion was blocking delivery | Accepted |
| V5-D002 | 2026-12-01 | Pause domestic E1/E2 family after Hy4 Flash archive | Enough for engineering defaults; backlog remainder | Accepted |
| V5-D003 | 2026-12-01 | Engineering base = `master_agent_v4` → `feature/v5-engineering` | Richest product+V4 pattern baseline | Accepted |
| V5-D004 | 2026-12-01 | Modular monolith; no default multi-Agent | Team capacity + evidence | Accepted |
| V5-D005 | 2026-12-01 | Extend `LlmGateway` rather than adopt LangChain4j now | Unused BOM; working client exists | Accepted |
| V5-D006 | 2026-12-01 | H5-first client | Existing Vite/React product | Accepted (default) |
| V5-D007 | 2026-12-01 | C2 off by default; E1-style assess default deep path | C2/E2 lacked stable gain on dev set | Accepted pending holdout |
| V5-D008 | 2026-12-01 | Keep `LEGACY_ONLY` production path while V5 builds | Safety; AGENTS.md | Accepted |

Research design decisions D001–D019 remain in `research/product-first/DECISIONS.md` on research branches and are not a production freeze.
