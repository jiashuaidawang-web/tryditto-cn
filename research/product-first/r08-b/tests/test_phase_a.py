"""Phase A client gates. These tests do not call a network service."""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.phase_a import (  # noqa: E402
    PhaseAError,
    approved_url,
    parse_embedding_payload,
    redact,
    request_document,
    stability_pair,
)


class PhaseAClientTests(unittest.TestCase):
    def test_only_the_approved_host_and_paths(self):
        self.assertEqual(approved_url("https://api.vveai.com/v1/embeddings"), "https://api.vveai.com/v1/embeddings")
        for url in (
            "https://api.gpt.ge/v1/embeddings",
            "http://api.vveai.com/v1/embeddings",
            "https://api.vveai.com/v1/chat/completions",
            "https://user:secret@api.vveai.com/v1/embeddings",
        ):
            with self.assertRaises(PhaseAError):
                approved_url(url)

    def test_request_has_no_extra_fields(self):
        document = request_document("bge-m3", "你好，这是一段测试文本。")
        self.assertEqual(set(document), {"model", "input"})
        with self.assertRaises(PhaseAError):
            request_document("gte-rerank-v2", "你好")

    def test_native_dimension_is_not_forced_to_1024(self):
        payload = json.dumps({
            "model": "bge-m3",
            "data": [{"index": 0, "embedding": [3, 4]}],
            "usage": {"prompt_tokens": 2},
        }).encode()
        parsed = parse_embedding_payload(payload, ["x"], expected_model="bge-m3")
        self.assertEqual(parsed["vectors"][0]["embeddingDimension"], 2)
        self.assertEqual(parsed["vectors"][0]["normalizationStatus"], "CLIENT_NORMALIZED")
        self.assertTrue(parsed["identityMatch"])
        self.assertAlmostEqual(parsed["vectors"][0]["l2Norm"], 5.0)

    def test_identity_difference_stays_visible(self):
        payload = json.dumps({"model": "other", "data": [{"index": 0, "embedding": [1.0, 0.0]}]}).encode()
        parsed = parse_embedding_payload(payload, ["x"], expected_model="bge-m3")
        self.assertFalse(parsed["identityMatch"])

    def test_non_finite_and_boolean_values_are_rejected(self):
        boolean = json.dumps({"model": "bge-m3", "data": [{"index": 0, "embedding": [True, 1]}]}).encode()
        with self.assertRaises(PhaseAError) as raised:
            parse_embedding_payload(boolean, ["x"], expected_model="bge-m3")
        self.assertEqual(raised.exception.code, "VECTOR_NOT_NUMERIC")
        missing = json.dumps({"model": "bge-m3", "data": [{"embedding": [1.0, 0.0]}]}).encode()
        with self.assertRaises(PhaseAError) as raised:
            parse_embedding_payload(missing, ["x"], expected_model="bge-m3")
        self.assertEqual(raised.exception.code, "INDEX_MISSING")
        nan = json.dumps({"model": "bge-m3", "data": [{"index": 0, "embedding": [1.0, math.nan]}]}).encode()
        with self.assertRaises(PhaseAError) as raised:
            parse_embedding_payload(nan, ["x"], expected_model="bge-m3")
        self.assertEqual(raised.exception.code, "VECTOR_NAN")

    def test_stability_uses_the_preset_tolerance(self):
        self.assertTrue(stability_pair([1.0, 0.0], [1.0, 0.0])["passed"])
        drifted = stability_pair([1.0, 0.0], [1.0, 0.02])
        self.assertFalse(drifted["passed"])
        self.assertGreater(drifted["normalizedMaxAbsoluteError"], 1e-3)

    def test_secret_text_is_removed(self):
        secret = "sk-testsecretvalue"
        cleaned = json.dumps(redact({"error": "token " + secret, "authorization": secret}, secret))
        self.assertNotIn(secret, cleaned)
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", redact("prefix sk-abcdefghijklmnopqrstuvwxyz suffix"))
