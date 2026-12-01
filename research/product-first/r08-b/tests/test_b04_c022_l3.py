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

from relationship_b04.embedding_openai_adapter import (  # noqa: E402
    APPROVED_ENDPOINT,
    MODEL_REGISTRY,
    AdapterError,
    CallBudget,
    post_l3_embeddings,
    within_model_cosine,
)
from relationship_b04.l3_execute import batches, continuity_passes  # noqa: E402
from relationship_b04.evaluation import complete_precision_scope, judged_at_k  # noqa: E402
from relationship_b04.semantic_projection import ProjectionRejected, project_documents, project_owner_knowledge  # noqa: E402
from relationship_b04.semantic_projection import (  # noqa: E402
    FORMAL_SELECTOR_VERSION,
    fixed_projections,
    projection_selector_distinction,
)
from relationship_b04.semantic_retrieval import (  # noqa: E402
    RetrievalRejected,
    build_offline_record,
    common_slice_recall,
    dual_score_rank,
    exact_rank,
    intersection_rank,
    mutual_top_k,
    reciprocal_owner_top_k,
    pool_violations,
    reuse_problems,
    send_block_reasons,
    token_precheck_status,
    union_rank,
    write_offline_assets,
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
        stamped = dict(same, formalSelectorVersion="b04-c022-formal-selector-0.2")
        self.assertIn("SELECTOR_VERSION_MISMATCH", reuse_problems(stamped, physical))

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
        dual = dual_score_rank(forward, reverse, k=5)
        self.assertEqual(dual["untruncatedSize"], 1)
        self.assertEqual(dual["ranked"][0]["score"], 0.65)
        self.assertFalse(dual["zeroFilled"])
        mutual = mutual_top_k(forward, reverse, k=5)
        self.assertEqual(mutual["definition"], "R3-LOCAL-DIRECTION-PREFIX-INTERSECTION")
        self.assertEqual([row["candidateId"] for row in mutual["ranked"]], ["a"])
        self.assertFalse(mutual["padded"])
        local_forward = [
            {"candidateId": "B", "status": "SCORED", "score": 0.9},
            {"candidateId": "C", "status": "SCORED", "score": 0.8},
        ]
        local_reverse = [{"candidateId": "B", "status": "SCORED", "score": 0.7}]
        local = mutual_top_k(local_forward, local_reverse, k=2)
        reciprocal = reciprocal_owner_top_k(
            {"A": ["B", "C"], "B": ["D"], "C": ["A"]},
            k=2,
            purpose="ROMANTIC_MATCH",
            base_strategy="R2-FORWARD",
        )
        self.assertEqual([row["candidateId"] for row in local["ranked"]], ["B"])
        self.assertEqual([row["candidateId"] for row in reciprocal["owners"]["A"]], ["C"])
        self.assertEqual(reciprocal["owners"]["A"][0]["ownerRank"], 2)
        self.assertEqual(reciprocal["owners"]["A"][0]["reciprocalRank"], 1)
        self.assertFalse(reciprocal["confirmsMutualIntent"])

    def test_complete_precision_keeps_unresolved_slices(self) -> None:
        slices = [
            {"ranked": ["pos"], "judgments": {"pos": "POSITIVE"}},
            {"ranked": ["mystery"], "judgments": {"pos": "POSITIVE"}},
        ]
        scoped = complete_precision_scope(slices, 5)
        self.assertEqual(scoped["completePrecision"]["status"], "UNRESOLVED")
        self.assertIsNone(scoped["completePrecision"]["value"])
        self.assertEqual(scoped["binaryPrecisionMicro"]["value"], 1.0)
        self.assertEqual(scoped["excludedSlices"], 1)
        invalid = complete_precision_scope(
            [{"ranked": ["x"], "judgments": {"x": "MAYBE"}}],
            5,
        )
        self.assertEqual(invalid["completePrecision"]["status"], "INVALID_REFERENCE")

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

    def test_tokenizer_preflight_measures_the_frozen_texts(self) -> None:
        report = json.loads((ROOT / "reports/B04-C02.2-L3-TOKENIZER-PREFLIGHT.json").read_text(encoding="utf-8"))
        plan = json.loads((ROOT / "datasets/b04-c022/l3/request-plan.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["truncation"], False)
        self.assertEqual(report["limit"], 512)
        self.assertEqual(report["measurement"], "TOKENIZER_ENCODE")
        self.assertEqual(report["maxTokenCount"], 56)
        self.assertEqual(report["overLimit"], [])
        formal = {(row["projectionType"], row["textDigest"]) for row in plan["batchesAreDigests"]}
        self.assertEqual(len(formal), 43)
        for slot, identity, continuity in (
            ("L1", "def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a", 9),
            ("L2", "21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08", 10),
        ):
            model = report["models"][slot]
            self.assertEqual(model["tokenizerFileDigest"], identity)
            self.assertTrue(all(item["match"] for item in model["tokenizerFiles"].values()))
            self.assertEqual(model["continuityTokenCount"], continuity)
            rows = [row for row in report["rows"] if row["slot"] == slot]
            self.assertEqual(len(rows), 44)
            self.assertEqual(
                {(row["projectionType"], row["textDigest"]) for row in rows if row["role"] == "FORMAL_TEXT"},
                formal,
            )
            self.assertTrue(all(
                row["preflightStatus"] == "PASS" and row["truncation"] is False and row["tokenCount"] <= 512 and row["tokenCount"] != row["charLength"]
                for row in rows
            ))

    def test_formal_selector_stamp_leaves_fixtures_and_frozen_texts(self) -> None:
        stored_fixtures = json.loads((ROOT / "datasets/b04-c022/projection-fixtures.json").read_text(encoding="utf-8"))
        smoke = fixed_projections()
        self.assertEqual(stored_fixtures, smoke)
        self.assertTrue(all("formalSelectorVersion" not in document for document in smoke["documents"]))
        manifest_path = ROOT / "datasets/b04-c022/l3/projection-manifest.json"
        self.assertEqual(
            hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "33014dd3733f3c3988a52b8fdc200b6fb048a9df614bd8003e849e7707c3cd40",
        )
        frozen = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertTrue(all("formalSelectorVersion" not in document for document in frozen["documents"]))
        plan_path = ROOT / "datasets/b04-c022/l3/request-plan.json"
        self.assertEqual(
            hashlib.sha256(plan_path.read_bytes()).hexdigest(),
            "1af861d0a22740c0e400fb4510dfb92baa361799b5f8e7c514cb3c15d421db0e",
        )
        distinction = json.loads((ROOT / "reports/B04-C02.2-L3-PROJECTION-SELECTOR.json").read_text(encoding="utf-8"))
        self.assertEqual(distinction["formalSelectorVersion"], projection_selector_distinction()["formalSelectorVersion"])
        self.assertEqual(distinction["formalSelectorVersion"], FORMAL_SELECTOR_VERSION)
        self.assertEqual(distinction["frozenProjectionManifestSha256"], "33014dd3733f3c3988a52b8fdc200b6fb048a9df614bd8003e849e7707c3cd40")
        population = json.loads((ROOT / "datasets/b04-c02.1/population.json").read_text(encoding="utf-8"))
        c0 = json.loads((ROOT / "reports/B04-C02.1-C0-SUMMARY.json").read_text(encoding="utf-8"))
        judgments = json.loads((ROOT / "datasets/b04-c02.1/references/judgments.json").read_text(encoding="utf-8"))["cases"]
        from relationship_b04.semantic_retrieval import evidence_lookup

        record = build_offline_record(
            population,
            c0=c0,
            judgments=judgments,
            evidence=evidence_lookup(ROOT / "evidence" / "windows"),
            key_present=False,
        )
        frozen_texts = {(row["projectionType"], row["textDigest"]) for row in json.loads(plan_path.read_text(encoding="utf-8"))["batchesAreDigests"]}
        live_texts = {(row["projectionType"], row["textDigest"]) for row in record["uniqueTexts"]}
        self.assertEqual(live_texts, frozen_texts)
        self.assertTrue(all(row["formalSelectorVersion"] == FORMAL_SELECTOR_VERSION for row in record["logical"]))
        self.assertEqual(record["requestPlan"]["sendBlockedReasons"], ["API_KEY_UNSET"])
        self.assertEqual(token_precheck_status(), "WITHIN_LIMIT")
        with self.assertRaises(RetrievalRejected) as rejected:
            write_offline_assets()
        self.assertEqual(rejected.exception.code, "FROZEN_L3_ASSETS_REFUSE_OVERWRITE")

    def test_l3_plan_batches_and_send_allowlist(self) -> None:
        self.assertEqual(sum(len(batch) for batch in batches(list(range(43)))), 43)
        self.assertEqual(len(batches(list(range(43)))) + 2, 8)
        self.assertEqual(len(batches(list(range(43)))) + 1, 7)

        def transport(*args):
            raise AssertionError("network")

        with self.assertRaises(AdapterError) as rejected:
            post_l3_embeddings(
                ["outside-the-frozen-plan"],
                endpoint=APPROVED_ENDPOINT,
                token="test-token",
                send_enabled=True,
                budget=CallBudget(max_requests=12, max_texts=64),
                model="qwen3-embedding-0.6b",
                slot="L1",
                transport=transport,
                allow_network=False,
            )
        self.assertEqual(rejected.exception.code, "TEXT_NOT_IN_FROZEN_PLAN")
        observed = {
            "embedding": [1.0, 0.0],
            "embeddingDimension": 1024,
            "l2Norm": 1.0,
            "rawVectorDigest": "observed",
            "apiModel": "qwen3-embedding-0.6b",
        }
        historical = dict(observed, embedding=[0.0, 1.0], rawVectorDigest="historical")
        self.assertFalse(continuity_passes(observed, historical)["passed"])
