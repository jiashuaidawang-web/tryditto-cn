"""B04-C02.2 L1.1 projection gate and embedding transport.

HTTP responses in this file are test fixtures. They are not model calls.
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.eligibility import research_receipt  # noqa: E402
import ssl

from relationship_b04.embedding_openai_adapter import (  # noqa: E402
    API_MODEL,
    APPROVED_ENDPOINT,
    MAX_ENCODED_TEXTS,
    MAX_EMBEDDING_REQUESTS,
    NORMALIZATION_TOLERANCE,
    REPEAT_COSINE_MIN,
    REPEAT_MAX_ABS_ERROR,
    SINGLE_TEXT,
    AdapterError,
    CallBudget,
    _RefuseRedirect,
    auth_probe,
    embedding_block_reason,
    execute_frozen_plan,
    frozen_embedding_plan,
    verified_ssl_context,
    get_health,
    parse_embedding_response,
    post_embeddings,
    write_assets,
)
from relationship_b04.knowledge import (  # noqa: E402
    claim_content_digest,
    claim_evidence_binding,
    evidence_digest,
)
from relationship_b04.semantic_projection import (  # noqa: E402
    PERSONA_SCOPE,
    ProjectionRejected,
    fixed_bundles,
    fixed_projections,
    project_documents,
)
from relationship_b04.snapshot import build_research_snapshot, refresh_snapshot_digest  # noqa: E402

EVALUATED_AT = "2026-11-30T12:00:00"
AS_OF = "2026-11-30T00:00:00"
EXPIRES_AT = "2026-12-31T00:00:00"
OWNER = "c022-formal-owner"


def _claim(predicate: str, obj: str, **extra) -> tuple[dict, dict]:
    subject = extra.pop("subject", "SELF")
    claim_id = extra.pop("claim_id", f"{OWNER}-{predicate}-{obj}-{subject}")
    evidence_id = claim_id + "-evidence"
    claim = {
        "claimId": claim_id,
        "ownerId": extra.pop("ownerId", OWNER),
        "subject": subject,
        "dimension": extra.pop("dimension", "EXPERIENCE"),
        "predicate": predicate,
        "object": obj,
        "polarity": extra.pop("polarity", "IS"),
        "epistemicState": extra.pop("epistemicState", "OBSERVED"),
        "confirmationState": extra.pop("confirmationState", "USER_CONFIRMED"),
        "critical": False,
        "strength": extra.pop("strength", "FACT"),
        "participation": extra.pop("participation", None),
        "motivation": extra.pop("motivation", None),
        "stance": extra.pop("stance", None),
        "allowedPurposes": extra.pop("allowedPurposes", ["ROMANTIC_MATCH"]),
        "provenance": extra.pop("provenance", "REVIEWED_SYNTHETIC"),
        "evidenceRefs": [evidence_id],
        "scope": {"kind": "SELF_REPORT", "purpose": "ROMANTIC_MATCH"},
    }
    evidence = {
        "evidenceId": evidence_id,
        "ownerId": claim["ownerId"],
        "role": "OWNER_REQUIREMENT",
        "sourceType": "REVIEWED_SYNTHETIC",
        "ref": claim_id,
    }
    return claim, evidence


def _owner(pairs: list[tuple[dict, dict]] | None = None) -> dict:
    if pairs is None:
        pairs = [
            _claim("ACTIVITY", "guitar", participation="DOES", motivation="CRAFT"),
            _claim("PREFERS", "live_shows", subject="PARTNER", polarity="PREFERS", strength="SOFT", dimension="TASTE"),
            _claim("PREFERS", "smoking", subject="PARTNER", polarity="MUST_NOT", strength="HARD", dimension="TASTE"),
            _claim("PREFERS", "photography", subject="SELF", polarity="PREFERS", strength="SOFT", dimension="TASTE"),
            _claim("ACTIVITY_INTENTION", "guitar", stance="WILLING"),
            _claim("ACTIVITY_INTENTION", "cooking", stance="DECLINED"),
            _claim("ACTIVITY", "drums", subject="PARTNER", participation="DOES"),
            _claim("HARD_BOUNDARY", "SECRET_BOUNDARY", polarity="MUST_NOT", dimension="BOUNDARY", strength="HARD"),
        ]
    claims = [claim for claim, _ in pairs]
    evidence = [item for _, item in pairs]
    evidence_by_id = {item["evidenceId"]: item for item in evidence}
    snapshot_claims = []
    for claim in claims:
        binding = claim_evidence_binding(claim, evidence_by_id)
        if binding is None:
            raise AssertionError("evidence binding missing")
        snapshot_claims.append({
            "claimId": claim["claimId"],
            "ownerId": OWNER,
            "objectCode": claim["predicate"],
            "verification": "REVIEWED",
            "provenance": "REVIEWED_SYNTHETIC",
            "contentDigest": claim_content_digest(claim),
            "evidenceDigest": evidence_digest(claim["evidenceRefs"]),
            "evidenceContentDigest": binding,
        })
    snapshot = build_research_snapshot(
        owner_id=OWNER,
        snapshot_revision="b04-c022-l11-formal",
        purpose="ROMANTIC_MATCH",
        as_of=AS_OF,
        expires_at=EXPIRES_AT,
        provenance="REVIEWED_SYNTHETIC",
        claims=snapshot_claims,
        evidence_refs=[{"ref": item["ref"], "ownerId": OWNER, "role": item["role"]} for item in evidence],
    )
    snapshot["eligibilityReceipt"]["consentState"] = snapshot["eligibilityReceipt"]["consentKind"]
    refresh_snapshot_digest(snapshot)
    receipt = research_receipt(
        {"pairId": "c022-formal-pair", "ownerId": OWNER, "candidateId": "c022-formal-other", "purpose": "ROMANTIC_MATCH"},
        as_of=AS_OF,
        expires_at=EXPIRES_AT,
    )
    receipt["snapshotRevision"] = snapshot["snapshotRevision"]
    receipt["boundSnapshotDigest"] = snapshot["sourceDigest"]
    return {
        "ownerId": OWNER,
        "purpose": "ROMANTIC_MATCH",
        "knowledgeVersion": "b04-c02.1",
        "snapshotRevision": snapshot["snapshotRevision"],
        "sourceDigest": snapshot["sourceDigest"],
        "permittedClaimRefs": [record["claimId"] for record in snapshot["authorizedResearchClaims"]],
        "claimProvenance": "REVIEWED_SYNTHETIC",
        "knowledgeView": {"claims": claims, "evidence": evidence, "ok": True},
        "snapshot": snapshot,
        "eligibilityReceipt": receipt,
        "candidateId": "c022-formal-other",
        "pairId": "c022-formal-pair",
        "account": {"ownerId": OWNER, "adult": True, "status": "ACTIVE", "consent": "ACTIVE", "blocklist": []},
        "asOf": AS_OF,
        "expiresAt": EXPIRES_AT,
    }


def _rebind(owner: dict) -> None:
    evidence_by_id = {item["evidenceId"]: item for item in owner["knowledgeView"]["evidence"]}
    by_id = {claim["claimId"]: claim for claim in owner["knowledgeView"]["claims"]}
    for record in owner["snapshot"]["authorizedResearchClaims"]:
        claim = by_id[record["claimId"]]
        record["contentDigest"] = claim_content_digest(claim)
        record["evidenceDigest"] = evidence_digest(claim["evidenceRefs"])
        record["evidenceContentDigest"] = claim_evidence_binding(claim, evidence_by_id)
        record["objectCode"] = claim["predicate"]
    refresh_snapshot_digest(owner["snapshot"])
    owner["sourceDigest"] = owner["snapshot"]["sourceDigest"]
    owner["eligibilityReceipt"]["boundSnapshotDigest"] = owner["snapshot"]["sourceDigest"]


def _unit(index: int = 0, dimension: int = 1024) -> list[float]:
    return [1.0 if position == index else 0.0 for position in range(dimension)]


def _body(texts: list[str], *, model: str = API_MODEL, mutate=None) -> bytes:
    data = [{"index": index, "embedding": _unit(index)} for index, _ in enumerate(texts)]
    if mutate is not None:
        data = mutate(data)
    return json.dumps({"model": model, "data": data, "usage": {"prompt_tokens": len(texts)}}).encode("utf-8")


class FormalProjectionTests(unittest.TestCase):
    def test_verified_owner_keeps_direction_and_drops_negative_preference(self) -> None:
        documents = project_documents(_owner(), evaluated_at=EVALUATED_AT)
        by_type = {document["projectionType"]: document for document in documents}
        persona = by_type["PERSONA_DOCUMENT"]
        preference = by_type["PREFERENCE_QUERY"]
        experience = by_type["EXPERIENCE_DOCUMENT"]
        self.assertEqual(persona["personaScope"], PERSONA_SCOPE)
        self.assertEqual(persona["text"], "activity=guitar; participation=DOES")
        self.assertNotIn("drums", persona["text"])
        self.assertEqual(preference["text"], "prefers=live_shows; strength=SOFT")
        self.assertNotIn("smoking", preference["text"])
        self.assertNotIn("photography", preference["text"])
        self.assertIn("activity=guitar", experience["text"])
        self.assertIn("willing=guitar", experience["text"])
        self.assertNotIn("cooking", experience["text"])
        self.assertNotIn("drums", experience["text"])
        self.assertNotIn("SECRET_BOUNDARY", "\n".join(document["text"] for document in documents))
        self.assertTrue(all(document["formalProjection"] is True and document["publishesMatch"] is False for document in documents))
        self.assertTrue(all(document["embedAllowed"] for document in documents))

    def test_forged_ok_and_unknown_authorization_are_rejected(self) -> None:
        with self.assertRaises(ProjectionRejected) as forged:
            project_documents(fixed_bundles()[0], evaluated_at=EVALUATED_AT)
        self.assertEqual(forged.exception.code, "FORGED_VERIFICATION_VIEW")
        cases = {
            "consent-missing": lambda owner: owner["eligibilityReceipt"].pop("consentState"),
            "consent-unknown": lambda owner: owner["eligibilityReceipt"].__setitem__("consentState", "UNKNOWN"),
            "consent-blocked": lambda owner: owner["account"].__setitem__("consent", "BLOCKED"),
            "consent-unrecognized": lambda owner: owner["eligibilityReceipt"].__setitem__("consentState", "MAYBE"),
            "receipt-missing": lambda owner: owner["eligibilityReceipt"].pop("status"),
            "receipt-unknown": lambda owner: owner["eligibilityReceipt"].__setitem__("status", "UNKNOWN"),
            "receipt-blocked": lambda owner: owner["eligibilityReceipt"].__setitem__("status", "BLOCKED"),
            "receipt-unrecognized": lambda owner: owner["eligibilityReceipt"].__setitem__("status", "MAYBE"),
        }
        expected = {
            "consent-missing": "CONSENT_STATE_MISSING",
            "consent-unknown": "CONSENT_STATE_UNKNOWN",
            "consent-blocked": "CONSENT_STATE_BLOCKED",
            "consent-unrecognized": "CONSENT_STATE_UNRECOGNIZED",
            "receipt-missing": "RECEIPT_STATUS_MISSING",
            "receipt-unknown": "RECEIPT_STATUS_UNKNOWN",
            "receipt-blocked": "RECEIPT_STATUS_BLOCKED",
            "receipt-unrecognized": "RECEIPT_STATUS_UNRECOGNIZED",
        }
        for name, mutate in cases.items():
            owner = _owner()
            mutate(owner)
            with self.assertRaises(ProjectionRejected) as rejected:
                project_documents(owner, evaluated_at=EVALUATED_AT)
            self.assertEqual(rejected.exception.code, expected[name], name)

    def test_time_revision_digest_and_cross_scope_fail(self) -> None:
        future = _owner()
        with self.assertRaises(ProjectionRejected) as not_yet:
            project_documents(future, evaluated_at="2026-11-01T00:00:00")
        self.assertEqual(not_yet.exception.code, "RECEIPT_NOT_YET_EFFECTIVE")
        expired = _owner()
        with self.assertRaises(ProjectionRejected) as ended:
            project_documents(expired, evaluated_at="2027-01-01T00:00:00")
        self.assertEqual(ended.exception.code, "RECEIPT_EXPIRED")
        revised = _owner()
        revised["snapshotRevision"] = "other-revision"
        with self.assertRaises(ProjectionRejected) as mismatch:
            project_documents(revised, evaluated_at=EVALUATED_AT)
        self.assertEqual(mismatch.exception.code, "SNAPSHOT_REVISION_MISMATCH")
        tampered = _owner()
        tampered["knowledgeView"]["claims"][0]["object"] = "tampered-activity"
        with self.assertRaises(ProjectionRejected) as digest:
            project_documents(tampered, evaluated_at=EVALUATED_AT)
        self.assertIn("KNOWLEDGE_CONTENT_MISMATCH", digest.exception.problems)
        foreign = _owner()
        foreign["knowledgeView"]["claims"][0]["ownerId"] = "someone-else"
        with self.assertRaises(ProjectionRejected) as cross_user:
            project_documents(foreign, evaluated_at=EVALUATED_AT)
        self.assertIn("CROSS_USER_EVIDENCE", cross_user.exception.problems)
        purpose = _owner()
        purpose["knowledgeView"]["claims"][1]["allowedPurposes"] = ["FRIENDSHIP_MATCH"]
        _rebind(purpose)
        with self.assertRaises(ProjectionRejected) as cross_purpose:
            project_documents(purpose, evaluated_at=EVALUATED_AT)
        self.assertEqual(cross_purpose.exception.code, "PURPOSE_NOT_AUTHORIZED")
        evidence = _owner()
        evidence["knowledgeView"]["evidence"][0]["ownerId"] = "someone-else"
        with self.assertRaises(ProjectionRejected) as unauthorized:
            project_documents(evidence, evaluated_at=EVALUATED_AT)
        self.assertIn("CROSS_USER_EVIDENCE", unauthorized.exception.problems)
        self.assertTrue(
            "EVIDENCE_CONTENT_MISMATCH" in unauthorized.exception.problems
            or "EVIDENCE_MISMATCH" in unauthorized.exception.problems
        )
        version = _owner()
        version["knowledgeVersion"] = "other"
        with self.assertRaises(ProjectionRejected) as version_error:
            project_documents(version, evaluated_at=EVALUATED_AT)
        self.assertEqual(version_error.exception.code, "KNOWLEDGE_VERSION_MISMATCH")

    def test_outer_direction_receipt_is_bound_to_the_snapshot(self) -> None:
        cases = {
            "candidate": ("candidateId", "other-candidate", "RECEIPT_INVALID"),
            "pair": ("pairId", "other-pair", "RECEIPT_INVALID"),
            "not-yet": ("asOf", "2026-12-01T00:00:00", "RECEIPT_NOT_YET_EFFECTIVE"),
            "expired": ("expiresAt", "2026-11-01T00:00:00", "RECEIPT_EXPIRED"),
            "revision": ("snapshotRevision", "other-revision", "RECEIPT_SNAPSHOT_REVISION_MISMATCH"),
            "digest": ("boundSnapshotDigest", "0" * 64, "RECEIPT_SNAPSHOT_DIGEST_MISMATCH"),
            "version": ("policyVersion", "other-policy", "RECEIPT_VERSION_MISMATCH"),
            "provenance": ("provenance", "UNKNOWN", "RECEIPT_PROVENANCE_UNKNOWN"),
        }
        for name, (field, value, code) in cases.items():
            owner = _owner()
            owner["eligibilityReceipt"][field] = value
            with self.assertRaises(ProjectionRejected) as rejected:
                project_documents(owner, evaluated_at=EVALUATED_AT)
            self.assertIn(code, rejected.exception.problems, name)
        disagreed = _owner()
        disagreed["eligibilityReceipt"]["provenance"] = "DETERMINISTIC_QUESTIONNAIRE"
        disagreed["eligibilityReceipt"]["consentState"] = "DETERMINISTIC_QUESTIONNAIRE"
        with self.assertRaises(ProjectionRejected) as conflict:
            project_documents(disagreed, evaluated_at=EVALUATED_AT)
        self.assertIn("RECEIPT_SNAPSHOT_PROVENANCE_CONFLICT", conflict.exception.problems)

    def test_smoke_fixtures_remain_isolated(self) -> None:
        stored = json.loads((ROOT / "datasets/b04-c022/projection-fixtures.json").read_text(encoding="utf-8"))
        self.assertEqual(stored, fixed_projections())
        formal = project_documents(_owner(), evaluated_at=EVALUATED_AT)
        frozen = {document["projectionDigest"] for document in stored["documents"]}
        self.assertTrue(frozen.isdisjoint(document["projectionDigest"] for document in formal))


class TransportTests(unittest.TestCase):
    def _post(self, texts, *, status=200, body=None, **kwargs):
        calls = []

        def transport(method, url, payload, headers, timeout):
            calls.append({"method": method, "url": url, "body": payload, "headers": dict(headers)})
            if body is not None:
                return status, body
            return status, _body(texts)

        budget = kwargs.pop("budget", CallBudget())
        try:
            result = post_embeddings(
                texts,
                endpoint=kwargs.pop("endpoint", APPROVED_ENDPOINT),
                token=kwargs.pop("token", "test-token"),
                send_enabled=kwargs.pop("send_enabled", True),
                budget=budget,
                transport=transport,
                allow_network=False,
                **kwargs,
            )
        except AdapterError:
            return calls, budget, None
        return calls, budget, result

    def test_plan_stays_inside_the_budget_and_uses_only_approved_text(self) -> None:
        plan = frozen_embedding_plan()
        texts = [text for step in plan for text in step["texts"]]
        self.assertEqual(len(plan), 5)
        self.assertEqual(len(texts), 16)
        self.assertLessEqual(len(plan), MAX_EMBEDDING_REQUESTS)
        self.assertLessEqual(len(texts), MAX_ENCODED_TEXTS)
        self.assertEqual(NORMALIZATION_TOLERANCE, 1e-3)
        self.assertEqual(REPEAT_COSINE_MIN, 0.9999)
        self.assertEqual(REPEAT_MAX_ABS_ERROR, 1e-3)
        self.assertNotIn("", texts)
        self.assertEqual(SINGLE_TEXT, "你好，这是一段测试文本。")
        self.assertEqual(plan[0]["id"], "L1-T03")

    def test_send_gate_rejects_before_transport(self) -> None:
        calls, _, result = self._post([SINGLE_TEXT], send_enabled=False)
        self.assertEqual(calls, [])
        self.assertIsNone(result)
        calls, _, result = self._post([SINGLE_TEXT], endpoint="https://other.example/v1")
        self.assertEqual(calls, [])
        self.assertIsNone(result)
        calls, _, result = self._post([SINGLE_TEXT], token="")
        self.assertEqual(calls, [])
        self.assertIsNone(result)
        calls, _, result = self._post(["这不是本轮批准文本"])
        self.assertEqual(calls, [])
        self.assertIsNone(result)
        budget = CallBudget(max_requests=0)
        reason = embedding_block_reason(
            [SINGLE_TEXT],
            endpoint=APPROVED_ENDPOINT,
            token="test-token",
            send_enabled=True,
            model=API_MODEL,
            phase_a_enabled=False,
            l2_blocked=True,
            budget=budget,
        )
        self.assertEqual(reason, "BUDGET_EXCEEDED")
        calls, _, result = self._post([SINGLE_TEXT], phase_a_enabled=True)
        self.assertEqual(calls, [])
        self.assertIsNone(result)
        calls, _, result = self._post([SINGLE_TEXT], l2_blocked=False)
        self.assertEqual(calls, [])
        self.assertIsNone(result)
        with self.assertRaises(AdapterError) as blocked:
            post_embeddings(
                [SINGLE_TEXT],
                endpoint=APPROVED_ENDPOINT,
                token="test-token",
                send_enabled=True,
                budget=CallBudget(),
                allow_network=False,
            )
        self.assertEqual(blocked.exception.code, "NETWORK_NOT_AUTHORIZED")

    def test_response_failures_do_not_invent_vectors(self) -> None:
        failures = {
            "timeout": TimeoutError(),
            "401": (401, b'{"error":"no"}'),
            "500": (500, b'{"error":"down"}'),
            "text": (200, b"not-json"),
            "model": (200, _body([SINGLE_TEXT], model="other-model")),
            "missing": (200, _body([SINGLE_TEXT], mutate=lambda data: [{"index": 0}])),
            "duplicate": (200, _body([SINGLE_TEXT, SINGLE_TEXT], mutate=lambda data: [{"index": 0, "embedding": _unit()}, {"index": 0, "embedding": _unit(1)}])),
            "gap": (200, _body([SINGLE_TEXT, SINGLE_TEXT], mutate=lambda data: [{"index": 0, "embedding": _unit()}, {"index": 2, "embedding": _unit(1)}])),
            "count": (200, _body([SINGLE_TEXT])),
            "dimension": (200, _body([SINGLE_TEXT], mutate=lambda data: [{"index": 0, "embedding": [1.0, 0.0, 0.0]}])),
            "nan": (200, _body([SINGLE_TEXT], mutate=lambda data: [{"index": 0, "embedding": [math.nan, *([0.0] * 1023)]}])),
            "bool": (200, _body([SINGLE_TEXT], mutate=lambda data: [{"index": 0, "embedding": [True, *([0.0] * 1023)]}])),
        }
        expected = {
            "timeout": "REQUEST_TIMEOUT",
            "401": "HTTP_401",
            "500": "HTTP_500",
            "text": "RESPONSE_NOT_JSON",
            "model": "RESPONSE_MODEL_MISMATCH",
            "missing": "EMBEDDING_MISSING",
            "duplicate": "INDEX_DUPLICATE",
            "gap": "INDEX_MISSING",
            "count": "VECTOR_COUNT_MISMATCH",
            "dimension": "DIMENSION_MISMATCH",
            "nan": "VECTOR_NAN",
            "bool": "VECTOR_NOT_NUMERIC",
        }
        for name, scripted in failures.items():
            def transport(method, url, payload, headers, timeout, scripted=scripted):
                if isinstance(scripted, Exception):
                    raise scripted
                return scripted

            texts = [SINGLE_TEXT, SINGLE_TEXT] if name in {"duplicate", "gap"} else [SINGLE_TEXT]
            if name == "count":
                texts = [SINGLE_TEXT, SINGLE_TEXT]
            with self.assertRaises(AdapterError) as error:
                post_embeddings(
                    texts,
                    endpoint=APPROVED_ENDPOINT,
                    token="test-token",
                    send_enabled=True,
                    budget=CallBudget(),
                    transport=transport,
                )
            self.assertEqual(error.exception.code, expected[name], name)
            self.assertNotIn("embedding", error.exception.code)

    def test_non_unit_vector_is_kept_raw_and_identity_stays_unverified(self) -> None:
        raw = [2.0] * 1024

        def transport(method, url, payload, headers, timeout):
            body = json.loads(payload)
            self.assertEqual(set(body), {"model", "input"})
            self.assertNotIn("Authorization", json.dumps(body))
            return 200, json.dumps({
                "model": API_MODEL,
                "data": [{"index": 1, "embedding": _unit(1)}, {"index": 0, "embedding": raw}],
            }).encode("utf-8")

        result = post_embeddings(
            [SINGLE_TEXT, SINGLE_TEXT],
            endpoint=APPROVED_ENDPOINT,
            token="test-token",
            send_enabled=True,
            budget=CallBudget(),
            transport=transport,
        )
        self.assertEqual(result["vectors"][0]["embedding"], raw)
        self.assertEqual(result["vectors"][0]["normalizationStatus"], "NOT_NATIVE_UNIT")
        self.assertEqual(result["vectors"][1]["responseIndex"], 1)
        self.assertEqual(result["modelIdentityStatus"], "UNVERIFIED")
        self.assertFalse(result["countsAsRealCall"])
        self.assertTrue(result["httpFixture"])
        self.assertNotIn("test-token", json.dumps(result))

    def test_tls_context_keeps_certificate_verification(self) -> None:
        context = verified_ssl_context()
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_redirect_handler_refuses_another_host(self) -> None:
        with self.assertRaises(AdapterError) as refused:
            _RefuseRedirect().redirect_request(None, None, 302, "found", {}, "https://other.example/v1/embeddings")
        self.assertEqual(refused.exception.code, "REDIRECT_BLOCKED")

    def test_scripted_plan_is_not_a_real_call(self) -> None:
        def vector_for(text: str) -> list[float]:
            return _unit(sum(ord(char) for char in text) % 1024)

        def transport(method, url, payload, headers, timeout):
            if method == "GET":
                return 200, b'{"status":"ok","model":"not-a-weight-proof"}'
            if "Authorization" not in headers or headers["Authorization"] != "Bearer test-token":
                return 401, b'{"error":"unauthorized"}'
            texts = json.loads(payload)["input"]
            data = [{"index": index, "embedding": vector_for(text)} for index, text in enumerate(texts)]
            return 200, json.dumps({"model": API_MODEL, "data": data, "usage": {"prompt_tokens": 4}}).encode("utf-8")

        budget = CallBudget()
        result = execute_frozen_plan(
            transport=transport,
            endpoint=APPROVED_ENDPOINT,
            token="test-token",
            send_enabled=True,
            budget=budget,
        )
        self.assertIsNone(result["stopped"])
        self.assertTrue(result["httpFixture"])
        self.assertEqual(result["counts"]["realEmbeddingRequests"], 5)
        self.assertEqual(result["counts"]["encodedTexts"], 16)
        self.assertEqual(result["counts"]["healthChecks"], 1)
        self.assertEqual(result["counts"]["authNegativeRequests"], 2)
        self.assertEqual(result["counts"]["thirdPartyCloudModelRequests"], 0)
        self.assertTrue(all(row["countsAsRealCall"] is False for row in result["vectors"]))
        self.assertEqual(result["gates"]["modelIdentity"], "UNVERIFIED")
        self.assertEqual(result["gates"]["normalization"], "PASS")
        self.assertEqual(result["gates"]["stability"], "PASS")
        self.assertEqual(result["gates"]["overall"], "PARTIAL")
        self.assertEqual(result["similarity"]["labels"], ["A1", "A2", "A3", "B1", "C1", "D1"])
        self.assertEqual(len(result["similarity"]["cosine"]), 6)
        self.assertFalse(result["fixtureCheck"]["emptyTextSent"])
        self.assertEqual(result["fixtureCheck"]["indexes"], list(range(7)))
        with self.assertRaises(AdapterError):
            write_assets(result, dataset_dir=ROOT / "datasets/b04-c022/l1.1", report_dir=ROOT / "reports")
        self.assertNotIn("test-token", json.dumps(result["auth"]))

    def test_health_and_auth_use_the_injected_fixture(self) -> None:
        def transport(method, url, payload, headers, timeout):
            if method == "GET":
                return 200, b'{"status":"ok"}'
            return 401, b'{"error":"unauthorized"}'

        budget = CallBudget()
        health = get_health(endpoint=APPROVED_ENDPOINT, send_enabled=True, budget=budget, transport=transport)
        missing = auth_probe(mode="missing", endpoint=APPROVED_ENDPOINT, token="test-token", send_enabled=True, budget=budget, transport=transport)
        self.assertEqual(health["httpStatus"], 200)
        self.assertEqual(missing["httpStatus"], 401)
        self.assertFalse(missing["vectorRetained"])
        self.assertEqual(budget.embedding_requests, 0)
        parsed = parse_embedding_response(_body([SINGLE_TEXT]), [SINGLE_TEXT])
        self.assertEqual(parsed["modelIdentityStatus"], "UNVERIFIED")


class RegistryTests(unittest.TestCase):
    def test_slots_do_not_share_a_model_or_a_budget(self) -> None:
        from relationship_b04.embedding_openai_adapter import (
            L2_API_MODEL,
            MODEL_REGISTRY,
            execute_l21_smoke,
            l21_request_plan,
            within_model_cosine,
        )
        from relationship_b04.evaluation import end_to_end_known_positive_recall, judged_at_k

        self.assertFalse(MODEL_REGISTRY["L1"]["enabled"])
        self.assertFalse(MODEL_REGISTRY["L2"]["enabled"])
        self.assertNotEqual(MODEL_REGISTRY["L1"]["apiModelId"], MODEL_REGISTRY["L2"]["apiModelId"])
        plan = l21_request_plan()
        self.assertEqual(sum(1 for step in plan if step["slot"] == "L2"), 5)
        self.assertEqual(sum(len(step["texts"]) for step in plan if step["slot"] == "L2"), 16)
        self.assertEqual([step["id"] for step in plan if step["slot"] == "L1"], ["L1-CONTINUITY"])
        calls, _, result = TransportTests()._post([SINGLE_TEXT], model=L2_API_MODEL, slot="L1")
        self.assertEqual(calls, [])
        self.assertIsNone(result)

        def transport(method, url, payload, headers, timeout):
            if method == "GET" and url.endswith("/health"):
                return 200, b'{"status":"ok","models":["qwen3-embedding-0.6b","bge-m3"]}'
            if method == "GET" and url.endswith("/research/model-info"):
                return 404, b'{"error":"not found"}'
            if "Authorization" not in headers or headers["Authorization"] != "Bearer test-token":
                return 401, b'{"error":"unauthorized"}'
            body = json.loads(payload)
            self.assertIn(body["model"], {"qwen3-embedding-0.6b", "bge-m3"})
            self.assertEqual(set(body), {"model", "input"})
            data = []
            for index, text in enumerate(body["input"]):
                data.append({"index": index, "embedding": _unit(sum(ord(char) for char in body["model"] + text) % 1024)})
            return 200, json.dumps({"model": body["model"], "data": data}).encode("utf-8")

        l1_budget = CallBudget()
        l2_budget = CallBudget()
        smoke = execute_l21_smoke(
            transport=transport,
            endpoint=APPROVED_ENDPOINT,
            token="test-token",
            l1_send_enabled=True,
            l2_send_enabled=True,
            l1_budget=l1_budget,
            l2_budget=l2_budget,
        )
        self.assertIsNone(smoke["stopped"])
        self.assertEqual(l2_budget.embedding_requests, 5)
        self.assertEqual(l2_budget.encoded_texts, 16)
        self.assertEqual(l1_budget.embedding_requests, 1)
        self.assertEqual(l1_budget.encoded_texts, 1)
        self.assertEqual(smoke["counts"]["thirdPartyCloudModelRequests"], 0)
        self.assertEqual(smoke["gates"]["l2ModelIdentity"], "UNVERIFIED")
        self.assertEqual(smoke["gates"]["formalC2"], "NOT_RUN")
        self.assertTrue(smoke["similarity"]["notCrossModel"])
        self.assertFalse(smoke["l1Continuity"]["historicalVectorsReassigned"])
        left = smoke["vectors"][0]
        right = next(row for row in smoke["vectors"] if row["slot"] != left["slot"])
        with self.assertRaises(AdapterError) as mixed:
            within_model_cosine(left, right)
        self.assertEqual(mixed.exception.code, "CROSS_MODEL_COSINE_FORBIDDEN")
        dense = _body([SINGLE_TEXT])
        parsed = json.loads(dense)
        parsed["colbert_vecs"] = [[0.1]]
        with self.assertRaises(AdapterError) as nondense:
            parse_embedding_response(json.dumps(parsed).encode("utf-8"), [SINGLE_TEXT])
        self.assertEqual(nondense.exception.code, "NON_DENSE_OUTPUT")
        empty = judged_at_k([], {"a": "POSITIVE"}, 5)
        self.assertEqual(empty["reason"], "empty ranking")
        ended = end_to_end_known_positive_recall([], {"a": "POSITIVE"}, 5)
        self.assertEqual(ended["status"], "OK")
        self.assertEqual(ended["value"], 0.0)
