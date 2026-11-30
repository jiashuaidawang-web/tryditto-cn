"""B04-C02.2 L3 offline gates.

Fixture vectors in this file are not model outputs and are not sent anywhere.
"""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.embedding_openai_adapter import MODEL_REGISTRY, within_model_cosine, AdapterError  # noqa: E402
from relationship_b04.evaluation import judged_at_k  # noqa: E402
from relationship_b04.semantic_projection import ProjectionRejected, project_documents, project_owner_knowledge  # noqa: E402
from relationship_b04.semantic_retrieval import (  # noqa: E402
    RetrievalRejected,
    common_slice_recall,
    exact_rank,
    intersection_rank,
    pool_violations,
    reuse_problems,
    send_block_reasons,
    union_rank,
)
from tests.test_b04_c022_l11 import EVALUATED_AT, _claim, _owner  # noqa: E402


def _vector(model: str, score_axis: float, *, runtime: str = "runtime-a") -> dict:
    return {
        "modelContentIdentity": model,
        "apiModel": model,
        "runtimeConfigurationDigest": runtime,
        "embeddingDimension": 1024,
        "embedding": [score_axis, 0.0],
        "httpFixture": True,
        "notRealModelOutput": True,
    }


class ProjectionPreflightTests(unittest.TestCase):
    def test_negative_activity_is_not_rendered_as_participation(self) -> None:
        owner = _owner([
            _claim("ACTIVITY", "guitar", participation="DOES"),
            _claim("ACTIVITY", "smoking", polarity="MUST_NOT", participation="DOES"),
        ])
        documents = {item["projectionType"]: item for item in project_documents(owner, evaluated_at=EVALUATED_AT)}
        self.assertNotIn("smoking", documents["PERSONA_DOCUMENT"]["text"])
        self.assertNotIn("smoking", documents["EXPERIENCE_DOCUMENT"]["text"])
        reasons = [item["reason"] for item in documents["EXPERIENCE_DOCUMENT"]["excluded"]]
        self.assertIn("NEGATIVE_ACTIVITY_NOT_RENDERED", reasons)

    def test_unrecognized_epistemic_state_is_not_a_persona_fact(self) -> None:
        owner = _owner([_claim("ACTIVITY", "guitar", epistemicState="INFERRED", participation="DOES")])
        documents = {item["projectionType"]: item for item in project_documents(owner, evaluated_at=EVALUATED_AT)}
        self.assertEqual(documents["PERSONA_DOCUMENT"]["text"], "")
        self.assertEqual(documents["PERSONA_DOCUMENT"]["status"], "EMPTY")
        reasons = [item["reason"] for item in documents["PERSONA_DOCUMENT"]["excluded"]]
        self.assertIn("UNRECOGNIZED_EPISTEMIC", reasons)

    def test_declined_activity_is_not_treated_as_global_consent(self) -> None:
        owner = _owner([
            _claim("ACTIVITY", "guitar", participation="DOES"),
            _claim("ACTIVITY_INTENTION", "cooking", stance="DECLINED"),
            _claim("SHARED_INTENTION", "WILLING"),
            _claim("ACTIVITY_INTENTION", "hiking", stance="WILLING", confirmationState="UNCONFIRMED", epistemicState="UNKNOWN"),
            _claim("PREFERS", "live_shows", subject="SELF", polarity="PREFERS"),
        ])
        documents = {item["projectionType"]: item for item in project_documents(owner, evaluated_at=EVALUATED_AT)}
        experience = documents["EXPERIENCE_DOCUMENT"]["text"]
        self.assertIn("activity=guitar", experience)
        self.assertNotIn("cooking", experience)
        self.assertNotIn("hiking", experience)
        self.assertNotIn("willing=WILLING", experience)
        self.assertEqual(documents["PREFERENCE_QUERY"]["status"], "EMPTY")

    def test_owner_projection_rejects_a_pair_receipt(self) -> None:
        with self.assertRaises(ProjectionRejected) as rejected:
            project_owner_knowledge(_owner(), evaluated_at=EVALUATED_AT)
        self.assertEqual(rejected.exception.code, "PAIR_AUTHORIZATION_NOT_OWNER_KNOWLEDGE")

    def test_smoke_fixture_digest_is_unchanged(self) -> None:
        stored = json.loads((ROOT / "datasets/b04-c022/projection-fixtures.json").read_text(encoding="utf-8"))
        from relationship_b04.semantic_projection import fixed_projections

        self.assertEqual(stored, fixed_projections())


class RetrievalGateTests(unittest.TestCase):
    def test_runtime_change_breaks_reuse_and_same_input_can_be_reused(self) -> None:
        physical = {
            "modelContentIdentity": "content-l1",
            "runtimeConfigurationDigest": "runtime-a",
            "projectionType": "PERSONA_DOCUMENT",
            "textDigest": "abc",
            "instructionMode": "Q0",
            "tokenizerIdentity": "tokenizer-a",
            "authorizedPurposes": ["ROMANTIC_MATCH"],
        }
        same = dict(physical, purpose="ROMANTIC_MATCH")
        self.assertEqual(reuse_problems(same, physical), [])
        changed = dict(same, runtimeConfigurationDigest="runtime-b")
        self.assertIn("RUNTIME_CONFIGURATION_CHANGED", reuse_problems(changed, physical))
        other_model = dict(same, modelContentIdentity="content-l2")
        self.assertIn("CROSS_MODEL_REUSE", reuse_problems(other_model, physical))
        friendship = dict(same, purpose="FRIENDSHIP_MATCH")
        self.assertIn("PURPOSE_NOT_AUTHORIZED", reuse_problems(friendship, physical))
        stale = dict(physical, revoked=True)
        self.assertIn("STALE_AUTHORIZATION", reuse_problems(same, stale))

    def test_rank_ignores_nothing_but_score_and_candidate_id(self) -> None:
        ranked = exact_rank([
            {"candidateId": "b", "status": "SCORED", "score": 0.2},
            {"candidateId": "a", "status": "SCORED", "score": 0.2},
            {"candidateId": "c", "status": "EMPTY", "score": None},
        ])
        self.assertEqual([row["candidateId"] for row in ranked], ["a", "b"])
        with self.assertRaises(RetrievalRejected):
            exact_rank([{"candidateId": "a", "status": "SCORED", "score": 0.9, "judgment": "POSITIVE"}])

    def test_union_keeps_its_budget_and_intersection_can_be_short(self) -> None:
        forward = [
            {"candidateId": "a", "status": "SCORED", "score": 0.9},
            {"candidateId": "b", "status": "SCORED", "score": 0.2},
        ]
        reverse = [
            {"candidateId": "a", "status": "SCORED", "score": 0.4},
            {"candidateId": "c", "status": "EMPTY", "score": None},
        ]
        union = union_rank(forward, reverse, k=1)
        self.assertEqual(union["untruncatedSize"], 2)
        self.assertEqual(len(union["ranked"]), 1)
        self.assertFalse(union["budgetExpanded"])
        intersection = intersection_rank(forward, reverse, k=5)
        self.assertEqual(intersection["untruncatedSize"], 1)
        self.assertEqual(intersection["shortfall"], 4)
        self.assertFalse(intersection["padded"])

    def test_pool_and_cross_model_are_rejected(self) -> None:
        self.assertEqual(pool_violations([{"candidateId": "outside"}], {"inside"}), ["outside"])
        with self.assertRaises(RetrievalRejected):
            from relationship_b04.semantic_retrieval import assert_same_model
            assert_same_model(_vector("qwen", 1.0), _vector("bge", 1.0))
        with self.assertRaises(AdapterError):
            within_model_cosine(
                {"apiModel": "qwen3-embedding-0.6b", "embedding": [1.0, 0.0]},
                {"apiModel": "bge-m3", "embedding": [1.0, 0.0]},
            )

    def test_empty_positive_slice_is_zero_and_unjudged_is_not_negative(self) -> None:
        slices = [
            {"ranked": [], "judgments": {"a": "POSITIVE"}},
            {"ranked": ["a"], "judgments": {"a": "POSITIVE", "b": "UNJUDGED"}},
            {"ranked": ["z"], "judgments": {"z": "AMBIGUOUS"}},
        ]
        scored = common_slice_recall(slices, 5)
        self.assertEqual(scored["endToEndMacro"]["value"], 0.5)
        self.assertEqual(scored["emptyRankingsWithKnownPositive"], 1)
        self.assertEqual(scored["slicesWithoutKnownPositive"], 1)
        self.assertEqual(scored["conditionalMacro"]["averagedUsers"], 1)
        unjudged = judged_at_k(["b"], {"a": "POSITIVE", "b": "UNJUDGED"}, 5)
        self.assertEqual(unjudged["binaryJudgedPrecision"]["status"], "UNRESOLVED")
        self.assertEqual(unjudged["knownPositiveRecall"]["value"], 0.0)

    def test_send_stays_blocked_without_evidence_identity_and_key(self) -> None:
        self.assertEqual(MODEL_REGISTRY["L1"]["researchIdentityGate"], "ACCEPTED_WITH_LIMITATIONS")
        self.assertEqual(MODEL_REGISTRY["L2"]["researchIdentityGate"], "ACCEPTED_WITH_LIMITATIONS")
        self.assertEqual(MODEL_REGISTRY["L1"]["resolvedRevision"], "UNVERIFIED")
        self.assertEqual(MODEL_REGISTRY["L2"]["resolvedRevision"], "UNVERIFIED")
        self.assertEqual(MODEL_REGISTRY["L1"]["contentIdentityStatus"], "CONTENT_HASH_MATCHED")
        self.assertEqual(MODEL_REGISTRY["L1"]["poolingMethod"], "lasttoken")
        self.assertEqual(MODEL_REGISTRY["L2"]["poolingMethod"], "cls_token")
        self.assertTrue(MODEL_REGISTRY["L2"]["denseOnly"])
        self.assertFalse(MODEL_REGISTRY["L2"]["enabled"])
        evidence = json.loads((ROOT / "evidence/windows/WINDOWS-EMBEDDING-MODEL-IDENTITY.json").read_text(encoding="utf-8"))
        self.assertNotIn("Administrator", json.dumps(evidence))
        self.assertNotIn("PC-20261026BMPD", json.dumps(evidence))
        self.assertEqual(evidence["l1"]["modelWeightFiles"][0]["windowsLocalSha256"], MODEL_REGISTRY["L1"]["modelWeightManifestDigest"])
        self.assertEqual(evidence["l2"]["modelWeightFilesLoadedByService"][0]["windowsLocalSha256"], MODEL_REGISTRY["L2"]["modelWeightManifestDigest"])
        historical = json.loads((ROOT / "reports/B04-C02.2-L1.1-MODEL-IDENTITY.json").read_text(encoding="utf-8"))
        self.assertEqual(historical["status"], "UNVERIFIED")
        reasons = send_block_reasons(evidence_complete=False, key_present=False, token_precheck="TOKENIZER_UNAVAILABLE")
        self.assertIn("EVIDENCE_FILES_MISSING", reasons)
        self.assertIn("API_KEY_UNSET", reasons)
        self.assertIn("TOKEN_LENGTH_UNVERIFIED", reasons)

    def test_frozen_c021_bytes_match_the_manifest(self) -> None:
        manifest = json.loads((ROOT / "datasets/b04-c02.1/manifest.json").read_text(encoding="utf-8"))
        for artifact in manifest["artifacts"]:
            path = ROOT.parents[2] / artifact["path"]
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, artifact["sha256"], artifact["path"])
