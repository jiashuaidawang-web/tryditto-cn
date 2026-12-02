# R10-M1 Reuse Mapping

Baseline: `feature/v5-engineering` @ `26f3a2f535a2d638a81498a9f9168086f12533fe`  
Architecture: `98dea7abe36c993a94f17c40b77567fad0da7b5e` / `ditto-v5-architecture-v1.0`

| Area | Decision | Evidence |
| --- | --- | --- |
| Bearer auth / `AuthUser` | **REUSE** | `BearerTokenFilter`, `SessionService`, controllers take session `userId` only |
| Account lifecycle statuses | **REUSE** + **ADAPT** erase hooks | `User` statuses; `AccountLifecycleCoordinator` now also revokes V5 purposes |
| Age / student eligibility | **REUSE** | `HardFilter` / `PoolGate` unchanged; consent ≠ eligibility |
| MATCH consent | **REUSE** | V13 `matching_consent`, `/api/me/matching-consent`, no dual-write |
| PERSONAL_LEARNING | **NEW** | V27 tables + V5 API |
| GLOBAL_MODEL_TRAINING | **NEW** | V27 tables + V5 API |
| MODEL_PROCESSING | **NEW** (product UX) | V27 independent of V4 `processing_authorization` / `model_export_*` |
| V4 processing / model export | **REUSE** as V4 pipeline fence | Not treated as GLOBAL_MODEL_TRAINING; not auto-merged into MODEL_PROCESSING |
| H5 `/matching-consent`, `/account` | **REUSE** | MATCH ops still on legacy page |
| H5 `/consents` | **NEW** | Consent center |
| Flyway V1–V26 | **REUSE** / protected | New migration starts at **V27** |

## Contract alignment notes

- Frozen DB draft uses receipt state `ACTIVE`; API/OpenAPI and existing `ConsentStatus` use `GRANTED`. Engineering stores **`GRANTED`** to match API + MATCH semantics; documented as intentional mapping from draft `ACTIVE`.
- Table prefix uses engineering `v5_*` rather than research draft `r09_*`, same logical fields.
- `OPEN_DECISION-ERASURE-SCOPE` remains open; M1 only stops new consumption and records revoke impact.
