"""Delivery, invitation, and date planning state machines with research CAS/idempotency."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field

from decision_b05.capacity import CapacityLedger
from decision_b05.versioning import digest


ACTOR_USER = "SYNTHETIC_USER"
ACTOR_SYSTEM = "SYSTEM_JOB"
ACTOR_MODEL = "AI_MODEL"

DELIVERY_STATES = {
    "DECISION_SELECTED",
    "DELIVERY_READY",
    "INVITATION_OPEN",
    "MUTUAL_ACCEPTED",
    "CLOSED_DECLINED",
    "CLOSED_TIMEOUT",
    "WITHDRAWN",
    "INVALIDATED",
    "EXPIRED",
    "EMPTY_MATCH",
}

INVITE_STATES = {"NOT_EXPOSED", "EXPOSED", "PENDING", "ACCEPTED", "DECLINED", "EXPIRED", "WITHDRAWN"}

DATE_STATES = {
    "NOT_PROPOSED",
    "DATE_PROPOSED",
    "WAITING_CONFIRMATION",
    "DATE_CONFIRMED",
    "RESCHEDULE_REQUESTED",
    "CANCELLED",
    "EXPIRED",
    "OCCURRENCE_UNCONFIRMED",
    "DATE_COMPLETED",
    "NOT_OCCURRED",
}


@dataclass
class EventRecord:
    eventId: str
    eventType: str
    aggregateId: str
    actorUserId: str | None
    actorType: str
    idempotencyKey: str
    expectedAggregateVersion: int | None
    occurredAt: str
    recordedAt: str
    causationId: str | None
    correlationId: str
    source: str
    synthetic: bool
    payloadDigest: str
    payload: dict


@dataclass
class MatchAggregate:
    matchId: str
    matchingDecisionId: str
    pairId: str
    ownerId: str
    candidateId: str
    purpose: str
    delivery_state: str = "DECISION_SELECTED"
    invite_a: str = "NOT_EXPOSED"
    invite_b: str = "NOT_EXPOSED"
    date_state: str = "NOT_PROPOSED"
    date_plan_version: int = 0
    date_confirm_a: bool = False
    date_confirm_b: bool = False
    version: int = 0
    reservation_id: str | None = None
    explanation: dict | None = None
    date_plan: dict | None = None
    occurrence: dict | None = None
    closed: bool = False
    learning_consent_match: bool = True
    learning_consent_personal: bool = True
    learning_consent_global: bool = False
    meta: dict = field(default_factory=dict)


class EventStore:
    def __init__(self):
        self.events: list[dict] = []
        self.by_idempotency: dict[str, dict] = {}
        self.illegal_transitions: list[dict] = []
        self.idempotent_hits = 0
        self.rejected = 0

    def append(self, event: dict) -> dict:
        key = event["idempotencyKey"]
        if key in self.by_idempotency:
            prior = self.by_idempotency[key]
            if prior["payloadDigest"] != event["payloadDigest"]:
                self.rejected += 1
                return {"ok": False, "reason": "IDEMPOTENCY_PAYLOAD_CONFLICT", "eventId": event["eventId"]}
            self.idempotent_hits += 1
            return {"ok": True, "idempotentReplay": True, "eventId": prior["eventId"], "aggregateVersion": prior.get("resultingVersion")}
        self.events.append(event)
        self.by_idempotency[key] = event
        return {"ok": True, "idempotentReplay": False, "eventId": event["eventId"]}


class MatchRuntime:
    """In-memory research runtime. Passing here ≠ production DB atomicity proven."""

    def __init__(self, capacity: CapacityLedger):
        self.capacity = capacity
        self.store = EventStore()
        self.aggregates: dict[str, MatchAggregate] = {}
        self.open_invitations: set[str] = set()  # pairIds
        self.feedback_rows: list[dict] = []
        self.clock = "2026-12-02T13:00:00Z"

    def create_from_ready(self, delivery_input: dict, gate: dict, explanation: dict) -> dict:
        if not gate.get("readyForResearchDelivery"):
            return {"ok": False, "reason": gate.get("gateStatus")}
        match_id = f"match3__{delivery_input['pairId']}"
        if match_id in self.aggregates:
            return {"ok": False, "reason": "MATCH_EXISTS"}
        agg = MatchAggregate(
            matchId=match_id,
            matchingDecisionId=delivery_input["matchingDecisionId"],
            pairId=delivery_input["pairId"],
            ownerId=delivery_input["ownerId"],
            candidateId=delivery_input["candidateId"],
            purpose=delivery_input["purpose"],
            delivery_state="DELIVERY_READY",
            explanation=explanation,
            meta={
                "actualObjectiveWeight": delivery_input["actualObjectiveWeight"],
                "objectivePolicy": delivery_input["objectivePolicy"],
                "diagnosticFairnessWeight": delivery_input.get("diagnosticFairnessWeight"),
                "fairnessUsedAsSelectionObjective": delivery_input.get("fairnessUsedAsSelectionObjective"),
            },
        )
        self.aggregates[match_id] = agg
        return self._apply(
            match_id,
            event_type="DELIVERY_MARKED_READY",
            actor_user_id=None,
            actor_type=ACTOR_SYSTEM,
            payload={"gateStatus": gate["gateStatus"]},
            transition=None,
        )

    def empty_match(self, *, matching_run_id: str, user_id: str, empty_reason: str) -> dict:
        match_id = f"empty3__{matching_run_id}__{user_id}"
        agg = MatchAggregate(
            matchId=match_id,
            matchingDecisionId=None,
            pairId=f"{user_id}__NONE__EMPTY",
            ownerId=user_id,
            candidateId="NONE",
            purpose="EMPTY",
            delivery_state="EMPTY_MATCH",
            closed=True,
            meta={"emptyReason": empty_reason},
        )
        self.aggregates[match_id] = agg
        # No counterpart, invitation, or exposure fabricated.
        return {"ok": True, "matchId": match_id, "delivery_state": "EMPTY_MATCH", "fabricatedInvite": False}

    def open_invitation(self, match_id: str, *, idempotency_key: str) -> dict:
        agg = self.aggregates[match_id]
        if agg.delivery_state not in {"DELIVERY_READY", "INVITATION_OPEN"}:
            return self._illegal(match_id, "OPEN_INVITATION", agg.delivery_state)
        if agg.pairId in self.open_invitations and agg.delivery_state == "INVITATION_OPEN":
            # duplicate system invite → idempotent path via event key
            pass
        reservation_id = f"rsv__{match_id}"
        reserved = self.capacity.reserve([agg.ownerId, agg.candidateId], reservation_id)
        if not reserved.get("ok"):
            return {"ok": False, "reason": reserved.get("reason"), "capacity": reserved}
        agg.reservation_id = reservation_id
        self.open_invitations.add(agg.pairId)
        result = self._apply(
            match_id,
            event_type="INVITATION_DELIVERED",
            actor_user_id=None,
            actor_type=ACTOR_SYSTEM,
            payload={"reservationId": reservation_id},
            idempotency_key=idempotency_key,
            mutate=lambda a: self._set_invite_open(a),
        )
        return result

    def _set_invite_open(self, agg: MatchAggregate) -> None:
        agg.delivery_state = "INVITATION_OPEN"
        if agg.invite_a == "NOT_EXPOSED":
            agg.invite_a = "PENDING"
        if agg.invite_b == "NOT_EXPOSED":
            agg.invite_b = "PENDING"

    def expose(self, match_id: str, user_id: str, *, idempotency_key: str) -> dict:
        agg = self.aggregates[match_id]
        if user_id not in {agg.ownerId, agg.candidateId}:
            return {"ok": False, "reason": "ACTOR_NOT_PARTY"}
        side = "a" if user_id == agg.ownerId else "b"

        def mutate(a: MatchAggregate) -> None:
            if side == "a" and a.invite_a in {"NOT_EXPOSED", "PENDING"}:
                a.invite_a = "EXPOSED" if a.invite_a == "NOT_EXPOSED" else "EXPOSED"
                # EXPOSED means seen; keep pending semantics via PENDING after expose for accept path
                a.invite_a = "PENDING"
            if side == "b" and a.invite_b in {"NOT_EXPOSED", "PENDING"}:
                a.invite_b = "PENDING"

        return self._apply(
            match_id,
            event_type="MATCH_EXPOSED",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"userId": user_id},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def accept(self, match_id: str, user_id: str, *, idempotency_key: str, actor_type: str = ACTOR_USER) -> dict:
        if actor_type in {ACTOR_MODEL, ACTOR_SYSTEM}:
            self.rejected_actor(match_id, user_id, actor_type, "ACCEPT")
            return {"ok": False, "reason": "ACTOR_CANNOT_ACCEPT_FOR_USER", "actorType": actor_type}
        agg = self.aggregates[match_id]
        if user_id not in {agg.ownerId, agg.candidateId}:
            return {"ok": False, "reason": "ILLEGAL_ACCEPT_WRONG_USER"}
        if agg.delivery_state in {"CLOSED_DECLINED", "CLOSED_TIMEOUT", "WITHDRAWN", "INVALIDATED", "EXPIRED", "EMPTY_MATCH"}:
            return self._illegal(match_id, "ACCEPT", agg.delivery_state)

        def mutate(a: MatchAggregate) -> None:
            if user_id == a.ownerId:
                if a.invite_a in {"DECLINED", "EXPIRED", "WITHDRAWN"}:
                    raise ValueError("INVITE_TERMINAL")
                a.invite_a = "ACCEPTED"
            else:
                if a.invite_b in {"DECLINED", "EXPIRED", "WITHDRAWN"}:
                    raise ValueError("INVITE_TERMINAL")
                a.invite_b = "ACCEPTED"
            if a.invite_a == "ACCEPTED" and a.invite_b == "ACCEPTED":
                a.delivery_state = "MUTUAL_ACCEPTED"
                # Explicit lifecycle: invitation reservation releases; round match-slot recorded separately.
                a.meta["matchSlotOccupied"] = True
                a.meta["invitationCapacityReleasedOnMutualAccept"] = True
                self._release(a)

        return self._apply(
            match_id,
            event_type="INVITATION_ACCEPTED",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"userId": user_id},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def decline(self, match_id: str, user_id: str, *, idempotency_key: str) -> dict:
        agg = self.aggregates[match_id]
        if user_id not in {agg.ownerId, agg.candidateId}:
            return {"ok": False, "reason": "ILLEGAL_DECLINE_WRONG_USER"}

        def mutate(a: MatchAggregate) -> None:
            if user_id == a.ownerId:
                a.invite_a = "DECLINED"
            else:
                a.invite_b = "DECLINED"
            a.delivery_state = "CLOSED_DECLINED"
            a.closed = True
            self._release(a)

        return self._apply(
            match_id,
            event_type="INVITATION_DECLINED",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"userId": user_id},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def timeout(self, match_id: str, *, idempotency_key: str) -> dict:
        def mutate(a: MatchAggregate) -> None:
            if a.invite_a not in {"ACCEPTED", "DECLINED"}:
                a.invite_a = "EXPIRED"
            if a.invite_b not in {"ACCEPTED", "DECLINED"}:
                a.invite_b = "EXPIRED"
            a.delivery_state = "CLOSED_TIMEOUT"
            a.closed = True
            self._release(a)

        return self._apply(
            match_id,
            event_type="INVITATION_TIMED_OUT",
            actor_user_id=None,
            actor_type=ACTOR_SYSTEM,
            payload={},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def withdraw_auth(self, match_id: str, user_id: str, *, idempotency_key: str) -> dict:
        def mutate(a: MatchAggregate) -> None:
            if user_id == a.ownerId:
                a.invite_a = "WITHDRAWN"
            elif user_id == a.candidateId:
                a.invite_b = "WITHDRAWN"
            a.delivery_state = "WITHDRAWN"
            a.closed = True
            self._release(a)

        return self._apply(
            match_id,
            event_type="AUTHORIZATION_WITHDRAWN",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"userId": user_id},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def late_accept_after_timeout(self, match_id: str, user_id: str, *, idempotency_key: str) -> dict:
        agg = self.aggregates[match_id]
        if agg.delivery_state != "CLOSED_TIMEOUT":
            return {"ok": False, "reason": "NOT_TIMED_OUT"}
        return self._apply(
            match_id,
            event_type="INVITATION_ACCEPTED_LATE",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"userId": user_id, "accepted": False},
            idempotency_key=idempotency_key,
            mutate=None,  # no state change
            force_record=True,
        )

    def propose_date(self, match_id: str, plan: dict, *, idempotency_key: str) -> dict:
        agg = self.aggregates[match_id]
        if agg.delivery_state != "MUTUAL_ACCEPTED":
            return self._illegal(match_id, "PROPOSE_DATE", agg.delivery_state)

        def mutate(a: MatchAggregate) -> None:
            a.date_plan_version += 1
            a.date_plan = {**plan, "planVersion": a.date_plan_version}
            a.date_confirm_a = False
            a.date_confirm_b = False
            a.date_state = "DATE_PROPOSED"

        return self._apply(
            match_id,
            event_type="DATE_PROPOSED",
            actor_user_id=None,
            actor_type=ACTOR_SYSTEM,
            payload={"plan": plan},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def confirm_date(self, match_id: str, user_id: str, plan_version: int, *, idempotency_key: str) -> dict:
        agg = self.aggregates[match_id]
        if agg.date_plan is None or agg.date_plan.get("planVersion") != plan_version:
            return {"ok": False, "reason": "STALE_OR_MISSING_PLAN_VERSION"}

        def mutate(a: MatchAggregate) -> None:
            if user_id == a.ownerId:
                a.date_confirm_a = True
            elif user_id == a.candidateId:
                a.date_confirm_b = True
            else:
                raise ValueError("NOT_PARTY")
            a.date_state = "WAITING_CONFIRMATION"
            if a.date_confirm_a and a.date_confirm_b:
                a.date_state = "DATE_CONFIRMED"

        return self._apply(
            match_id,
            event_type="DATE_CONFIRMED_SIDE",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"userId": user_id, "planVersion": plan_version},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def modify_date_plan(self, match_id: str, plan: dict, *, idempotency_key: str) -> dict:
        def mutate(a: MatchAggregate) -> None:
            a.date_plan_version += 1
            a.date_plan = {**plan, "planVersion": a.date_plan_version}
            a.date_confirm_a = False
            a.date_confirm_b = False
            a.date_state = "RESCHEDULE_REQUESTED"

        return self._apply(
            match_id,
            event_type="DATE_PLAN_MODIFIED",
            actor_user_id=None,
            actor_type=ACTOR_SYSTEM,
            payload={"plan": plan},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def cancel_date(self, match_id: str, user_id: str, reason_code: str, *, idempotency_key: str) -> dict:
        def mutate(a: MatchAggregate) -> None:
            a.date_state = "CANCELLED"
            a.occurrence = {
                "occurred": False,
                "cancelActor": user_id,
                "cancelReason": reason_code,
                "reschedule": False,
            }

        return self._apply(
            match_id,
            event_type="DATE_CANCELLED",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"reasonCode": reason_code},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def report_occurrence(self, match_id: str, user_id: str, occurred: bool, *, idempotency_key: str) -> dict:
        def mutate(a: MatchAggregate) -> None:
            occ = a.occurrence or {"reports": {}}
            reports = dict(occ.get("reports") or {})
            reports[user_id] = occurred
            occ["reports"] = reports
            if len(reports) >= 2 and len(set(reports.values())) > 1:
                a.date_state = "OCCURRENCE_UNCONFIRMED"
                occ["consistent"] = False
            elif len(reports) >= 2 and all(reports.values()):
                a.date_state = "DATE_COMPLETED"
                occ["occurred"] = True
                occ["consistent"] = True
            elif len(reports) >= 2 and not any(reports.values()):
                a.date_state = "NOT_OCCURRED"
                occ["occurred"] = False
                occ["consistent"] = True
            else:
                a.date_state = "OCCURRENCE_UNCONFIRMED"
            a.occurrence = occ

        return self._apply(
            match_id,
            event_type="DATE_OCCURRENCE_REPORTED",
            actor_user_id=user_id,
            actor_type=ACTOR_USER,
            payload={"occurred": occurred},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def submit_feedback(self, match_id: str, row: dict, *, idempotency_key: str) -> dict:
        row = {
            **row,
            "synthetic": True,
            "usableAsTrainingData": False,
            "confirmed": bool(row.get("confirmed", True)),
        }
        result = self._apply(
            match_id,
            event_type=row.get("feedbackType") or "FEEDBACK_SUBMITTED",
            actor_user_id=row.get("subjectUserId"),
            actor_type=ACTOR_USER,
            payload=row,
            idempotency_key=idempotency_key,
            mutate=None,
            force_record=True,
        )
        if result.get("ok") and not result.get("idempotentReplay"):
            self.feedback_rows.append(row)
        return result

    def revoke_learning_consent(self, match_id: str, scope: str, *, idempotency_key: str) -> dict:
        def mutate(a: MatchAggregate) -> None:
            if scope == "personal":
                a.learning_consent_personal = False
            elif scope == "global":
                a.learning_consent_global = False
            elif scope == "match":
                a.learning_consent_match = False
                a.delivery_state = "WITHDRAWN"
                a.closed = True
                self._release(a)

        return self._apply(
            match_id,
            event_type="LEARNING_CONSENT_REVOKED",
            actor_user_id=None,
            actor_type=ACTOR_USER,
            payload={"scope": scope},
            idempotency_key=idempotency_key,
            mutate=mutate,
        )

    def rejected_actor(self, match_id: str, user_id: str | None, actor_type: str, action: str) -> None:
        self.store.illegal_transitions.append(
            {"matchId": match_id, "action": action, "actorType": actor_type, "userId": user_id, "reason": "FORBIDDEN_ACTOR"}
        )

    def _release(self, agg: MatchAggregate) -> None:
        if agg.reservation_id:
            self.capacity.release(agg.reservation_id)
            agg.reservation_id = None
        self.open_invitations.discard(agg.pairId)

    def _illegal(self, match_id: str, action: str, state: str) -> dict:
        self.store.illegal_transitions.append({"matchId": match_id, "action": action, "state": state, "reason": "ILLEGAL_TRANSITION"})
        self.store.rejected += 1
        return {"ok": False, "reason": "ILLEGAL_TRANSITION", "state": state}

    def _apply(
        self,
        match_id: str,
        *,
        event_type: str,
        actor_user_id: str | None,
        actor_type: str,
        payload: dict,
        idempotency_key: str | None = None,
        mutate=None,
        transition=None,
        force_record: bool = False,
        expected_version: int | None = None,
    ) -> dict:
        agg = self.aggregates[match_id]
        key = idempotency_key or f"{event_type}:{match_id}:{actor_user_id}:{digest(payload)[:12]}"
        payload_digest = digest({"eventType": event_type, "payload": payload})
        event = {
            "eventId": f"evt__{len(self.store.events)+1:05d}__{event_type}",
            "eventType": event_type,
            "aggregateId": match_id,
            "actorUserId": actor_user_id,
            "actorType": actor_type,
            "idempotencyKey": key,
            "expectedAggregateVersion": expected_version if expected_version is not None else agg.version,
            "occurredAt": self.clock,
            "recordedAt": self.clock,
            "causationId": None,
            "correlationId": match_id,
            "source": "B05-03-RESEARCH",
            "synthetic": True,
            "payloadDigest": payload_digest,
            "payload": deepcopy(payload),
            "usableAsTrainingData": False,
        }
        append_result = self.store.append(event)
        if not append_result.get("ok"):
            return append_result
        if append_result.get("idempotentReplay"):
            return {**append_result, "matchId": match_id, "delivery_state": agg.delivery_state, "version": agg.version}
        if expected_version is not None and expected_version != agg.version:
            self.store.rejected += 1
            # remove optimistic append? keep event as rejected attempt marker
            return {"ok": False, "reason": "VERSION_CONFLICT", "expected": expected_version, "actual": agg.version}
        try:
            if mutate:
                mutate(agg)
            elif not force_record and transition is None:
                pass
            agg.version += 1
            event["resultingVersion"] = agg.version
            self.store.by_idempotency[key] = event
        except ValueError as exc:
            self.store.rejected += 1
            return {"ok": False, "reason": str(exc)}
        return {
            "ok": True,
            "matchId": match_id,
            "eventId": event["eventId"],
            "delivery_state": agg.delivery_state,
            "invite_a": agg.invite_a,
            "invite_b": agg.invite_b,
            "date_state": agg.date_state,
            "version": agg.version,
        }

    def snapshot_aggregate(self, match_id: str) -> dict:
        a = self.aggregates[match_id]
        return {
            "matchId": a.matchId,
            "matchingDecisionId": a.matchingDecisionId,
            "pairId": a.pairId,
            "ownerId": a.ownerId,
            "candidateId": a.candidateId,
            "purpose": a.purpose,
            "delivery_state": a.delivery_state,
            "invite_a": a.invite_a,
            "invite_b": a.invite_b,
            "date_state": a.date_state,
            "date_plan_version": a.date_plan_version,
            "date_confirm_a": a.date_confirm_a,
            "date_confirm_b": a.date_confirm_b,
            "version": a.version,
            "reservation_id": a.reservation_id,
            "explanation": a.explanation,
            "date_plan": a.date_plan,
            "occurrence": a.occurrence,
            "closed": a.closed,
            "learning_consent": {
                "match": a.learning_consent_match,
                "personal": a.learning_consent_personal,
                "global": a.learning_consent_global,
            },
            "meta": a.meta,
            "synthetic": True,
            "usableAsTrainingData": False,
            "publishesMatch": False,
            "finalRecommendation": False,
        }
