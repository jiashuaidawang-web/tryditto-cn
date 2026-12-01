"""Deterministic REP1 and REP2 renderings of the frozen REP0 projections.

Templates are the only source of wording. No generative model is called.
A slot that is not in the frozen line is not added.
"""

from __future__ import annotations

import hashlib
import re

REP1_VERSION = "b04-c022-rep1-zh-0.1"
REP2_VERSION = "b04-c022-rep2-field-0.1"
ACTIVITY_ZH = {
    "cooking": "烹饪",
    "music": "音乐",
    "reading": "阅读",
    "hiking": "徒步",
    "photography": "摄影",
    "guitar": "吉他",
    "live_shows": "现场演出",
    "games": "游戏",
}
PARTICIPATION_ZH = {
    "DOES": "亲自从事",
    "ATTENDS": "到场参与",
    "UNSPECIFIED": "参与方式未说明",
}
MOTIVATION_ZH = {
    "SOCIAL": "社交",
    "CRAFT": "技艺",
    "SOLITUDE": "独处",
    "UNSPECIFIED": "未说明",
}
STRENGTHS = ("SOFT", "HARD")
PERSONA_RE = re.compile(r"^activity=(?P<activity>[a-z_]+); participation=(?P<participation>[A-Z_]+)$")
PREFERENCE_RE = re.compile(r"^prefers=(?P<activity>[a-z_]+); strength=(?P<strength>[A-Z_]+)$")
EXPERIENCE_RE = re.compile(
    r"^activity=(?P<activity>[a-z_]+); participation=(?P<participation>[A-Z_]+); motivation=(?P<motivation>[A-Z_]+)$"
)
WILLING_RE = re.compile(r"^willing=(?P<activity>[a-z_]+)$")


class RepresentationRejected(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def text_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _activity(code: str) -> str:
    if code not in ACTIVITY_ZH:
        raise RepresentationRejected("UNKNOWN_ACTIVITY")
    return ACTIVITY_ZH[code]


def _participation(code: str) -> str:
    if code not in PARTICIPATION_ZH:
        raise RepresentationRejected("UNKNOWN_PARTICIPATION")
    return PARTICIPATION_ZH[code]


def _motivation(code: str) -> str:
    if code not in MOTIVATION_ZH:
        raise RepresentationRejected("UNKNOWN_MOTIVATION")
    return MOTIVATION_ZH[code]


def _strength(code: str) -> str:
    if code not in STRENGTHS:
        raise RepresentationRejected("UNKNOWN_STRENGTH")
    return code


_CLAIM_PURPOSE = re.compile(r"^c01-u\d+-(?P<purpose>[A-Z_]+)-(?:ACTIVITY|PREFERS|WILLING)-")


def authorization_from_claim_refs(refs: list[str] | None) -> dict:
    """Read purpose from frozen claim ids. A caller-supplied purpose is not evidence."""
    if not refs:
        return {"status": "NOT_CHECKED", "authorizedPurposes": None, "reason": "NO_CLAIM_REFS"}
    purposes = []
    for ref in refs:
        match = _CLAIM_PURPOSE.match(ref)
        if not match:
            return {"status": "NOT_CHECKED", "authorizedPurposes": None, "reason": "UNPARSEABLE_CLAIM_REF"}
        purposes.append(match.group("purpose"))
    return {"status": "EVIDENCE", "authorizedPurposes": sorted(set(purposes)), "reason": None}


def bind_field_authorization(item: dict) -> dict:
    refs = list(item.get("sourceClaimRefs") or [])
    refs.extend(item.get("experienceClaimRefs") or [])
    decision = authorization_from_claim_refs(refs)
    bound = dict(item)
    bound["authorizationStatus"] = decision["status"]
    bound["authorizedPurposes"] = decision["authorizedPurposes"]
    bound["authorizationReason"] = decision["reason"]
    if decision["status"] == "EVIDENCE" and len(decision["authorizedPurposes"]) == 1:
        bound["purpose"] = decision["authorizedPurposes"][0]
    else:
        bound.pop("purpose", None)
    return bound


def consume_authorized(left: dict, right: dict, purpose: str) -> str:
    if left.get("authorizationStatus") != "EVIDENCE" or right.get("authorizationStatus") != "EVIDENCE":
        return "NOT_CHECKED"
    if purpose not in set(left.get("authorizedPurposes") or []) or purpose not in set(right.get("authorizedPurposes") or []):
        return "UNAUTHORIZED"
    return "AUTHORIZED"


def _claim_refs_for(refs: list[str], predicate: str, activity: str) -> list[str]:
    needle = f"-{predicate}-{activity}"
    return sorted(ref for ref in refs if needle in ref)


def parse_rep0(kind: str, text: str) -> list[dict]:
    facts = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        if kind == "PERSONA_DOCUMENT":
            match = PERSONA_RE.match(line)
            if match is None:
                raise RepresentationRejected("PERSONA_LINE_UNPARSED")
            facts.append({"kind": "ACTIVITY", **match.groupdict()})
        elif kind == "PREFERENCE_QUERY":
            match = PREFERENCE_RE.match(line)
            if match is None:
                raise RepresentationRejected("PREFERENCE_LINE_UNPARSED")
            facts.append({"kind": "PREFERENCE", **match.groupdict()})
        elif kind == "EXPERIENCE_DOCUMENT":
            experience = EXPERIENCE_RE.match(line)
            willing = WILLING_RE.match(line)
            if experience is not None:
                facts.append({"kind": "EXPERIENCE", **experience.groupdict()})
            elif willing is not None:
                facts.append({"kind": "WILLINGNESS", **willing.groupdict()})
            else:
                raise RepresentationRejected("EXPERIENCE_LINE_UNPARSED")
        else:
            raise RepresentationRejected("UNKNOWN_PROJECTION_TYPE")
    return facts


def render_rep1_line(kind: str, fact: dict) -> str:
    activity = _activity(fact["activity"])
    if kind == "PERSONA_DOCUMENT":
        return f"活动是{activity}，参与方式是{_participation(fact['participation'])}。"
    if kind == "PREFERENCE_QUERY":
        strength = _strength(fact["strength"])
        return f"希望对方具备的活动是{activity}。记录强度是{strength}，不升格为其他强度，也不是已确认的共同参与意愿。"
    if fact["kind"] == "EXPERIENCE":
        return (
            f"活动是{activity}，参与方式是{_participation(fact['participation'])}，"
            f"动机是{_motivation(fact['motivation'])}。该动机只属于这个活动。"
        )
    if fact["kind"] == "WILLINGNESS":
        return f"已确认愿意参与的具体活动是{activity}。该确认不推广到其他活动，也不表示愿意与任意候选共同参与。"
    raise RepresentationRejected("FACT_NOT_RENDERED")


def render_rep1(kind: str, text: str, claim_refs: list[str]) -> dict:
    facts = parse_rep0(kind, text)
    lines = []
    fragments = []
    unsupported = 0
    polarity_changes = 0
    upgrades = 0
    for fact in facts:
        rendered = render_rep1_line(kind, fact)
        predicate = "ACTIVITY_INTENTION" if fact["kind"] == "WILLINGNESS" else ("PREFERS" if fact["kind"] == "PREFERENCE" else "ACTIVITY")
        refs = _claim_refs_for(claim_refs, predicate, fact["activity"])
        if not refs:
            unsupported += 1
        if "喜欢" in rendered or "性格" in rendered or "价值观" in rendered:
            unsupported += 1
        if fact.get("strength") == "SOFT" and "HARD" in rendered and "不升格" not in rendered:
            upgrades += 1
        if any(token in rendered for token in ("不参加", "拒绝", "不喜欢")) and fact["kind"] != "WILLINGNESS":
            polarity_changes += 1
        lines.append(rendered)
        fragments.append({
            "fact": fact,
            "rendered": rendered,
            "sourceClaimRefs": refs,
            "template": kind if fact["kind"] != "WILLINGNESS" else "WILLINGNESS",
        })
    if kind == "PERSONA_DOCUMENT":
        body = "活动画像。\n" + "\n".join(lines) + "\n以上只记录活动参与。不表示喜欢，不表示愿意与任意候选共同参与。"
    elif kind == "PREFERENCE_QUERY":
        body = "偏好查询。\n" + "\n".join(lines)
    else:
        body = "经历记录。\n" + "\n".join(lines)
    return {
        "representationVersion": REP1_VERSION,
        "templateVersion": REP1_VERSION,
        "renderedText": body,
        "renderedTextDigest": text_digest(body),
        "normalizedFacts": facts,
        "fragments": fragments,
        "factCoverage": 1.0 if facts and unsupported == 0 else (0.0 if not facts else (len(facts) - unsupported) / len(facts)),
        "unsupportedFactCount": unsupported,
        "polarityChanges": polarity_changes,
        "unconfirmedUpgrades": upgrades,
        "omittedRelativeToRep0": [],
        "publishesMatch": False,
    }


def rep2_activity_text(activity: str) -> str:
    return f"活动是{_activity(activity)}。"


def rep2_preference_text(activity: str, strength: str) -> str:
    return f"希望对方具备的活动是{_activity(activity)}。记录强度是{_strength(strength)}。"


def participation_relation(left: str | None, right: str | None) -> str:
    if left is None or right is None:
        return "MISSING"
    if left == right:
        return "SAME"
    pair = {left, right}
    if pair == {"DOES", "ATTENDS"}:
        return "COMPLEMENTARY_DOES_ATTENDS"
    return "DIFFERENT"


def motivation_relation(left: str | None, right: str | None) -> str:
    if left is None or right is None:
        return "MISSING"
    return "SAME" if left == right else "DIFFERENT"


def willingness_exact(left: set[str], right: set[str], activity: str | None) -> str:
    """Confirmed willingness is an exact fact. Similarity does not authorize it."""
    if activity is None:
        return "NOT_APPLICABLE"
    return "BOTH_CONFIRMED" if activity in left and activity in right else "NOT_BOTH_CONFIRMED"


def _prefix(owner_id: str, purpose: str) -> str:
    return f"{owner_id}-{purpose}-"


def compile_documents(documents: list[dict]) -> dict:
    """Render every frozen READY projection. A bad line stops the batch."""
    rep1 = []
    owners: dict[tuple, dict] = {}
    unsupported = 0
    polarity = 0
    upgrades = 0
    cross_purpose = 0
    ordered = sorted(documents, key=lambda doc: {"PERSONA_DOCUMENT": 0, "PREFERENCE_QUERY": 1, "EXPERIENCE_DOCUMENT": 2}.get(doc.get("projectionType"), 9))
    for doc in ordered:
        if doc.get("status") != "READY" or not doc.get("text"):
            continue
        rendered = render_rep1(doc["projectionType"], doc["text"], doc.get("claimRefs") or [])
        unsupported += rendered["unsupportedFactCount"]
        polarity += rendered["polarityChanges"]
        upgrades += rendered["unconfirmedUpgrades"]
        prefix = _prefix(doc["ownerId"], doc["purpose"])
        leaked = [ref for ref in doc.get("claimRefs") or [] if not ref.startswith(prefix)]
        cross_purpose += len(leaked)
        rep1.append({
            "ownerId": doc["ownerId"],
            "purpose": doc["purpose"],
            "projectionType": doc["projectionType"],
            "sourceProjectionDigest": doc["projectionDigest"],
            "sourceTextDigest": doc["textDigest"],
            "sourceClaimRefs": doc.get("claimRefs") or [],
            "evidenceRefs": doc.get("evidenceRefs") or [],
            "snapshotRevision": doc.get("snapshotRevision"),
            "sourceDigest": doc.get("sourceDigest"),
            "representationVersion": REP1_VERSION,
            "templateVersion": REP1_VERSION,
            "renderedText": rendered["renderedText"],
            "renderedTextDigest": rendered["renderedTextDigest"],
            "normalizedFacts": rendered["normalizedFacts"],
            "fragments": rendered["fragments"],
            "factCoverage": rendered["factCoverage"],
            "unsupportedFactCount": rendered["unsupportedFactCount"],
            "publishesMatch": False,
        })
        slot = owners.setdefault((doc["ownerId"], doc["purpose"]), {
            "ownerId": doc["ownerId"],
            "purpose": doc["purpose"],
            "sourceDigest": doc.get("sourceDigest"),
            "snapshotRevision": doc.get("snapshotRevision"),
            "activities": [],
            "preferences": [],
            "willing": [],
            "publishesMatch": False,
        })
        for fact in rendered["normalizedFacts"]:
            if doc["projectionType"] == "PERSONA_DOCUMENT":
                slot["activities"].append({
                    "activity": fact["activity"],
                    "participation": fact["participation"],
                    "motivation": None,
                    "text": rep2_activity_text(fact["activity"]),
                    "sourceClaimRefs": _claim_refs_for(doc.get("claimRefs") or [], "ACTIVITY", fact["activity"]),
                })
            elif doc["projectionType"] == "PREFERENCE_QUERY":
                slot["preferences"].append({
                    "activity": fact["activity"],
                    "strength": fact["strength"],
                    "text": rep2_preference_text(fact["activity"], fact["strength"]),
                    "sourceClaimRefs": _claim_refs_for(doc.get("claimRefs") or [], "PREFERS", fact["activity"]),
                })
            elif fact["kind"] == "EXPERIENCE":
                for activity in slot["activities"]:
                    if activity["activity"] == fact["activity"]:
                        if activity["motivation"] not in (None, fact["motivation"]) or activity["participation"] != fact["participation"]:
                            raise RepresentationRejected("ACTIVITY_FIELD_CONFLICT")
                        activity["motivation"] = fact["motivation"]
                        activity["experienceClaimRefs"] = _claim_refs_for(doc.get("claimRefs") or [], "ACTIVITY", fact["activity"])
            elif fact["kind"] == "WILLINGNESS":
                slot["willing"].append(fact["activity"])
    for slot in owners.values():
        slot["willing"] = sorted(set(slot["willing"]))
        for activity in slot["activities"]:
            activity["textDigest"] = text_digest(activity["text"])
        for preference in slot["preferences"]:
            preference["textDigest"] = text_digest(preference["text"])
    unique_rep1 = sorted({row["renderedTextDigest"] for row in rep1})
    unique_rep2 = sorted({
        item["textDigest"]
        for slot in owners.values()
        for item in slot["activities"] + slot["preferences"]
    })
    return {
        "rep1": rep1,
        "rep2": list(owners.values()),
        "unsupportedFactCount": unsupported,
        "polarityChanges": polarity,
        "unconfirmedUpgrades": upgrades,
        "crossPurposeLeaks": cross_purpose,
        "uniqueRep1Texts": len(unique_rep1),
        "uniqueRep2Texts": len(unique_rep2),
        "rep1Documents": len(rep1),
        "publishesMatch": False,
    }

