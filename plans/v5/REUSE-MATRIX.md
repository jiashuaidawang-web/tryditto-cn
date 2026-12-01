# V3/V4/V5 Reuse Matrix

| Module | Classification | Evidence / note |
| --- | --- | --- |
| `MatchingSolver`, `Scorer`, `BlossomMatcher`, `WeekRunner` | REUSE_AS_IS | AGENTS.md frozen; V5 wraps, does not edit |
| Auth / Account / Onboarding / Profile / Photo / Place / Block | REUSE_AS_IS | Solid IT coverage; SMS carrier NOT_READY |
| `MatchMachine` / week tables | REFACTOR | Evolve toward R06 dual machines behind flags |
| `LlmGateway` / OpenAI-compat | REFACTOR → Gateway | Facade in `cn.aiditto.gateway` |
| V3 recall / Qdrant sync | REFACTOR | Not wired into WeekRunner today |
| V3 taste learning | REFACTOR / isolate | Must not silently write V5 claims |
| V4 engines / Match Lab / shadow | RESEARCH_ONLY | Patterns + tests only |
| Relationship profile processing | NOT_READY | Off in prod YAML |
| Account erasure external DONE | NOT_READY | Required before scale |
| Message Ditto | NEW | UI label only today |
| Claim / Evidence / Snapshot / Assessment | NEW | Core V5 |
| LangChain4j / langgraph4j BOM | DEPRECATED unused | Do not activate casually |
| MySQL compose + mysqldump deploy | DEPRECATED | PG is live path |

Migration cost: low for shell reuse; medium for knowledge + consent UX; high if rewriting frozen solver (forbidden).
