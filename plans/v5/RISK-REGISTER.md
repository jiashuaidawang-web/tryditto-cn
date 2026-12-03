# V5 Risk Register

Architecture V1.0 lock does **not** mark these CLOSED. Unique R09 mapping also lives in [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md).

## Legacy control-plane risks

| ID | Risk | Severity | Mitigation | Status |
| --- | --- | --- | --- | --- |
| R01 | Uncommitted research loss | High | Hy4 archive committed on research branch | Mitigated |
| R02 | B03 over-trust of free-text | High | Deterministic map + user confirm only in MVP | Open |
| R03 | E1 over-generation / UNKNOWN loss | Medium | Server validation; E0 fallback; no publish from raw LLM | Open |
| R04 | Dual V3/V5 state machines | Medium | Feature flags; gradual refactor | Open |
| R05 | Erasure executor incomplete | High | Finish before controlled users | Open |
| R06 | Stale MySQL deploy scripts | Medium | Prefer PG compose; deprecate MySQL path | Open |
| R07 | Compliance / sensitive fields | High | Legal review before open registration | Open |
| R08 | Research scope creep | High | Backlog + Product-First discipline | Mitigated |
| R09 | Mixing prod code into research branch | Medium | Branch policy | Mitigated |
| R10 | Treating REFERENCE_RULE_OVERLAP as accuracy | High | Acceptance matrix separation | Open |

## R09 engineering risks (01–50) — status OPEN unless noted

| ID | Title | Severity | Milestone | Status |
| --- | --- | --- | --- | --- |
| R09-01 | Independent semantic gold | Critical | M11 | OPEN / UNRESOLVED |
| R09-02 | Evidence + consent snapshot | High | M2/M6 | OPEN |
| R09-03 | Multi-scope features | High | M4 | OPEN |
| R09-04 | E3/E4 default chain | High | M4 | OPEN |
| R09-05 | Model budget ledger | High | M0 design / M3+ | PARTIAL (M3 synthetic ledger + fail-recovery authority; real money / vendor invoice open) |
| R09-06 | UNKNOWN utility | High | M5 | OPEN |
| R09-07 | Large-graph completeness | High | M6 | OPEN |
| R09-08 | Terminable solve | High | M6 | OPEN |
| R09-09 | Multi-purpose capacity | Medium | M6 | OPEN |
| R09-10 | Full candidate history | High | M6 | OPEN |
| R09-11 | Delivery bind | High | M7 | OPEN |
| R09-12 | Events after commit | High | M7 | OPEN |
| R09-13 | Transaction boundaries | High | M7 | OPEN |
| R09-14 | Idempotency | High | M1+ | PARTIAL (M1 consent writers + replay contract; later NEW APIs open) |
| R09-15 | Purpose-specific consent | Critical | M1 | PARTIAL (M1 CURRENT gate + three-way bind accepted; M10 bilateral consume open) |
| R09-16 | Stale confirmation | High | M2 | PARTIAL (M2 head CAS + target revision bind; publish still open) |
| R09-17 | Proposal binding | High | M2 | PARTIAL (digest v4 binds source and target revisions) |
| R09-18 | Per-candidate features | High | M4/M5 | OPEN |
| R09-19 | Unknown labels | High | M5/M10 | OPEN |
| R09-20 | True replay | High | M10 | OPEN |
| R09-21 | Withdraw / delete | High | M1/M10 | OPEN |
| R09-22 | Registry digest | Medium | M2/M10 | OPEN |
| R09-23 | Learning event linkage | High | M9/M10 | OPEN |
| R09-24 | Consume-time consent | High | M2+/M10 | PARTIAL (M2 consume re-checks MATCH receipt, policy, and version; M4 must authorize again; M10 open) |
| R09-25 | Leak metrics computed | Medium | M10 | OPEN |
| R09-26…37 | B06-02 A–L training governance | High | M10 | OPEN |
| R09-38 | Reuse / freeze matchers | High | All | OPEN (M0 digests clean) |
| R09-39 | DB authority | High | All | OPEN |
| R09-40 | Real/paid models | Critical | M0+ | OPEN (kill switch verified) |
| R09-41 | Performance | Medium | M6 | OPEN |
| R09-42 | Privacy | High | M1+ | OPEN |
| R09-43 | Ops | Medium | M7+ | PARTIAL (isolated dump/restore + env guard; lineage and CURRENT consume after restore NOT_RUN; prod retention open) |
| R09-44 | Flyway V26 collision | Critical | M0 | OPEN — design + isolated blank migrate/validate PASS in CI; **production history NOT_VERIFIED** |
| R09-45 | CI missing v5 branches | High | M0 | Mitigated — `v5-ci.yml` green on work branch; integrate to eng mainline this acceptance |
| R09-QDRANT | V4QdrantIsolationIT not executed on V5 | High | ≤M4 | OPEN / NOT_RUN — prior 429 evidence retained; mandatory before first vector use |
| R09-46 | Message Ditto = alerts today | High | M3 | PARTIAL (offline `/ditto` accepted; live provider closed) |
| R09-47 | demo-mode / SMS | High | M1/prod | OPEN |
| R09-48 | Flywheel S vs DMM S | Medium | docs+impl | OPEN |
| R09-49 | Learning data through M2–M9 | High | M2–M10 | OPEN (requirement synced) |
| R09-50 | Blind continue old M02 | High | M0 | Mitigated in plans (current=ADMIN-01 pending final audit; next≠old M02; M4 not started) |
| ADMIN-01-CI | FINAL control-plane delta not green in CI | High | ADMIN-01 | Open — prior success `47055267355` @ `8c32ca1` does not cover V36, P0/P1, or `AdminControlPlaneFinalIT`. This delta `PENDING_PUSH`; runId `TBD`; testedCommit `TBD` |
| ADMIN-01-AUTH | Admin auth without MFA/SSO | Medium | ADMIN-01+ | Open — password + `REQUIRES_NEW` lockout only; lockout tests exist and are not CI-proven; demo code ≠ Admin login |
| ADMIN-01-LIVE | Treating Admin registry / offline connect-test / prompt publish as LongCat GO | Critical | ADMIN-01 / 联调 | Open — LongCat ~10 live prereqs remain; paid kill switch closed; `LIVE` banned; Semantic Accuracy UNRESOLVED; Production NO-GO |
| ADMIN-01-SCOPE | Function permission treated as global data access | High | ADMIN-01 | Open until CI — code has `GLOBAL_READ` / `SUBJECT_SET` / `NONE`; `users.read` does not imply all rows. Not accepted |

Full design prose: research matrix @ `98dea7a`.
