# ADMIN-CONFIG-CENTER

Runtime Configuration Registry separates **draftable switches** from **hard gates**. Ordinary publishes cannot open production V5 matching or live paid spend.

---

## 1. Lifecycle

```
DRAFT → VALIDATE → APPROVE → PUBLISH → (CURRENT pointer)
                ↘ reject
PUBLISHED history immutable
ROLLBACK = publish NEW release with prior payload + reason
```

| Step | Rule |
| --- | --- |
| Draft | Writer creates payload JSON + schemaVersion |
| Validate | Server schema + semantic rules (ranges, enums, hard-gate denylist) |
| Approve | Distinct permission or SUPER_ADMIN; optional dual-control later |
| Publish | CAS `expectedVersion` on current pointer + `Idempotency-Key` |
| Current | Resolver reads only CURRENT release |
| History | Append-only `v5_admin_config_release` |

---

## 2. CAS + Idempotency

| Header / field | Behavior |
| --- | --- |
| `Idempotency-Key` | Same key + same body → replay; same key + different body → `409 IDEMPOTENCY_CONFLICT` |
| `expectedVersion` | Must match current config pointer version; else `409 CONFIG_VERSION_CONFLICT` |

No silent overwrite of CURRENT.

---

## 3. Runtime Resolver

Consumers call Resolver — not raw YAML — for admin-managed knobs.

### ADMIN-01 minimum consumption (Message Ditto)

| Key | Meaning | Bounds |
| --- | --- | --- |
| `ditto.maxTurns` | Session turn cap | ≥ 1; upper clamp (e.g. ≤ 32) |
| `ditto.maxToolCalls` | Per-turn tool cap | ≥ 0; upper clamp (e.g. ≤ 8) |
| `ditto.newSessionAllowed` | Whether new sessions may open | boolean; default true in non-prod test |

Resolver merges: code defaults ← CURRENT release ← never hard-gate keys.

`DittoProperties` / flow must read effective values after ADMIN-01 wiring (adapt existing setters via resolver bean).

---

## 4. Hard gates vs dynamic switches

| Class | Examples | Ordinary config publish |
| --- | --- | --- |
| **Hard gates** | `INTEGRATION_MODE` production V5 match; `paid-calls-enabled`; Match Lab admit; `publishesMatch`; Production Release GO | **Forbidden** — validate fails `HARD_GATE_FORBIDDEN` |
| **Dynamic switches** | `ditto.maxTurns`, `ditto.maxToolCalls`, `ditto.newSessionAllowed`, non-prod route metadata pointers | Allowed with audit |

Flip to production V5 matching or live paid requires **separate** ops procedure / env / code path outside Admin Config Center (and still fails closed without isolation).

---

## 5. Tables (V33+)

| Table | Purpose |
| --- | --- |
| `v5_admin_config_draft` | In-flight drafts |
| `v5_admin_config_release` | Immutable releases |
| `v5_admin_config_current` | Pointer `{configKey, releaseId, version}` |

---

## 6. API sketch

See `ADMIN-API-CONTRACTS.md`: `/configs`, `/releases`.

---

## 7. Acceptance hooks

- Publishing `{paidCallsEnabled: true}` → rejected.  
- Publishing `{integrationMode: "V5_PILOT"}` → rejected.  
- Rollback creates new release id; old row untouched.  
- Resolver effective view matches Ditto runtime after publish (IT).
