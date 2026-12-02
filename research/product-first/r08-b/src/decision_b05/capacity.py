"""Research capacity reservation (capacity=1). Not a production DB transaction proof."""

from __future__ import annotations

from copy import deepcopy


class CapacityLedger:
    """Per-user per-round capacity=1 with reserve/release. Research in-memory CAS."""

    def __init__(self, user_ids: list[str], *, capacity: int = 1):
        self.capacity = capacity
        self.versions = {u: 0 for u in user_ids}
        self.reserved: dict[str, str | None] = {u: None for u in user_ids}  # user -> reservationId
        self.history: list[dict] = []

    def available(self, user_id: str) -> bool:
        return self.reserved.get(user_id) is None

    def snapshot(self) -> dict:
        return {
            "capacity": self.capacity,
            "reserved": dict(self.reserved),
            "versions": dict(self.versions),
        }

    def reserve(self, user_ids: list[str], reservation_id: str, *, expected_versions: dict[str, int] | None = None) -> dict:
        expected_versions = expected_versions or {}
        for uid in user_ids:
            if uid not in self.reserved:
                self.reserved[uid] = None
                self.versions[uid] = 0
            if expected_versions and self.versions[uid] != expected_versions.get(uid, self.versions[uid]):
                return {"ok": False, "reason": "VERSION_CONFLICT", "userId": uid}
            if self.reserved[uid] is not None and self.reserved[uid] != reservation_id:
                return {"ok": False, "reason": "CAPACITY_UNAVAILABLE", "userId": uid, "heldBy": self.reserved[uid]}
        for uid in user_ids:
            self.reserved[uid] = reservation_id
            self.versions[uid] += 1
        row = {"op": "RESERVE", "reservationId": reservation_id, "userIds": list(user_ids), "ok": True}
        self.history.append(row)
        return row

    def release(self, reservation_id: str) -> dict:
        released = []
        for uid, rid in list(self.reserved.items()):
            if rid == reservation_id:
                self.reserved[uid] = None
                self.versions[uid] += 1
                released.append(uid)
        row = {"op": "RELEASE", "reservationId": reservation_id, "userIds": released, "ok": True}
        self.history.append(row)
        return row

    def violations(self) -> list[dict]:
        # capacity>1 not supported beyond counting; each user at most one reservation
        counts: dict[str, int] = {}
        for uid, rid in self.reserved.items():
            if rid:
                counts[uid] = counts.get(uid, 0) + 1
        return [{"userId": u, "held": c, "limit": self.capacity} for u, c in counts.items() if c > self.capacity]
