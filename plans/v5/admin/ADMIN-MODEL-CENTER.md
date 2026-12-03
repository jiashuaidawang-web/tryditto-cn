# ADMIN-MODEL-CENTER

Model Center makes providers/models/routes/prompts **operable without claiming model quality**. Semantic Accuracy remains **UNRESOLVED**.

---

## 1. Provider Registry

Table: `v5_admin_provider` (V33+).

| Field | Rule |
| --- | --- |
| `providerId` | Stable id, e.g. `longcat` |
| `displayName` | Operator label |
| `baseUrl` | Must pass SSRF allowlist |
| `credentialRef` | Env/secret name only — e.g. `DITTO_LONGCAT_API_KEY` |
| `status` | `DRAFT` / `ACTIVE` / `DISABLED` |
| `protocolsDeclared` | List of protocol enums |

### LongCat seed (first 联调 candidate, not exclusive)

| Field | Value |
| --- | --- |
| providerId | `longcat` |
| baseUrl | `https://api.longcat.chat/openai/v1` |
| credentialRef | `DITTO_LONGCAT_API_KEY` |
| note | Candidate for controlled product 联调 after ADMIN-01 + prerequisites; does **not** unlock paid live by registry alone |

Raw API keys never stored in Admin DB; never returned by Admin API.

---

## 2. Model Registry

Table: `v5_admin_model`.

| Field | Rule |
| --- | --- |
| `modelId` | e.g. `LongCat-2.5` |
| `providerId` | FK |
| `protocol` | See §3 |
| `capabilityMatrix` | JSON map capability → verification status |
| `status` | DRAFT/ACTIVE/DISABLED |

---

## 3. Protocols

| Protocol | ADMIN-01 |
| --- | --- |
| `OPENAI_CHAT_COMPLETIONS` | Supported path (existing `OpenAiCompatModel`) |
| `OPENAI_RESPONSES` | Registerable; transport may be `NOT_IMPLEMENTED` until verified |
| Other (Anthropic native, gRPC, custom) | **`NOT_IMPLEMENTED`** — refuse activate |

---

## 4. Capability matrix statuses

Each capability (e.g. `chat`, `tools`, `json_schema`, `vision`, `embeddings`) carries one status:

| Status | Meaning |
| --- | --- |
| `PROVIDER_DECLARED` | Vendor claims only |
| `TEST_VERIFIED_SYNTHETIC` | Passes FakeTransport/OfflineStub / synthetic IT |
| `LIVE_VERIFIED` | Controlled live call evidence (post-prereq; **not** ADMIN-01 default) |
| `NOT_VERIFIED` | Unknown |
| `NOT_SUPPORTED` | Explicitly unsupported |

**Promotion rules:** UI cannot jump `PROVIDER_DECLARED` → `LIVE_VERIFIED` without evidence record. ADMIN-01 connect-test may set `TEST_VERIFIED_SYNTHETIC` only.

Semantic Accuracy / relationship understanding are **out of this matrix** and stay `UNRESOLVED` product-wide.

---

## 5. SSRF rules (baseUrl)

Before save/connect-test:

1. HTTPS only (http only for explicit local loopback in `local`/`ci`).  
2. Deny link-local, private RFC1918, metadata IPs (`169.254.169.254`, etc.).  
3. Deny non-allowlisted hosts in non-local profiles (allowlist starts with `api.longcat.chat`; extend via config release, not free-form prod).  
4. No redirect follow to denied hosts.  
5. Connect-test timeout short; no arbitrary method/path forward from Admin UI.

Violation → `400 SSRF_DENIED` + audit.

---

## 6. Connect test (ADMIN-01)

| Mode | Allowed |
| --- | --- |
| `FakeTransport` | Yes — synthetic HTTP stub |
| `OfflineStub` | Yes — in-process stub mirroring Ditto offline |
| Live network to LongCat | **No** by default; requires separate paid/live approval outside ordinary Admin publish |

Connect-test must not create `price_status=KNOWN` rows or claim vendor invoice.

---

## 7. Task routing

Table: `v5_admin_model_route` versioned by `routingPolicyVersion`.

ADMIN-01 focuses on:

| routeKey | Default intent |
| --- | --- |
| `ditto.chat` | Bound to Message Ditto / `ModelTask.DITTO_CHAT` |

Other `ModelTask` routes (`knowledge.extract`, `relationship.assess`, …) may appear as `DESIGN_ONLY` rows but stay inactive.

Publishing a route **does not** set `paid-calls-enabled`.

---

## 8. Prompt registry versioning

- Existing code: `cn.aiditto.ditto.PromptRegistry` (version constants) remains the hard floor (`SYSTEM`, tool allowlist, M1–M3 gates).
- Admin: `v5_admin_prompt_version` stores draft and published bodies. One `PUBLISHED` row per `prompt_key` (V36 unique index).
- ADMIN-01 page status is **IMPLEMENTED**: draft, validate, approve, publish, rollback (`model.prompts.write`).
- Drafts do not change `loadPublished` or `ExecutionConfigResolver`.
- Published body is an overlay. It cannot remove `PromptRegistry` constraints.
- Approve in local/ci/isolated may be `DEV_CONFIG_PUBLISH`. That is not `PRODUCTION_PROMPT_APPROVAL` and not Semantic Accuracy.
- User free text is not a prompt-registry source.
- Output schema stays **READ_ONLY**.

---

## 9. Output schema

- Source of truth: `cn.aiditto.domain.ditto.DittoOutputContract`.  
- Admin page: **read-only** mirror (`schemaId`, `version`, `digest`).  
- UI cannot loosen tool allowlist or add match-publish tools.

---

## 10. Relationship to ModelGateway

Admin registries feed **routing/config** consumed by Runtime Resolver / future gateway adapters. Product calls still pass:

`DittoChatGateway` → consent/export gates → `ModelGateway` → `LlmGateway` → budget reserve.

Admin UI is not a second call path that skips budget or privacy.
