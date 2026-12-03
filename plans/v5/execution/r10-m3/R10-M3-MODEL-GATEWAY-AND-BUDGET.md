# R10-M3 agent runtime and budget

`DittoConversationFlow` order: validate subject and session, persist the user message, quarantine, read current knowledge, build context, select one clarification target, choose execution mode, reserve a budget only for a stub or paid-shaped call, run R0 or the stub, validate output and tools, recheck session version, stop, and consent, then persist the reply and any eligible unconfirmed proposal.

Context binds owner, session, turn, knowledge revision, message ids, data scopes, and confirmed claims. It does not copy the user text into the system instruction, does not include other users, and drops sensitive predicates (`ops.*`, email, photo, birthday). Unconfirmed proposals are not confirmed facts.

Quarantine audit code is `PROMPT_QUARANTINED`. A hit returns `proposals=[]` and does not call tools. Keyword hints are not a complete injection detector. The boundary is the tool allowlist (`read_own_knowledge`, `read_own_session`, `read_own_proposals`), owner checks, schema checks, and the deterministic write path.

Tools that publish a match, read another user, confirm, grant consent, write SQL, or call the network are rejected. Tool depth is one pass and capped by `aiditto.ditto.max-tool-calls` (dev/test, default 2). Turns are capped by `max-turns` (dev/test, default 8).

Stop persists `STOPPED`. A late result after stop or a version change becomes `REJECTED_STALE` and does not reopen the session or create a proposal. A call already marked `DISPATCHED` is settled or left `UNKNOWN_CHARGE`; it is not rewritten as never sent.

Parent budget key: `user:{id}:purpose:ONBOARDING_EXTEND:task:ditto.chat`. The logical task key hashes task type, subject, purpose, input digest, prompt version, and routing version. `runId` is not part of that key. Missing account, missing configuration, exhausted limit, and a blocked account refuse the call. Settlement is idempotent. Actual tokens above the reservation set `blocked` and `overrun_tokens` and do not rewrite the actual usage.

R09-05 ledger tests passing on synthetic rows do not accept a production price, a provider invoice, or model quality.
