# V5 Acceptance Matrix

Never conflate these gates. Architecture V1.0 lock does **not** close engineering risks.

| Gate | What it proves | What it does not prove |
| --- | --- | --- |
| Engineering Acceptance | Unit/domain/IT/e2e/state/privacy tests green | Model quality or user outcomes |
| Model Intelligence Acceptance | Prompt regression + eval vs declared reference | Product effectiveness; production safety alone |
| Product Effectiveness Acceptance | Authorized pilot metrics | Legal compliance completeness |
| Production Release Acceptance | Consent, erasure, cost, rollback, ops, fail-closed | That research scores are human gold |

## Current status

| Gate | Status |
| --- | --- |
| Engineering (M00/M01 scaffold + R10-M0…M3) | M0–M2 **ACCEPTED_WITH_RECORDED_LIMITATIONS**; M3 **ACCEPTED_WITH_RECORDED_LIMITATIONS** (CI `47034605956` @ `5cc4ac9`; offline Message Ditto only) |
| Engineering (Admin V1.0 / ADMIN-01) | **`ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`** — P0/P1 + V36 in the worktree; FINAL CI **`PENDING_PUSH`** (runId `TBD`, testedCommit `TBD`); prior run `47055267355` @ `8c32ca1` does not cover this delta; **not** ACCEPTED; no Production GO |
| Model Intelligence | PARTIAL — development evidence only |
| Product Effectiveness | NOT_RUN |
| Production Release | NO-GO |
| Semantic Accuracy | UNRESOLVED |

## Forbidden claims

- Exact-match vs `REFERENCE_RULE_OVERLAP` is not relationship-understanding accuracy.
- Synthetic smoke is not end-to-end product acceptance.
- `publishesMatch=false` research runs are not production matches.
- Architecture approval ≠ production release / semantic pass / proven product effect.

## Learning data accrual (must exist before M10 governance)

| Milestone | Accrual requirement |
| --- | --- |
| M2 | Knowledge, evidence, confirmation, revision, snapshots |
| M3 | Message source, incremental knowledge, proposals, confirmation |
| M4 | Candidate set, recall source, keep/drop, bidirectional relationship evidence |
| M5 | Decision-time features, personal strategy, direction utility, versions |
| M6 | Full necessary candidate graph, MatchingRun, objective, selected/unselected reasons |
| M7 | Exposure, invite, independent accept/reject |
| M8 | Date plan versions, real interaction, feedback |
| M9 | Personal learning events, preference hypotheses, user confirm, knowledge/strategy evolution |
| M10 | Auth check, temporal governance, multi-task labels, dataset mgmt, evaluation — **not** first collection |

## R09-01…50 unique mapping

Source of truth for prose: `research/product-first/r09/R09-RISK-AND-REQUIREMENTS-MATRIX.md` @ `98dea7a`.  
Engineering status column below is **OPEN / NOT_RUN** unless a later milestone closes with evidence. Architecture lock does not CLOSE them.

| Req ID | Source | Design Decision | Module | Milestone | Acceptance Method | Evidence Required | Status | Blocking Scope |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R09-01 | B03 / holdout | Independent semantic gold; eval ≠ prod GO | Eval | M11 | Pre-registered protocol review | Gold + protocol | OPEN / UNRESOLVED | Semantic Accuracy |
| R09-02 | Decision binding | Snapshot digest + consent version | Knowledge/Decision | M2/M6 | Fail without digest/consent | Negative tests | PARTIAL (M2 consume; M6 publish open) | Publish |
| R09-03 | Feature scope | Scoped features; wrong scope dropped | Relationship | M4 | Unit + audit | Scope tests | OPEN | Features |
| R09-04 | E3/E4 | Off default chain | Gateway | M4 | Default calls=0 | Config + metrics | OPEN | Default path |
| R09-05 | Budget | Logical-task ledger; no reset via runId | Gateway | M0 design / M3+ | No ledger ⇒ paid fail | Ledger design+tests | PARTIAL (M3 synthetic ledger + authority; real money / vendor invoice open) | Paid calls |
| R09-06 | UNKNOWN | known=false; no 0/50 default | Decision | M5 | Fail 0/50 assignment | Unit | OPEN | Ranking |
| R09-07 | Large graph | Full graph or accepted approx; else INCOMPLETE | Decision | M6 | Scale report | Run receipt | OPEN | Publish |
| R09-08 | Termination | Component split; timeout ≠ global opt | Decision | M6 | Timeout no publish | Receipt | OPEN | Publish |
| R09-09 | Multi-purpose capacity | Capacity by purpose | Decision | M6 | No over-subscribe | Multi-purpose tests | OPEN | Solve |
| R09-10 | Candidate history | Persist full CandidateSet | Decision | M6 | Read unselected by runId | DB rows | OPEN | Learning |
| R09-11 | Delivery bind | expectedBind enforced | Invite | M7 | Wrong bind fails | IT | OPEN | Invite |
| R09-12 | Events after commit | CAS then event | Invite | M7 | Fail inject no success event | IT | OPEN | Events |
| R09-13 | Transactions | Consent/knowledge/invite/outbox boundary | Cross | M7 | Rollback no half-state | IT | OPEN | Writes |
| R09-14 | Idempotency | Same key same body; else 409 | API | M1+ | Concurrent single write | IT | PARTIAL (M1 writers) | Writes |
| R09-15 | Purpose consent | MATCH / PERSONAL_LEARNING / GLOBAL_MODEL_TRAINING separate | Consent | M1 | One-sided ≠ both | IT | PARTIAL (write/read; M10 bilateral consume open) | Learning/Train |
| R09-16 | Stale confirm | baseRevision required | Knowledge | M2 | STALE_KNOWLEDGE | IT | PARTIAL (M2 head CAS + target revision; publish open) | Confirm |
| R09-17 | Proposal bind | proposalDigest; model cannot confirm | Knowledge | M2 | One-char change 409 | IT | PARTIAL (digest v4 source/target revisions) | Confirm |
| R09-18 | Per-candidate features | Decision-time both-side snapshots | Assess | M4/M5 | Distinct features | Unit | OPEN | Assess |
| R09-19 | Unknown labels | UNKNOWN/NOT_EXPOSED/N/A ≠ known 0 | Labels | M5/M10 | Enum tests | Unit | OPEN | Train labels |
| R09-20 | Replay | Freeze events → replay gates/features/split | Train | M10 | Membership+exclusions | Replay report | OPEN | Train |
| R09-21 | Withdraw/delete | REBUILD_REQUIRED; no “forgotten” claim | Privacy | M1/M10 | Rebuild excludes user | Dataset version | OPEN | Train/Prod erase |
| R09-22 | Registry digest | eventId+contentDigest unique | Knowledge/Learn | M2/M10 | ID_CONTENT_CONFLICT | Unit | OPEN | Registry |
| R09-23 | Learning event links | Decision/direction/both parties | Learning | M9/M10 | Missing field reject | Unit | OPEN | Samples |
| R09-24 | Consume-time consent | consentRef+receipt+asOf | Train | M10 | Expired → CENSORED | Unit | PARTIAL (M2 MATCH consume re-check; M10 open) | Train |
| R09-25 | Leak metrics | Computed not hardcoded 0 | Train | M10 | metricsComputedNotHardcoded | Tests | OPEN | Audit |
| R09-26 | B06-02 A | Default train excludes UNKNOWN/N/A/NOT_EXPOSED | Train | M10 | Default build filter | Dataset build | OPEN | Train |
| R09-27 | B06-02 B | Split by label-available time | Train | M10 | No future labels | Split tests | OPEN | Train |
| R09-28 | B06-02 C | Multi-task labels not collapsed | Train | M10 | Label schema | Schema review | OPEN | Train |
| R09-29 | B06-02 D | Unexposed ≠ negative | Train | M10 | Policy tests | Docs+tests | OPEN | Train |
| R09-30 | B06-02 E | Direction + user order preserved | Train | M10 | Order tests | Unit | OPEN | Train |
| R09-31 | B06-02 F | Snapshot digest re-verified | Knowledge/Train | M2/M10 | Digest mismatch fail | Unit | OPEN | Integrity |
| R09-32 | B06-02 G | Receipt digest not self-computed only | Consent | M1/M10 | Server receipt | IT | PARTIAL (M1 write); M10 consume open | Consent |
| R09-33 | B06-02 H | Source refs not too narrow | Knowledge | M2/M10 | Provenance tests | Unit | OPEN | Evidence |
| R09-34 | B06-02 I | Direction strategy versions not flattened | Decision/Learn | M5/M9 | Version fields | Schema | OPEN | Strategy |
| R09-35 | B06-02 J | Bidirectional task features complete | Assess | M4/M5 | Both directions | Unit | OPEN | Assess |
| R09-36 | B06-02 K | Replay coverage sufficient | Train | M10 | Replay report | Replay | OPEN | Train |
| R09-37 | B06-02 L | Lineage not truncated to 500 only | Train | M10 | Full lineage or page | Lineage | OPEN | Train |
| R09-38 | Reuse | Reuse V3 shell; freeze matchers | Eng | All | Diff frozen files | Digests | OPEN | Integrity |
| R09-39 | DB authority | PostgreSQL authority; Qdrant derived | Data | All | Architecture + tests | ADR | OPEN | Data |
| R09-40 | Real models | Paid/live fail-closed without approval | Gateway | M0+ | Kill switch tests | ModelGatewayTest | OPEN (gate verified) | Paid |
| R09-41 | Performance | Solvable budgets; no silent truncate | Decision | M6 | Perf notes | Reports | OPEN | Solve |
| R09-42 | Privacy | Erasure/withdraw paths | Privacy | M1/M8/M10 | No false forgotten | Process | OPEN | Prod |
| R09-43 | Ops | Observability without secret leakage | Ops | M7+ | Log policy | Review | PARTIAL (isolated backup proof; prod restore open) | Ops |
| R09-44 | Flyway V26 collision | Eng knowledge V26 wins; research shadow needs new version after history check | DB | M0 | Reconciliation + isolated CI migrate/validate | CLOSE report + artifacts | OPEN (prod history NOT_VERIFIED; isolation A PASS) | Merge/migrate |
| R09-45 | CI branch coverage | v5-ci.yml covers feature/v5-* | CI | M0 | Actual green run on work branch | run 46838563130 | Mitigated (eng mainline after merge) | Eng quality gate |
| R09-46 | Message Ditto | Home alerts ≠ chat | FE | M3 | Real chat loop | Product claim | PARTIAL (offline H5 `/ditto` loop accepted; live model path closed) | Message Ditto claim |
| R09-47 | demo-mode / SMS | Prod must close demo; carrier SMS | Auth | M1/prod | Prod config+carrier | Config review | OPEN | Prod auth |
| R09-48 | S-ladder collision | Flywheel S ≠ DMM S | Learning docs | docs+impl | Separate fields | Review | OPEN | Learning claims |
| R09-49 | Learning through M2–M9 | Accrual each milestone | Learning/DB | M2–M10 | Per-M acceptance | Milestone evidence | OPEN | Train claims |
| R09-50 | No blind old M02 | Current=R10-M0; next=R10-M1 | Plans | M0 | Status docs | PROJECT-STATUS | OPEN→mitigated in plans (current=ADMIN-01 pending final audit; next≠old M02) | Kickoff |
| ADMIN-01 | Independent Admin SPA + `/api/v5/admin/*` | Control plane before M4 / live model | Admin | ADMIN-01 | Design counterexamples A–AG + FINAL A–AE + admin CI jobs | `plans/v5/execution/admin-01/` | `PENDING_FINAL_AUDIT` / FINAL CI `PENDING_PUSH` (prior `47055267355` @ `8c32ca1` only) | Ops control plane (not Semantic / Prod GO) |

R09-38…43: keep exact wording from research matrix; engineering treats them OPEN until implemented. Full prose remains at locked SHA to avoid dual sources.

## Pointers

- Risks: [RISK-REGISTER.md](RISK-REGISTER.md)
- M0 evidence: `execution/r10-m0/`
- ADMIN-01 evidence: `execution/admin-01/`
- Research matrix: fixed commit `98dea7a`
