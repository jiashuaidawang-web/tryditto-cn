# V5 Risk Register

| ID | Risk | Severity | Mitigation | Status |
| --- | --- | --- | --- | --- |
| R01 | Uncommitted research loss | High | Hy4 archive committed on research branch | Mitigated |
| R02 | B03 over-trust of free-text | High | Deterministic map + user confirm only in MVP | Open |
| R03 | E1 over-generation / UNKNOWN loss | Medium | Server validation; E0 fallback; no publish from raw LLM | Open |
| R04 | Dual V3/V5 state machines | Medium | Feature flags; gradual refactor | Open |
| R05 | Erasure executor incomplete | High | Finish before controlled users (M08) | Open |
| R06 | Stale MySQL deploy scripts | Medium | Prefer PG compose; deprecate MySQL path | Open |
| R07 | Compliance / sensitive fields | High | Legal review before open registration | Open |
| R08 | Research scope creep | High | Backlog + Product-First discipline | Mitigated |
| R09 | Mixing prod code into research branch | Medium | Branch policy | Mitigated |
| R10 | Treating REFERENCE_RULE_OVERLAP as accuracy | High | Acceptance matrix separation | Open |
