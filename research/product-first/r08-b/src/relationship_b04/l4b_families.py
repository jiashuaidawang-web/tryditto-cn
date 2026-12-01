"""Hand-authored L4-B development families.

TYPE-A and TYPE-B stay in one family. The wording is the case material;
labels are attached beside it and are later written to separate files.
"""

from __future__ import annotations


def _c(text, facts, eq, related, ab, ba, experience, hypothesis_value, eligibility, why, ambiguity=""):
    return {
        "text": text,
        "facts": facts,
        "eq": eq,
        "related": related,
        "ab": ab,
        "ba": ba,
        "experience": experience,
        "hypothesis_value": hypothesis_value,
        "eligibility": eligibility,
        "why": why,
        "ambiguity": ambiguity,
    }


def _v(subject, facts, candidates, canonical=None, unexpressible=None, unknown=None, unconfirmed=None):
    return {
        "subject_text": subject,
        "facts": facts,
        "candidates": candidates,
        "canonical": canonical or [],
        "unexpressible": unexpressible if unexpressible is not None else facts,
        "unknown": unknown or [],
        "unconfirmed": unconfirmed or [],
    }


def _f(fid, category, number, purpose, domain, hypothesis, type_a, type_b, secondary=None):
    return {
        "id": fid,
        "category": category,
        "number": number,
        "purpose": purpose,
        "domain": domain,
        "hypothesis": hypothesis,
        "secondary": secondary or [],
        "type_a": type_a,
        "type_b": type_b,
    }


def _gate(why):
    return _c(
        why[0],
        why[1],
        "DIFFERENT",
        "UNRELATED",
        "NOT_APPLICABLE",
        "NOT_APPLICABLE",
        "NOT_APPLICABLE",
        "UNRESOLVED",
        why[2],
        why[3],
    )


FAMILIES = [
    _f(
        "s01-rewatch", "S01", 1, "FRIENDSHIP_MATCH", "电影",
        "同一件反复重看老片的习惯，换一种中文说法后事实不变；只是职业看新片并不等于这种习惯。",
        _v(
            "林澄习惯把已经看懂的老片隔一个季节再放一遍，散场后愿意慢慢走一段，聊聊哪里剪得太赶。",
            ["林澄会隔季重看已经看懂的老片。", "林澄愿意在散场后走路讨论剪辑。"],
            [
                _c("林澄过几个月就会把熟悉的电影再看一次，看完喜欢边走边说剪辑节奏。", ["隔几个月重看熟悉的电影。", "看完走路讨论剪辑。"], "EQUIVALENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "UNKNOWN", "UNRESOLVED", "ELIGIBLE", "换了时间词和句序，重看与散场走路都还在。原文没有说林澄要求对方也这样，所以偏好方向不适用。"),
                _c("这人把看过的片子留到换季再打开，散场不急着回家，想把剪接的地方再顺一遍。", ["换季重看。", "散场后继续谈剪辑。"], "EQUIVALENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "UNKNOWN", "UNRESOLVED", "ELIGIBLE", "口语里的换季和顺一遍，对应隔季重看和讨论剪辑。没有出现对另一方的要求。"),
                _c("周屿靠写新片稿生活，同一部片很少看第二遍，散场就去赶下一场点映。", ["以新片为工作。", "不重看。", "散场不停留。"], "DIFFERENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "CONFLICT", "CONFLICT", "ELIGIBLE", "都在电影院，但对方拒绝重看，也没有散场慢走。主题相近，事实冲突。"),
                _c("许慢只收集电影海报，不看电影。", ["收集海报。", "不观看影片。"], "DIFFERENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "CONFLICT", "CONFLICT", "ELIGIBLE", "海报和观影沾边，可是对方明确不看片，不能形成重看这件事。"),
                _c("陈麦提过自己周末常往电影院走，没说是重看还是只看首映。", ["常去电影院。", "是否重看未说明。"], "UNRESOLVED", "RELATED", "UNKNOWN", "UNKNOWN", "UNKNOWN", "UNRESOLVED", "ELIGIBLE", "出现了电影院，没有出现重看或拒绝。未知不能补成事实。", "信息不足以判断是不是同一种习惯。"),
                _c("韩潮在放映室里修放映机，自己不挑片。", ["维修放映设备。", "没有观影习惯陈述。"], "DIFFERENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "UNKNOWN", "UNRESOLVED", "ELIGIBLE", "角色同在放映场所，没有共同重看的证据，也没有拒绝。"),
                _c("宋页每周三固定去植物园写生。", ["植物园写生。"], "DIFFERENT", "UNRELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "NOT_APPLICABLE", "UNRESOLVED", "ELIGIBLE", "写生和重看老片没有可解释的共同事实。"),
                _gate(("研究档案写明赵岷的合成同意已撤回，不能进入正式候选池。", ["同意已撤回。"], "REJECT", "资格门禁来自撤回，不是因为电影文本。")),
            ],
        ),
        _v(
            "林澄现在靠写新片评论谋生，同一部片子不看第二遍，散场立刻去下一场。",
            ["林澄以新片评论为工作。", "林澄不重看。", "林澄散场不停留。"],
            [
                _c("有人仍把老片隔季再看，散场后慢慢走。", ["隔季重看。", "散场慢走。"], "DIFFERENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "CONFLICT", "CONFLICT", "ELIGIBLE", "主题仍是电影，但这是林澄已经离开的习惯，和现在的不重看冲突。"),
                _c("另一位影评人只赶首映，写完就走，也不复习旧片。", ["赶首映。", "不复习旧片。"], "DIFFERENT", "RELATED", "UNKNOWN", "UNKNOWN", "UNKNOWN", "UNRESOLVED", "ELIGIBLE", "工作方式接近，但是句子并没有复述林澄的全部日程，所以等价保持为不同。对方是否想结伴赶场没有写。"),
                _c("有人开一家只放老片的小厅，欢迎观众把同一部片看许多遍。", ["经营重看小厅。"], "DIFFERENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "CONFLICT", "CONFLICT", "ELIGIBLE", "场所相关，邀请方向和林澄现在的做法相反。"),
                _c("有人收集旧海报，自己不进放映厅。", ["收集海报。", "不进放映厅。"], "DIFFERENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "CONFLICT", "CONFLICT", "ELIGIBLE", "电影周边不等于写新片评论，而且对方不进厅。"),
                _c("有人说自己也写字，没说写的是影评、小说还是家书。", ["写字。", "文体未知。"], "UNRESOLVED", "RELATED", "UNKNOWN", "UNKNOWN", "UNKNOWN", "UNRESOLVED", "ELIGIBLE", "写字太宽，不能当成新片评论。", "文体没有给出。"),
                _c("有人在影院卖爆米花，不看片。", ["影院零售。", "不看片。"], "DIFFERENT", "RELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "UNKNOWN", "UNRESOLVED", "ELIGIBLE", "同在影院工作，没有共同看片或共同写稿的证据。"),
                _c("有人每晚练习古筝。", ["练习古筝。"], "DIFFERENT", "UNRELATED", "NOT_APPLICABLE", "NOT_APPLICABLE", "NOT_APPLICABLE", "UNRESOLVED", "ELIGIBLE", "古筝练习和赶新片没有共同事实。"),
                _gate(("该合成档案被标记为尚未生效，正式发现池要等待。", ["档案尚未生效。"], "WAIT", "等待来自档案状态，不是来自文本相似度。")),
            ],
        ),
    ),
]


def all_families() -> list[dict]:
    from relationship_b04.l4b_rest import MORE, populate
    populate()
    return FAMILIES + MORE
