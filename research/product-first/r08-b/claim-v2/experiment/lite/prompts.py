"""Render the frozen prompts. Reference answers are not an input."""

from __future__ import annotations

import hashlib
from pathlib import Path

from questionnaire.b03a_prompt import PROMPT_ID, SYSTEM_PROMPT, user_message

HERE = Path(__file__).resolve().parent


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def p0_system() -> str:
    return SYSTEM_PROMPT


def p0_id() -> str:
    return PROMPT_ID


def p0_sha256() -> str:
    return _sha(SYSTEM_PROMPT)


def p1_lite_system() -> str:
    return (HERE / "prompt.txt").read_text(encoding="utf-8").strip() + "\n"


def p1_lite_sha256() -> str:
    return _sha(p1_lite_system())


def render_user(sample: dict) -> str:
    return user_message(sample["field"], sample["text"])
