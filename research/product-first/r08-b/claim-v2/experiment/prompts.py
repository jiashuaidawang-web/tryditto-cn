"""P0 is the archived extractor prompt. P1 renders the research draft without gold."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from questionnaire.b03a_prompt import PROMPT_ID, SYSTEM_PROMPT, user_message

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = Path(__file__).resolve().parent

RULES = """
取值状态只允许 KNOWN、UNKNOWN、UNDETERMINED、NO_PREFERENCE、WITHHELD、NOT_APPLICABLE。
KNOWN 必须有合法 value。其他状态的 value 必须是 null。未知原因和正在考虑的选项不要编造成已知值。
用户明确说尚未决定：OBSERVED + UNDETERMINED。用户明确没有偏好：OBSERVED + NO_PREFERENCE。用户拒绝披露：OBSERVED + WITHHELD。
reporter 是谁在陈述，actor 是谁实施，target 是对象。主体用 SELF、POTENTIAL_PARTNER、THIRD_PARTY、ENVIRONMENT、PAIR、SERVICE、UNKNOWN。
条件 kind 只允许 LOCATION、TIME、IF、EXCEPTION、SCOPE、OTHER。保留原文，不能把未知距离写成数字，不能把未知时间锚点写成日期。
局部否定不能扩大成全局事实。没有明确例外不能放宽另一条限制。
关系 type 只允许 SUPPORTS、REFINES、POTENTIAL_CONFLICT、CONTRADICTS、DEPENDS_ON、COEXISTS、EXCEPTION_TO。不得输出 SUPERSEDES。潜在冲突不是严格矛盾。
不得输出 confirmationState、lifecycleState、evidenceId、claimId、授权、匹配资格、邀请接受或发布状态。不得输出 USER_CONFIRMED 或 ACTIVE。
本输出只是候选，不进入真实记忆，不生效。
""".strip()


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def p0_system() -> str:
    return SYSTEM_PROMPT


def p0_sha256() -> str:
    return _sha(SYSTEM_PROMPT)


def p1_system() -> str:
    source = (ROOT / "PROMPT-V2.md").read_text(encoding="utf-8")
    marker = "\n## P2"
    if marker not in source:
        raise RuntimeError("PROMPT-V2.md has no P2 boundary")
    template = source.split(marker)[0].rstrip() + "\n"
    pieces = [
        template,
        "\n## Candidate JSON Schema\n",
        (ROOT / "candidate-output.schema.json").read_text(encoding="utf-8"),
        "\n## Predicate Dictionary\n",
        (ROOT / "predicate-dictionary.json").read_text(encoding="utf-8"),
        "\n## Experimental operator and type constraints\n",
        (EXPERIMENT / "operator-constraints.json").read_text(encoding="utf-8"),
        "\n## ValueState, roles, time, conditions, authority\n",
        RULES,
        "\n",
    ]
    rendered = "".join(pieces)
    if "N01" in rendered or "PROVISIONAL_GOLD" in rendered:
        raise RuntimeError("rendered P1 contains reference material")
    return rendered


def p1_sha256() -> str:
    return _sha(p1_system())


def prompt_manifest() -> dict:
    return {
        "p0Id": PROMPT_ID,
        "p0Sha256": p0_sha256(),
        "p0UserTemplate": "问卷字段：{field}\n原文：\n{text}",
        "p1Sha256": p1_sha256(),
        "p1Excludes": "P2 and P0 sections of PROMPT-V2.md are not injected into the P1 system prompt",
        "goldInjected": False,
    }


def user_payload(field: str, text: str) -> str:
    return user_message(field, text)


def rendered_lengths() -> dict:
    sample_user = user_payload("firstMessage", "示例原文不进入冻结哈希。")
    return {
        "p0SystemChars": len(p0_system()),
        "p1SystemChars": len(p1_system()),
        "sampleUserChars": len(sample_user),
    }
