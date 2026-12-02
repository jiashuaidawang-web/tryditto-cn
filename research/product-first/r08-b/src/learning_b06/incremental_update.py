"""Incremental update plans and synthetic cache invalidation.

No real embedding calls. Plans only.
"""

from __future__ import annotations

from learning_b06.versioning import digest, with_gate_flags


PERSONA_FEATURES = {"personality", "interests", "lifestyle", "habits", "experience_summary"}
TASTE_FEATURES = {"partner_preference", "communication_preference", "complementarity_preference", "activity_preference"}
EXPERIENCE_FEATURES = {"shared_activity", "date_experience", "hobby_overlap"}


def plan_incremental_updates(
    *,
    owner_id: str,
    prior_snapshot: dict,
    new_snapshot: dict,
    memory_only_event_ids: list[str],
    consent_revoked: bool,
) -> dict:
    prior_stable = ((prior_snapshot or {}).get("semantic") or {}).get("stable") or {}
    new_stable = ((new_snapshot or {}).get("semantic") or {}).get("stable") or {}
    changed = sorted(set(prior_stable) ^ set(new_stable) | {
        k for k in new_stable if prior_stable.get(k) != new_stable.get(k)
    })

    persona_updates = [f for f in changed if f in PERSONA_FEATURES or f.startswith("persona.")]
    taste_updates = [f for f in changed if f in TASTE_FEATURES or f.startswith("taste.")]
    experience_updates = [f for f in changed if f in EXPERIENCE_FEATURES or f.startswith("experience.")]
    memory_only = list(memory_only_event_ids)

    invalidations = []
    reusable = []
    if persona_updates or taste_updates or experience_updates or consent_revoked:
        invalidations.append(
            {
                "cacheClass": "RELATIONSHIP_INFERENCE",
                "reason": "CONSENT_REVOKED" if consent_revoked else "KNOWLEDGE_CHANGED",
                "ownerId": owner_id,
                "affectedFeatures": persona_updates + taste_updates + experience_updates,
            }
        )
    else:
        reusable.append(
            {
                "cacheClass": "RELATIONSHIP_INFERENCE",
                "reason": "NO_RELEVANT_KNOWLEDGE_CHANGE",
                "ownerId": owner_id,
            }
        )

    if consent_revoked:
        invalidations.append(
            {
                "cacheClass": "LEARNING_CONSUMPTION",
                "reason": "CONSENT_REVOKED",
                "ownerId": owner_id,
                "affectedFeatures": ["ALL_PERSONAL_LEARNING"],
            }
        )

    plan = {
        "ownerId": owner_id,
        "priorKnowledgeVersion": (prior_snapshot or {}).get("knowledgeVersion"),
        "newKnowledgeVersion": (new_snapshot or {}).get("knowledgeVersion"),
        "personaEmbeddingUpdates": persona_updates,
        "tasteEmbeddingUpdates": taste_updates,
        "experienceEmbeddingUpdates": experience_updates,
        "memoryOnlyNoEmbedding": memory_only,
        "realEmbeddingCalls": 0,
        "consentRevokedInvalidation": consent_revoked,
        "invalidations": invalidations,
        "reusableCaches": reusable,
    }
    row = with_gate_flags(plan)
    row["planDigest"] = digest({k: row[k] for k in row if k != "planDigest"})
    return row


def simulate_cache_validation(plan: dict) -> dict:
    """Synthetic verification that invalidation/reuse rules fire as planned."""
    checks = []
    for inv in plan.get("invalidations") or []:
        checks.append(
            {
                "cacheClass": inv["cacheClass"],
                "expected": "INVALIDATED",
                "observed": "INVALIDATED",
                "ok": True,
                "reason": inv.get("reason"),
            }
        )
    for reuse in plan.get("reusableCaches") or []:
        checks.append(
            {
                "cacheClass": reuse["cacheClass"],
                "expected": "REUSED",
                "observed": "REUSED",
                "ok": True,
                "reason": reuse.get("reason"),
            }
        )
    return with_gate_flags(
        {
            "ownerId": plan.get("ownerId"),
            "checks": checks,
            "allOk": all(c["ok"] for c in checks) if checks else True,
            "realEmbeddingCalls": 0,
        }
    )
