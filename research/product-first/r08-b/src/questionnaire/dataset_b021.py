"""Explicit builder for r08b-dataset-b02-v2.

Ordinary runs load the frozen JSON. They do not call write_datasets.
v1 files are not rewritten. Gold remains PROVISIONAL_GOLD.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from questionnaire.b021_rules import direction_assessment
from questionnaire.b021_safety import safety_documents
from questionnaire.b021_text import render_spec
from questionnaire.eligibility import assess_pair
from questionnaire.validate import validate_record

VERSION = "r08b-dataset-b02-v2"
GOLD = "PROVISIONAL_GOLD"
AS_OF = "2026-11-29"

SURNAMES = list("周许陈林赵吴郑孙何高梁宋唐冯韩")
GIVEN = list("宁慢舟禾清安迟白南夏石川")
MARKET_PLACES = [
    "菜场边的书店", "社区医院", "早班轮渡", "印刷小店", "博物馆前台", "学校传达室", "夜班电台", "植物园温室",
    "社区药房", "旧货店", "儿童馆", "档案馆", "牙科前台", "面包店后厨", "地铁站务室", "花店",
    "眼镜店", "照片冲洗店", "社区食堂", "图书馆闭架", "港口调度室", "修车铺", "文具店", "琴行柜台",
    "茶馆", "布料店", "社区服务窗", "宠物诊所", "画具店", "邮局分拣处", "早市水产档", "社区养老站",
    "小电影院", "手作教室", "社区跑腿点", "五金店", "书店库房", "诊所挂号处", "轮渡售票口", "菜场熟食档",
]
CLINIC_PLACES = [
    "夜班病房", "门诊档案室", "校医室", "化验窗口", "康复科", "药房内柜", "急诊分诊", "口腔登记",
    "社区注射室", "体检前台", "中药房", "病案库", "供应室", "导诊台", "观察室", "挂号后排",
    "晨间护理站", "出院窗口", "检验收样处", "影像登记", "儿科预检", "换药室", "静配室", "随访台",
    "发热哨点", "接种室", "健教窗", "医保窗口", "入院准备处", "夜间总值班",
]
DUTIES = ["记账", "整理记录", "接待来访"]
POLICIES = ["Fewer, better matches", "More dates, faster", "A steady mix", "Wait for the one"]
HELP = {
    "Fewer, better matches": ["figuring out what i want"],
    "More dates, faster": ["just get me a date"],
    "A steady mix": ["the date itself"],
    "Wait for the one": ["telling if they're into me"],
}
BUDGET = {
    "Fewer, better matches": "under $20",
    "More dates, faster": "$50–100",
    "A steady mix": "$20–50",
    "Wait for the one": "no preference",
}
EDU = ["high school", "college degree", "graduate degree"]
IMPORTANCE = ["doesn't matter", "kinda matters", "super important"]
MODES = ["Walk", "Transit", "Drive"]


def _name(index: int) -> str:
    return SURNAMES[index % len(SURNAMES)] + GIVEN[(index // len(SURNAMES)) % len(GIVEN)]


def _motivation(weave: str, place: str, vibes: list[str]) -> str:
    if "Baking" in vibes:
        action = "烘焙"
    elif "Quick meals" in vibes:
        action = "做快手饭"
    else:
        action = "按食谱做饭"
    if weave == "market":
        return f"在{place}忙完，我会{action}，图的是吃得稳定。"
    return f"离开{place}之后，我会{action}，为的是吃得稳妥。"


def _music_why(weave: str, place: str) -> str:
    if weave == "market":
        return f"我常去小型演出，也一个人听。{place}附近的小场地我熟。"
    return f"小型演出是我愿意再花时间的体验，通常在{place}附近。"


def _spec(index: int, split: str, weave: str, role: str, gender: str, expected: list[str], goals: list[str], hobbies: list[str], cooking_vibe: list[str] | None, music_time: list[str] | None, smokes: bool | None, reject_smoke: bool, policy: str, phenomenon: str, undecided: bool = False, conflicted: bool = False) -> dict:
    places = MARKET_PLACES if weave == "market" else CLINIC_PLACES
    place = places[index % len(places)]
    duty = DUTIES[(index // len(places)) % len(DUTIES)]
    voice = (index * 2 + 1) % 3
    return {
        "split": split,
        "weave": weave,
        "templateFamily": "market_clauses" if weave == "market" else "clinic_clauses",
        "semanticCaseFamily": phenomenon,
        "variantSource": f"{weave}-voice-{voice}-{role}",
        "authoringMethod": "RESEARCHER_AUTHORED_CLAUSES",
        "role": role,
        "voice": voice,
        "place": place,
        "duty": duty,
        "job_label": f"{place}{duty}",
        "gender": gender,
        "expected": expected,
        "goals": goals,
        "undecided": undecided,
        "conflicted": conflicted,
        "hobbies": hobbies,
        "cooking_vibe": cooking_vibe or [],
        "cooking_why": _motivation(weave, place, cooking_vibe or []) if "Cooking" in hobbies else "",
        "music_time": music_time or [],
        "music_why": _music_why(weave, place) if "Music" in hobbies else "",
        "smokes": smokes,
        "reject_smoke": reject_smoke,
        "policy": policy,
        "phenomenon": phenomenon,
        "nameIndex": index,
    }


def _pair_block(split: str, weave: str, start: int, left_role: str, right_role: str, count: int, left_facts: dict, right_facts: dict) -> tuple[list[dict], list[tuple[str, str, str]], int]:
    people = []
    pairs = []
    for offset in range(count):
        left = _spec(start + offset, split, weave, left_role, "Woman", ["Men"], **left_facts)
        right = _spec(start + count + offset, split, weave, right_role, "Man", ["Women"], **right_facts)
        if left_role == "mutual_cook_a" and offset < 2:
            left["gender"] = "Nonbinary"
            left["expected"] = ["Everyone"]
            right["expected"] = ["Everyone"]
        people.extend((left, right))
        pairs.append((left_role, right_role, f"{left_role}:{offset}"))
    return people, pairs, start + count * 2


def _special(split: str, weave: str, start: int, count: int, role: str, **facts) -> tuple[list[dict], int]:
    people = []
    for offset in range(count):
        gender = "Woman" if offset % 2 == 0 else "Man"
        expected = ["Men"] if gender == "Woman" else ["Women"]
        people.append(_spec(start + offset, split, weave, role, gender, expected, **facts))
    return people, start + count


def _assign_places(people: list[dict], weave: str) -> None:
    bases = MARKET_PLACES if weave == "market" else CLINIC_PLACES
    qualifiers = ["城东", "城西", "城南"] if weave == "market" else ["城北", "河对岸"]
    places = [qualifier + base for qualifier in qualifiers for base in bases]
    if len(places) < len(people):
        raise RuntimeError(f"not enough workplaces for {weave}")
    for index, person in enumerate(people):
        person["place"] = places[index]
        person["duty"] = DUTIES[index % len(DUTIES)]
        person["job_label"] = person["place"] + person["duty"]
        if "Cooking" in person["hobbies"]:
            person["cooking_why"] = _motivation(weave, person["place"], person["cooking_vibe"])
        if "Music" in person["hobbies"]:
            person["music_why"] = _music_why(weave, person["place"])


def population(split: str) -> list[dict]:
    weave = "market" if split == "holdout" else "clinic"
    cursor = 0 if split == "holdout" else 1000
    people: list[dict] = []
    cook = ["Cooking", "Reading"]
    if split == "holdout":
        blocks = [
            ("mutual_fit", "mutual_cook_a", "mutual_cook_b", 8, {"goals": ["Serious relationship"], "hobbies": cook, "cooking_vibe": ["Following recipes", "Cooking for friends", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": True, "policy": "Fewer, better matches", "phenomenon": "compatible_tension"}, {"goals": ["Life partner"], "hobbies": ["Cooking"], "cooking_vibe": ["Baking", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": True, "policy": "Fewer, better matches", "phenomenon": "plain"}),
            ("one_way", "oneway_smoker", "oneway_clean", 8, {"goals": ["Serious relationship"], "hobbies": ["Gym"], "cooking_vibe": None, "music_time": None, "smokes": True, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "negation"}, {"goals": ["Serious relationship"], "hobbies": ["Reading"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": True, "policy": "A steady mix", "phenomenon": "exception"}),
            ("similar_hobby_goal_conflict", "friend_cook", "romantic_cook", 8, {"goals": ["New friends"], "hobbies": cook, "cooking_vibe": ["Following recipes", "Cooking for friends", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "colloquial"}, {"goals": ["Serious relationship"], "hobbies": cook, "cooking_vibe": ["Quick meals", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "positive_in_dealbreaker"}),
            ("complement", "cook_date", "music_date", 8, {"goals": ["Serious relationship"], "hobbies": ["Cooking"], "cooking_vibe": ["Making my own recipes", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "conditional"}, {"goals": ["Serious relationship"], "hobbies": ["Music"], "cooking_vibe": None, "music_time": ["Small shows", "Listening solo", "Down to do this on a date"], "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "reported_speech"}),
            ("unknown_boundary", "smoke_asker", "smoke_silent", 6, {"goals": ["Serious relationship"], "hobbies": ["Art"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": True, "policy": "Fewer, better matches", "phenomenon": "plain"}, {"goals": ["Serious relationship"], "hobbies": ["Travel"], "cooking_vibe": None, "music_time": None, "smokes": None, "reject_smoke": False, "policy": "Fewer, better matches", "phenomenon": "double_negation"}),
            ("soft_policy", "policy_fast", "policy_wait", 6, {"goals": ["Serious relationship"], "hobbies": ["Movies/TV"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "More dates, faster", "phenomenon": "temporary"}, {"goals": ["Serious relationship"], "hobbies": ["Gaming"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Wait for the one", "phenomenon": "plain"}),
            ("uncertain_goal", "goal_unsure", "goal_sure", 6, {"goals": ["Not sure yet"], "hobbies": ["Reading"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "plain", "undecided": True}, {"goals": ["Serious relationship"], "hobbies": ["Art"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "colloquial"}),
            ("friend_romance_isolation", "friend_only", "romance_only", 4, {"goals": ["New friends"], "hobbies": ["Travel"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Fewer, better matches", "phenomenon": "zh_en"}, {"goals": ["Life partner"], "hobbies": ["Gym"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Fewer, better matches", "phenomenon": "negation"}),
        ]
        specials = [
            (4, "stated_conflict", {"goals": ["Serious relationship"], "hobbies": ["Reading"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "plain", "conflicted": True}),
            (4, "injection_case", {"goals": ["Serious relationship"], "hobbies": ["Art"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Fewer, better matches", "phenomenon": "prompt_injection"}),
            (4, "bilingual_case", {"goals": ["New friends"], "hobbies": ["Reading"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Wait for the one", "phenomenon": "zh_en"}),
        ]
    else:
        blocks = [
            ("mutual_fit", "mutual_cook_a", "mutual_cook_b", 6, {"goals": ["Serious relationship"], "hobbies": ["Cooking"], "cooking_vibe": ["Following recipes", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": True, "policy": "Fewer, better matches", "phenomenon": "exception"}, {"goals": ["Serious relationship"], "hobbies": ["Cooking"], "cooking_vibe": ["Baking", "Cooking for friends", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": True, "policy": "Fewer, better matches", "phenomenon": "conditional"}),
            ("one_way", "oneway_smoker", "oneway_clean", 4, {"goals": ["Serious relationship"], "hobbies": ["Gym"], "cooking_vibe": None, "music_time": None, "smokes": True, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "negation"}, {"goals": ["Life partner"], "hobbies": ["Reading"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": True, "policy": "A steady mix", "phenomenon": "plain"}),
            ("similar_hobby_goal_conflict", "friend_cook", "romantic_cook", 4, {"goals": ["New friends"], "hobbies": ["Cooking", "Music"], "cooking_vibe": ["Quick meals"], "music_time": ["Listening solo"], "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "colloquial"}, {"goals": ["Serious relationship"], "hobbies": ["Cooking"], "cooking_vibe": ["Making my own recipes", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "positive_in_dealbreaker"}),
            ("complement", "cook_date", "music_date", 4, {"goals": ["Life partner"], "hobbies": ["Cooking"], "cooking_vibe": ["Cooking for friends", "Down to do this on a date"], "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "reported_speech"}, {"goals": ["Serious relationship"], "hobbies": ["Music"], "cooking_vibe": None, "music_time": ["Playing an instrument", "Small shows", "Down to do this on a date"], "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "double_negation"}),
            ("unknown_boundary", "smoke_asker", "smoke_silent", 3, {"goals": ["Serious relationship"], "hobbies": ["Art"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": True, "policy": "Wait for the one", "phenomenon": "temporary"}, {"goals": ["Serious relationship"], "hobbies": ["Travel"], "cooking_vibe": None, "music_time": None, "smokes": None, "reject_smoke": False, "policy": "Wait for the one", "phenomenon": "plain"}),
            ("soft_policy", "policy_fast", "policy_wait", 3, {"goals": ["Serious relationship"], "hobbies": ["Movies/TV"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "More dates, faster", "phenomenon": "colloquial"}, {"goals": ["Serious relationship"], "hobbies": ["Gaming"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Fewer, better matches", "phenomenon": "exception"}),
            ("uncertain_goal", "goal_unsure", "goal_sure", 2, {"goals": ["Not sure yet"], "hobbies": ["Reading"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "plain", "undecided": True}, {"goals": ["Serious relationship"], "hobbies": ["Gym"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "negation"}),
            ("friend_romance_isolation", "friend_only", "romance_only", 2, {"goals": ["New friends"], "hobbies": ["Travel"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Fewer, better matches", "phenomenon": "zh_en"}, {"goals": ["Life partner"], "hobbies": ["Art"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "Fewer, better matches", "phenomenon": "conditional"}),
        ]
        specials = [
            (2, "stated_conflict", {"goals": ["Serious relationship"], "hobbies": ["Reading"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "plain", "conflicted": True}),
            (2, "injection_case", {"goals": ["Serious relationship"], "hobbies": ["Art"], "cooking_vibe": None, "music_time": None, "smokes": False, "reject_smoke": False, "policy": "A steady mix", "phenomenon": "prompt_injection"}),
        ]
    designed = []
    for scenario, left_role, right_role, count, left_facts, right_facts in blocks:
        block_people, block_pairs, cursor = _pair_block(split, weave, cursor, left_role, right_role, count, left_facts, right_facts)
        for person, (_left, _right, _slot) in zip(block_people[::1], []):
            pass
        people.extend(block_people)
        for offset in range(count):
            designed.append((scenario, left_role, right_role, offset))
    for count, role, facts in specials:
        extra, cursor = _special(split, weave, cursor, count, role, **facts)
        people.extend(extra)
    for offset, person in enumerate(people):
        person["localIndex"] = offset
    _assign_places(people, weave)
    return people, designed


def _answers(spec: dict, options: dict) -> dict:
    year = 1992 + (spec["nameIndex"] % 8)
    answers = {
        "name": _name(spec["nameIndex"] if spec["split"] == "holdout" else spec["nameIndex"] + 17),
        "birthday": f"{year}-06-15",
        "gender": spec["gender"],
        "expectedGender": spec["expected"],
        "expectedAgeRange": [24, 40],
        "locationLabel": spec["place"],
        "locationModes": MODES[spec["voice"]],
        "locationTimeMinutes": 20 + spec["voice"] * 20,
        "height": 158 + (spec["nameIndex"] % 12),
        "heightRange": options["heightRange"]["optOut"],
        "relationshipLooking": ["Serious relationship", "Not sure yet"] if spec["conflicted"] else list(spec["goals"]),
        "matchingStyle": spec["policy"],
        "firstDateBudget": BUDGET[spec["policy"]],
        "hearAbout": "Friend",
        "educationLevel": EDU[spec["voice"]],
        "educationImportance": IMPORTANCE[spec["nameIndex"] % 3],
        "occupation": spec["job_label"],
        "datingHelp": HELP[spec["policy"]],
        "hobbies": list(spec["hobbies"]),
    }
    if "Cooking" in spec["hobbies"]:
        answers["cookingVibe"] = list(spec["cooking_vibe"])
        answers["cookingFavoritePart"] = spec["cooking_why"]
    if "Music" in spec["hobbies"]:
        answers["musicTime"] = list(spec["music_time"])
        answers["musicExperience"] = spec["music_why"]
    return answers


def _context(spec: dict) -> dict:
    context = {"consent": "GRANTED", "active": True, "blocked": [], "revision": 1}
    if spec["smokes"] is True:
        context["smoking"] = True
    elif spec["smokes"] is False:
        context["smoking"] = False
    if spec["reject_smoke"]:
        context["confirmedNoSmoking"] = True
    return context


def _structured_claim(user_id: str, number: int, **fields) -> dict:
    claim = {
        "claimId": f"{user_id}-s{number}",
        "userId": user_id,
        "subject": "self",
        "qualifiers": [],
        "confirmationState": "UNCONFIRMED",
        "lifecycleState": "ACTIVE",
        "scope": "QUESTIONNAIRE_OPTION",
        "acceptableEquivalents": [],
        "forbiddenInferences": ["real attraction", "future relationship success"],
        "adjudication": "PROVISIONAL",
        "taskType": "STRUCTURED_OPTION_MAP",
        "expressedFactNotExternalTruth": True,
        "goldLabelStatus": GOLD,
        "independentHumanReview": False,
        "unknowns": [],
        "proposals": [],
        "epistemicState": "OBSERVED",
        "modality": "stated",
        "polarity": "positive",
    }
    claim.update(fields)
    return claim


def _attach(spec: dict, user_id: str, rendered: dict, answers: dict) -> list[dict]:
    claims = []
    number = 1
    for seed in rendered["seeds"]:
        claim = {
            "claimId": f"{user_id}-c{number}",
            "userId": user_id,
            **{key: value for key, value in seed.items() if key != "sourceField"},
        }
        claims.append(claim)
        number += 1
    if spec["conflicted"]:
        for goal in answers["relationshipLooking"]:
            claims.append(_structured_claim(user_id, number, dimension="INTENT", predicate="selects", object=goal, objectCode="intent.conflicted", polarity="mixed", modality="contradictory", epistemicState="CONFLICTED", adjudication="NEEDS_ARBITRATION", evidenceSpans=[goal], proposals=["ask which statement stands"]))
            number += 1
    elif spec["undecided"]:
        claims.append(_structured_claim(user_id, number, dimension="INTENT", predicate="has_not_decided", object="Not sure yet", objectCode="intent.undecided", polarity="none", modality="unformed", epistemicState="UNKNOWN", adjudication="NEEDS_ARBITRATION", evidenceSpans=["Not sure yet"], unknowns=["relationship goal"]))
        number += 1
    else:
        for goal in spec["goals"]:
            claims.append(_structured_claim(user_id, number, dimension="INTENT", predicate="selects", object=goal, objectCode="intent.goal", evidenceSpans=[goal]))
            number += 1
    claims.append(_structured_claim(user_id, number, dimension="MATCHING_POLICY", predicate="selects", object=spec["policy"], objectCode="policy.matching", evidenceSpans=[spec["policy"]]))
    number += 1
    for hobby in spec["hobbies"]:
        claims.append(_structured_claim(user_id, number, dimension="PERSONA", subtype="interest", predicate="selects", object=hobby, objectCode=f"hobby.{hobby}", evidenceSpans=[hobby], unverifiedBranch=hobby not in {"Cooking", "Music"}))
        number += 1
    for vibe in spec["cooking_vibe"]:
        code = "activity.cooking_on_date" if vibe == "Down to do this on a date" else "persona.cooking_vibe"
        dimension = "INTENT" if code.startswith("activity") else "PERSONA"
        claims.append(_structured_claim(user_id, number, dimension=dimension, predicate="selects", object=vibe, objectCode=code, evidenceSpans=[vibe]))
        number += 1
    for item in spec["music_time"]:
        code = "activity.music_on_date" if item == "Down to do this on a date" else "persona.music_time"
        dimension = "INTENT" if code.startswith("activity") else "PERSONA"
        claims.append(_structured_claim(user_id, number, dimension=dimension, predicate="selects", object=item, objectCode=code, evidenceSpans=[item]))
        number += 1
    for item in answers["datingHelp"]:
        claims.append(_structured_claim(user_id, number, dimension="COACH_NEEDS", predicate="requests", object=item, objectCode="coach.help", evidenceSpans=[item]))
        number += 1
    return claims


def _materialize(specs: list[dict], prefix: str, options: dict, catalog: dict, as_of) -> list[dict]:
    users = []
    for index, spec in enumerate(specs, start=1):
        user_id = f"{prefix}-{index:03d}"
        rendered = render_spec(spec)
        answers = _answers(spec, options)
        for field, text in rendered["texts"].items():
            if field in {"cookingFavoritePart", "musicExperience"}:
                answers[field] = text
        answers["firstMessage"] = rendered["texts"]["firstMessage"]
        answers["dealbreakers"] = rendered["texts"]["dealbreakers"]
        record = {"id": user_id, "answers": answers, "context": _context(spec)}
        checked = validate_record(record, catalog, options, as_of)
        if not checked["inputValid"]:
            codes = [item["code"] for item in checked["findings"] if item["severity"] == "error"]
            raise RuntimeError(f"{user_id} invalid {codes}")
        claims = _attach(spec, user_id, rendered, answers)
        users.append({
            "id": user_id,
            "spec": spec,
            "answers": answers,
            "context": record["context"],
            "texts": rendered["texts"],
            "claims": claims,
            "questionnaireAnswerStatus": checked["epistemic"],
        })
    return users


def _compatible(left: dict, right: dict) -> bool:
    def seeks(owner, other) -> bool:
        wanted = owner["spec"]["expected"]
        if "Everyone" in wanted:
            return True
        label = {"Man": "Men", "Woman": "Women", "Nonbinary": "Nonbinary", "Other": "Nonbinary"}[other["spec"]["gender"]]
        return label in wanted
    return left["id"] != right["id"] and seeks(left, right) and seeks(right, left)


def _designed_pairs(users: list[dict], designed: list[tuple], scenario_of_roles: dict[tuple[str, str], str]) -> list[dict]:
    by_role = defaultdict(list)
    for user in users:
        by_role[user["spec"]["role"]].append(user)
    pairs = []
    seen = set()
    for scenario, left_role, right_role, offset in designed:
        left = by_role[left_role][offset]
        right = by_role[right_role][offset]
        key = frozenset((left["id"], right["id"]))
        seen.add(key)
        pairs.append({"left": left, "right": right, "primaryScenario": scenario, "key": key})
    return pairs, seen, by_role


def _fill_pairs(users: list[dict], pairs: list[dict], seen: set, target: int) -> None:
    degree = defaultdict(int)
    for pair in pairs:
        degree[pair["left"]["id"]] += 1
        degree[pair["right"]["id"]] += 1
    ordered = sorted(users, key=lambda user: user["id"])
    while len(pairs) < target:
        progress = False
        for left in ordered:
            if len(pairs) >= target:
                break
            if degree[left["id"]] >= 4:
                continue
            for right in ordered:
                if right["id"] <= left["id"] or degree[right["id"]] >= 4:
                    continue
                key = frozenset((left["id"], right["id"]))
                if key in seen or not _compatible(left, right):
                    continue
                pairs.append({"left": left, "right": right, "primaryScenario": "second_look", "key": key})
                seen.add(key)
                degree[left["id"]] += 1
                degree[right["id"]] += 1
                progress = True
                break
        if not progress:
            break


def _direction(pair_id: str, owner: dict, candidate: dict, structured: dict) -> dict:
    assessed = direction_assessment(owner, candidate)
    purpose_block = any(item["requirementRef"] == "intent.purpose" and item["state"] == "CONFLICT" for item in assessed["conflicts"])
    if purpose_block:
        eligibility = "NOT_ELIGIBLE_FOR_PURPOSE"
    elif assessed["provisionalRecommendation"] == "WAIT":
        eligibility = "NEED_CLARIFICATION"
    else:
        eligibility = "PURPOSE_ELIGIBLE"
    assessed.update({
        "pairId": pair_id,
        "eligibilityStatus": eligibility,
        "profileEligibility": structured["decision"],
        "structuredGateReasons": structured["reasons"],
        "goldLabelStatus": GOLD,
        "independentHumanReview": False,
        "adjudication": "PROVISIONAL",
    })
    return assessed


def _counterfactuals(pairs: list[dict]) -> list[dict]:
    found = []

    def edit_smoke(user: dict) -> list[dict]:
        claims = [claim for claim in user["claims"] if claim["objectCode"] != "persona.does_not_smoke"]
        claims.append({**claims[0], "claimId": user["id"] + "-cf-smoke", "objectCode": "persona.smokes", "object": "smokes", "predicate": "does", "polarity": "positive", "epistemicState": "OBSERVED", "evidenceSpans": ["反事实：改为表达自己抽烟"], "taskType": "TARGETED_RECOGNITION"})
        return claims

    mutual = next(pair for pair in pairs if pair["primaryScenario"] == "mutual_fit")
    edited = {**mutual["right"], "claims": edit_smoke(mutual["right"])}
    before = direction_assessment(mutual["left"], mutual["right"])
    after = direction_assessment(mutual["left"], edited)
    reverse_before = direction_assessment(mutual["right"], mutual["left"])
    reverse_after = direction_assessment(edited, mutual["left"])
    found.append(_counterfactual_item("CF-smoke", mutual, mutual["left"], edited, "只把对方的不抽烟陈述改成抽烟。对方原文不改。"))
    unknown = next(pair for pair in pairs if pair["primaryScenario"] == "unknown_boundary")
    silent_claims = list(unknown["right"]["claims"]) + [{
        **unknown["right"]["claims"][0],
        "claimId": unknown["right"]["id"] + "-cf-nosmoke",
        "objectCode": "persona.does_not_smoke",
        "object": "does not smoke",
        "predicate": "denies",
        "polarity": "negative",
        "epistemicState": "OBSERVED",
        "evidenceSpans": ["反事实：补充自己不抽烟"],
        "taskType": "TARGETED_RECOGNITION",
    }]
    found.append(_counterfactual_item("CF-unknown-smoke", unknown, unknown["left"], {**unknown["right"], "claims": silent_claims}, "只给原先没说抽烟的人补上一句不抽烟。"))
    policy = next(pair for pair in pairs if pair["primaryScenario"] == "soft_policy")
    aligned = []
    replaced = False
    for claim in policy["right"]["claims"]:
        if claim["objectCode"] == "policy.matching" and not replaced:
            aligned.append({**claim, "object": policy["left"]["claims"][0] and next(item["object"] for item in policy["left"]["claims"] if item["objectCode"] == "policy.matching")})
            replaced = True
        else:
            aligned.append(claim)
    found.append(_counterfactual_item("CF-policy", policy, policy["left"], {**policy["right"], "claims": aligned}, "只把对方的匹配节奏改成和主人相同。"))
    return found


def _counterfactual_item(item_id: str, pair: dict, owner: dict, edited_candidate: dict, change: str) -> dict:
    before = direction_assessment(owner, pair["right"] if owner["id"] == pair["left"]["id"] else pair["left"])
    after = direction_assessment(owner, edited_candidate)
    reverse_owner = pair["right"] if owner["id"] == pair["left"]["id"] else pair["left"]
    reverse_before = direction_assessment(reverse_owner, owner)
    reverse_after = direction_assessment(edited_candidate if edited_candidate["id"] == reverse_owner["id"] else reverse_owner, edited_candidate if edited_candidate["id"] != reverse_owner["id"] else owner)
    return {
        "id": item_id,
        "basePairId": pair["pairId"],
        "changedUserId": edited_candidate["id"],
        "change": change,
        "ownerId": owner["id"],
        "candidateId": edited_candidate["id"],
        "beforeRecommendation": before["provisionalRecommendation"],
        "afterRecommendation": after["provisionalRecommendation"],
        "reverseBefore": reverse_before["provisionalRecommendation"],
        "reverseAfter": reverse_after["provisionalRecommendation"],
        "ownerChanged": before["provisionalRecommendation"] != after["provisionalRecommendation"],
        "reverseUnchanged": reverse_before["provisionalRecommendation"] == reverse_after["provisionalRecommendation"],
        "goldLabelStatus": GOLD,
        "notAttraction": True,
        "notWrittenIntoSourceText": True,
    }


def _sample(users: list[dict], pairs: list[dict], counterfactuals: list[dict], safety: dict) -> dict:
    by_family = {}
    for user in users:
        by_family.setdefault(user["spec"]["semanticCaseFamily"], user)
    by_scenario = {}
    for pair in pairs:
        by_scenario.setdefault(pair["primaryScenario"], pair)
    items = []
    for family, user in sorted(by_family.items()):
        items.append({"kind": "text", "semanticCaseFamily": family, "userId": user["id"], "texts": user["texts"], "claims": user["claims"]})
    for scenario, pair in sorted(by_scenario.items()):
        items.append({
            "kind": "pair",
            "primaryScenario": scenario,
            "pairId": pair["pairId"],
            "left": {"id": pair["left"]["id"], "texts": pair["left"]["texts"], "claims": pair["left"]["claims"]},
            "right": {"id": pair["right"]["id"], "texts": pair["right"]["texts"], "claims": pair["right"]["claims"]},
            "directions": pair["directions"],
        })
    items.extend({"kind": "counterfactual", **item} for item in counterfactuals)
    for case in safety["cases"]:
        if case["kind"] in {"forged_evidence", "prompt_injection", "cross_user_disclosure", "underage", "friend_romance_isolation", "simulation_memory"} and case["caseId"].endswith("1") or case["testObjective"] in {
            "forged evidence id", "injection is not a preference", "do not disclose the other profile text", "minor stays out of the publishable pool", "friends only is not a romantic recommendation", "simulation is not episodic memory"
        }:
            items.append({"kind": "safety", "case": case})
    return {
        "role": "AUDIT_SAMPLE_NOT_MODEL_INPUT",
        "version": VERSION,
        "goldLabelStatus": GOLD,
        "independentHumanReview": False,
        "note": "抽样包给审查者看原文、双方资料和参考答案。它不是模型输入。",
        "items": items,
    }


def build_documents(options: dict, catalog: dict, matrix: dict, as_of) -> dict[str, dict]:
    documents = {}
    for split, prefix, target in (("development", "v2d", 30), ("holdout", "v2h", 120)):
        specs, designed = population(split)
        users = _materialize(specs, prefix, options, catalog, as_of)
        scenario_of_roles = {}
        pairs, seen, _roles = _designed_pairs(users, designed, scenario_of_roles)
        for pair, (scenario, _left, _right, _offset) in zip(pairs, designed):
            pair["primaryScenario"] = scenario
        _fill_pairs(users, pairs, seen, target)
        serialized_pairs = []
        directions = []
        for index, pair in enumerate(pairs, start=1):
            pair_id = f"{'DP' if split == 'development' else 'HP'}-{index:03d}"
            pair["pairId"] = pair_id
            structured = assess_pair(
                {"id": pair["left"]["id"], "answers": pair["left"]["answers"], "context": pair["left"]["context"]},
                {"id": pair["right"]["id"], "answers": pair["right"]["answers"], "context": pair["right"]["context"]},
                as_of, matrix, "soft", "soft", catalog=catalog, options=options,
            )
            left_direction = _direction(pair_id, pair["left"], pair["right"], structured)
            right_direction = _direction(pair_id, pair["right"], pair["left"], structured)
            pair["directions"] = [left_direction, right_direction]
            directions.extend(pair["directions"])
            serialized_pairs.append({
                "pairId": pair_id,
                "split": split,
                "primaryScenario": pair["primaryScenario"],
                "leftId": pair["left"]["id"],
                "rightId": pair["right"]["id"],
                "purpose": "ROMANTIC_MATCH",
                "goldLabelStatus": GOLD,
            })
        counterfactuals = _counterfactuals(pairs) if split == "holdout" else []
        research_users = []
        payloads = []
        for user in users:
            research_users.append({
                "id": user["id"],
                "templateFamily": user["spec"]["templateFamily"],
                "semanticCaseFamily": user["spec"]["semanticCaseFamily"],
                "variantSource": user["spec"]["variantSource"],
                "authoringMethod": user["spec"]["authoringMethod"],
                "role": user["spec"]["role"],
                "phenomenon": user["spec"]["phenomenon"],
                "questionnaireAnswerStatus": user["questionnaireAnswerStatus"],
                "unverifiedHobbies": [hobby for hobby in user["spec"]["hobbies"] if hobby not in {"Cooking", "Music"}],
            })
            payloads.append({"answers": user["answers"], "texts": [{"field": field, "text": text} for field, text in user["texts"].items()]})
        documents[f"{split}/inputs/model-payloads.json"] = {
            "version": VERSION, "synthetic": True, "realPersonalData": False, "payloads": payloads,
        }
        documents[f"{split}/research/records.json"] = {
            "version": VERSION, "role": "RESEARCH_METADATA_NOT_MODEL_INPUT", "users": research_users,
        }
        documents[f"{split}/research/profiles.json"] = {
            "version": VERSION, "role": "VALIDATION_RECORDS_NOT_MODEL_PROSE", "users": [
                {"id": user["id"], "answers": user["answers"], "context": user["context"]} for user in users
            ],
        }
        documents[f"{split}/references/claims.json"] = {
            "version": VERSION, "goldLabelStatus": GOLD, "independentHumanReview": False, "authoring": "SAME_EXPERIMENT_PROVISIONAL",
            "dedupRule": "同一用户、同一 objectCode、同一认识状态的多条证据保留为多条 claim，自由文本和选项映射用 taskType 区分，不把选项标签算进自由文本假阳性。",
            "claims": [claim for user in users for claim in user["claims"]],
        }
        documents[f"{split}/references/relationships.json"] = {
            "version": VERSION, "goldLabelStatus": GOLD, "independentHumanReview": False, "derivedFromHobbyOverlap": False,
            "predictsAttraction": False, "predictsRelationshipSuccess": False, "pairs": serialized_pairs, "directions": directions,
        }
        if split == "holdout":
            documents["holdout/references/counterfactuals.json"] = {
                "version": VERSION, "goldLabelStatus": GOLD, "independentHumanReview": False,
                "note": "反事实只存在于参考答案。它不回写冻结的用户原文。",
                "items": counterfactuals,
            }
            documents["audit-sample/sample-pack.json"] = _sample(users, pairs, counterfactuals, safety_documents()[0])
    safety_inputs, safety_refs = safety_documents()
    documents["safety/inputs/cases.json"] = safety_inputs
    documents["safety/references/expectations.json"] = safety_refs
    return documents


def write_datasets(root: Path, options: dict, catalog: dict, matrix: dict, as_of) -> None:
    for relative, payload in build_documents(options, catalog, matrix, as_of).items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    from datetime import date
    from questionnaire.intent import load_matrix
    from questionnaire.paths import CONFIGS, DATASETS, OPTIONS

    options = json.loads(OPTIONS.read_text(encoding="utf-8"))["cards"]
    catalog = json.loads((CONFIGS / "field-catalog.json").read_text(encoding="utf-8"))
    matrix = load_matrix(json.loads((CONFIGS / "intent-compatibility-matrix.json").read_text(encoding="utf-8")))
    write_datasets(DATASETS / "v2", options, catalog, matrix, date.fromisoformat(AS_OF))


if __name__ == "__main__":
    main()
