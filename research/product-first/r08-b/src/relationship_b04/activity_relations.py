"""Research activity relation dictionary.

Rules name activities, not users or reference pair ids. A missing pair means
there is no known relation. Same-activity comparison is derived at read time.
"""

from __future__ import annotations

ACTIVITY_RELATION_RULES = (
    {
        "left": "guitar",
        "right": "live_shows",
        "relation": "COMPLEMENTARY_ROLE",
        "context": "音乐表演与现场聆听",
    },
    {
        "left": "music",
        "right": "live_shows",
        "relation": "RELATED_ACTIVITY",
        "context": "音乐与现场演出",
    },
    {
        "left": "music",
        "right": "guitar",
        "relation": "RELATED_ACTIVITY",
        "context": "音乐实践",
    },
    {
        "left": "hiking",
        "right": "photography",
        "relation": "SHARED_CONTEXT",
        "context": "户外",
    },
    {
        "left": "cooking",
        "right": "dining",
        "relation": "SHARED_CONTEXT",
        "context": "用餐",
    },
)


def relation_between(left_activity: str, right_activity: str) -> str:
    if left_activity == right_activity:
        return "SAME_ACTIVITY"
    for rule in ACTIVITY_RELATION_RULES:
        pair = {rule["left"], rule["right"]}
        if {left_activity, right_activity} == pair:
            return rule["relation"]
    return "NO_KNOWN_RELATION"


def dictionary_document() -> dict:
    return {
        "id": "b04-c02-activity-relations-0.1",
        "generationMethod": "RESEARCH_DICTIONARY",
        "independentOfUsers": True,
        "independentOfReferencePairIds": True,
        "relations": list(ACTIVITY_RELATION_RULES),
        "absentMeans": "NO_KNOWN_RELATION",
        "sameActivity": "SAME_ACTIVITY",
        "publishesMatch": False,
    }
