"""B04-C02.2 projection hashes and the reserved embedding endpoint."""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.probe_local_environment import probe  # noqa: E402
from relationship_b04.semantic_endpoint import (  # noqa: E402
    EmbeddingDeferred,
    EmbeddingUnavailable,
    build_embed_request,
    cosine,
    embed_texts,
    repeat_stable,
    same_embedding_identity,
    validate_vector,
)
from relationship_b04.semantic_projection import (  # noqa: E402
    MAX_TEXT_CHARS,
    ProjectionRejected,
    fixed_projections,
    preflight_text,
    project_documents,
)

FROZEN = {
    "datasets/b04-c02.1/population.json": "35471c28960ad3a5e5996f58e9125839d2de61081b3bac02591e4b970ada26ad",
    "reports/B04-C02.1-RETRIEVAL-RESULTS.json": "8e581475a6470aaf41495882c4a72dbd10d26aff98a3280703cce68e46ecc7f9",
    "reports/B04-C02.1-REPORT.md": "bffb7e0f060309f2427324225fc2d8d2b8c940f203e19f12e55da32c4459ae0d",
    "datasets/b04-c02/population.json": "4f115de43f204a37dbdea29ff312e17220023bc0e7bc35f7cc4a783c90749e08",
    "reports/B04-C02-RETRIEVAL-RESULTS.json": "1d8b9ca19ff6d9caae7ce4a0e9ac60fb60c76965e80467c6890eabde590c193a",
}


def _unit(dimension: int, index: int) -> list[float]:
    return [1.0 if position == index else 0.0 for position in range(dimension)]


class ProjectionTests(unittest.TestCase):
    def test_documents_stay_separate_and_stable(self) -> None:
        first = fixed_projections()
        second = fixed_projections()
        self.assertEqual(first, second)
        by_owner = {}
        for document in first["documents"]:
            by_owner.setdefault(document["ownerId"], {})[document["projectionType"]] = document
        musician = by_owner["c022-fixture-musician"]
        self.assertIn("activity=guitar; participation=DOES", musician["PERSONA_DOCUMENT"]["text"])
        self.assertEqual(musician["PREFERENCE_QUERY"]["text"], "prefers=live_shows; strength=SOFT")
        self.assertIn("willing=guitar", musician["EXPERIENCE_DOCUMENT"]["text"])
        self.assertNotIn("cooking", musician["EXPERIENCE_DOCUMENT"]["text"])
        rendered = "\n".join(document["text"] for document in musician.values())
        self.assertNotIn("SMOKING", rendered)
        self.assertNotIn("WILLING", musician["EXPERIENCE_DOCUMENT"]["text"].split("willing=guitar")[-1])
        self.assertTrue(all(document["projectionDigest"] for document in first["documents"]))
        digests = [document["projectionDigest"] for document in first["documents"]]
        self.assertEqual(len(digests), len(set(digests)))
        stored = json.loads((ROOT / "datasets/b04-c022/projection-fixtures.json").read_text(encoding="utf-8"))
        self.assertEqual(stored, first)
        empty = by_owner["c022-fixture-empty"]["PERSONA_DOCUMENT"]
        self.assertEqual(empty["status"], "EMPTY")
        self.assertFalse(empty["embedAllowed"])
        self.assertNotIn("reading", empty["text"])

    def test_version_revocation_and_boundary_fail_closed(self) -> None:
        from relationship_b04.semantic_projection import fixed_bundles
        bundle = fixed_bundles()[0]
        changed = json.loads(json.dumps(bundle))
        changed["knowledgeVersion"] = "other"
        with self.assertRaises(ProjectionRejected) as mismatch:
            project_documents(changed)
        self.assertEqual(mismatch.exception.code, "KNOWLEDGE_VERSION_MISMATCH")
        changed = json.loads(json.dumps(bundle))
        changed["snapshotRevision"] = ""
        with self.assertRaises(ProjectionRejected) as missing:
            project_documents(changed)
        self.assertEqual(missing.exception.code, "SNAPSHOT_REVISION_MISSING")
        changed = json.loads(json.dumps(bundle))
        changed["consentState"] = "REVOKED"
        with self.assertRaises(ProjectionRejected) as revoked:
            project_documents(changed)
        self.assertEqual(revoked.exception.code, "REVOKED_OR_WITHDRAWN")
        changed = json.loads(json.dumps(bundle))
        changed["expiresAt"] = "2026-11-30T12:00:00"
        with self.assertRaises(ProjectionRejected) as expired:
            project_documents(changed)
        self.assertEqual(expired.exception.code, "EXPIRED_OR_INVALID_WINDOW")
        changed = json.loads(json.dumps(bundle))
        changed["view"]["claims"].append({"predicate": "HARD_BOUNDARY", "object": "SMOKING"})
        with self.assertRaises(ProjectionRejected) as boundary:
            project_documents(changed)
        self.assertEqual(boundary.exception.code, "HARD_BOUNDARY_EXPOSED")

    def test_text_preflight_rejects_empty_long_and_illegal(self) -> None:
        with self.assertRaises(ProjectionRejected):
            preflight_text("")
        with self.assertRaises(ProjectionRejected):
            preflight_text("a" * (MAX_TEXT_CHARS + 1))
        with self.assertRaises(ProjectionRejected):
            preflight_text("guitar\x00")
        preflight_text("activity=guitar; participation=DOES")


class EndpointTests(unittest.TestCase):
    def tearDown(self) -> None:
        os.environ.pop("DITTO_L1_EMBEDDING_ENDPOINT", None)

    def test_unset_endpoint_does_not_invent_a_vector(self) -> None:
        with self.assertRaises(EmbeddingUnavailable) as missing:
            embed_texts(["activity=guitar; participation=DOES"], send=True)
        self.assertEqual(str(missing.exception), "L1_ENDPOINT_UNSET")

    def test_configured_endpoint_is_not_called_in_this_phase(self) -> None:
        os.environ["DITTO_L1_EMBEDDING_ENDPOINT"] = "http://127.0.0.1:9/embed"
        request = build_embed_request(["activity=guitar; participation=DOES"])
        self.assertEqual(request["modelId"], "Qwen/Qwen3-Embedding-0.6B")
        self.assertFalse(request["phaseA"])
        self.assertTrue(request["denseOnly"])
        with self.assertRaises(EmbeddingDeferred):
            embed_texts(["activity=guitar; participation=DOES"], send=True)
        repeated = build_embed_request(["activity=guitar; participation=DOES", "activity=guitar; participation=DOES"])
        self.assertEqual(repeated["inputs"][0], repeated["inputs"][1])
        different = build_embed_request(["activity=guitar; participation=DOES", "activity=cooking; participation=DOES"])
        self.assertNotEqual(different["inputs"][0], different["inputs"][1])
        with self.assertRaises(EmbeddingUnavailable):
            build_embed_request(["left", "right"], model_id="BAAI/bge-m3")

    def test_vector_checks_reject_invalid_numbers(self) -> None:
        valid = _unit(4, 0)
        validate_vector(valid, expected_dimension=4)
        self.assertTrue(repeat_stable(valid, list(valid)))
        self.assertFalse(repeat_stable(valid, _unit(4, 1)))
        self.assertAlmostEqual(cosine(valid, valid), 1.0)
        with self.assertRaises(EmbeddingUnavailable):
            validate_vector(valid + [0.0], expected_dimension=4)
        with self.assertRaises(EmbeddingUnavailable):
            validate_vector([math.nan, 0.0, 0.0, 0.0], expected_dimension=4)
        with self.assertRaises(EmbeddingUnavailable):
            validate_vector([math.inf, 0.0, 0.0, 0.0], expected_dimension=4)
        with self.assertRaises(EmbeddingUnavailable):
            validate_vector([0.0, 0.0, 0.0, 0.0], expected_dimension=4)
        with self.assertRaises(EmbeddingUnavailable):
            cosine(valid, _unit(3, 0))
        with self.assertRaises(EmbeddingUnavailable):
            same_embedding_identity(
                {"modelId": "Qwen/Qwen3-Embedding-0.6B", "modelRevision": "a", "embeddingDimension": 1024},
                {"modelId": "Qwen/Qwen3-Embedding-0.6B", "modelRevision": "b", "embeddingDimension": 1024},
            )

    def test_live_probe_makes_no_embedding_call(self) -> None:
        found = probe()
        self.assertEqual(found["realEmbeddingCalls"], 0)
        self.assertEqual(found["externalModelCalls"], 0)
        self.assertFalse(found["phaseAEnabled"])
        self.assertFalse(found["networkSendEnabled"])
        self.assertIn(found["loadDecision"], {"NOT_AVAILABLE", "READY_FOR_SMALL_BATCH"})
        self.assertFalse(found["publishesMatch"])


class FrozenAssetTests(unittest.TestCase):
    def test_c02_and_c021_bytes_remain(self) -> None:
        for relative, digest in FROZEN.items():
            self.assertEqual(hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(), digest, relative)
