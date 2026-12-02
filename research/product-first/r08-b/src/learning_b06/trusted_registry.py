"""Trusted synthetic source registry: binds eventId to frozen content digest.

Does NOT accept recomputed self-declared digests as authority.
Caller must register the frozen payload first; later consumption must match.
"""

from __future__ import annotations

from learning_b06.versioning import digest, with_gate_flags


class TrustedSourceRegistry:
    def __init__(self):
        # eventId -> {"contentDigest": str, "payload": dict, "kind": str, "registeredAt": str}
        self._entries: dict[str, dict] = {}

    def register(self, *, event_id: str, payload: dict, kind: str, registered_at: str) -> dict:
        content_digest = digest(payload)
        if event_id in self._entries:
            existing = self._entries[event_id]
            if existing["contentDigest"] != content_digest:
                return with_gate_flags(
                    {
                        "ok": False,
                        "status": "ID_CONTENT_CONFLICT",
                        "eventId": event_id,
                        "existingDigest": existing["contentDigest"],
                        "newDigest": content_digest,
                    }
                )
            return with_gate_flags(
                {
                    "ok": True,
                    "status": "IDEMPOTENT_HIT",
                    "eventId": event_id,
                    "contentDigest": content_digest,
                }
            )
        self._entries[event_id] = {
            "eventId": event_id,
            "contentDigest": content_digest,
            "payload": payload,
            "kind": kind,
            "registeredAt": registered_at,
        }
        return with_gate_flags(
            {
                "ok": True,
                "status": "REGISTERED",
                "eventId": event_id,
                "contentDigest": content_digest,
            }
        )

    def verify(self, *, event_id: str, payload: dict) -> dict:
        entry = self._entries.get(event_id)
        if entry is None:
            return with_gate_flags(
                {
                    "ok": False,
                    "status": "NOT_IN_TRUSTED_REGISTRY",
                    "eventId": event_id,
                    "contentDigest": digest(payload),
                }
            )
        actual = digest(payload)
        if actual != entry["contentDigest"]:
            return with_gate_flags(
                {
                    "ok": False,
                    "status": "CONTENT_DIGEST_MISMATCH",
                    "eventId": event_id,
                    "expectedDigest": entry["contentDigest"],
                    "actualDigest": actual,
                }
            )
        return with_gate_flags(
            {
                "ok": True,
                "status": "VERIFIED",
                "eventId": event_id,
                "contentDigest": actual,
                "kind": entry["kind"],
            }
        )

    def get(self, event_id: str) -> dict | None:
        return self._entries.get(event_id)

    def manifest(self) -> dict:
        rows = [
            {
                "eventId": e["eventId"],
                "contentDigest": e["contentDigest"],
                "kind": e["kind"],
                "registeredAt": e["registeredAt"],
            }
            for e in sorted(self._entries.values(), key=lambda x: x["eventId"])
        ]
        body = {"entries": rows, "count": len(rows)}
        out = with_gate_flags(body)
        out["manifestDigest"] = digest(rows)
        return out
