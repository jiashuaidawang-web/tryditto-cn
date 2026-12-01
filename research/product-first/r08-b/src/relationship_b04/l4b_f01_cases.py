"""Independent Track R cases. Labels are derived later from these claims."""

import re

from relationship_b04.l4b_f01 import claim

def activity(obj, participation="DOES", motivation="SOCIAL", loss=""):
    return claim("ACTIVITY", obj, participation=participation, motivation=motivation, loss=loss)


def willing(obj, loss=""):
    return claim("ACTIVITY_INTENTION", obj, stance="WILLING", loss=loss)


def declined(obj):
    return claim("ACTIVITY_INTENTION", obj, stance="DECLINED")


def prefers(obj, loss=""):
    return claim("PREFERS", obj, strength="SOFT", subject="PARTNER", loss=loss)


def intent():
    return claim("SHARED_INTENTION", "THIS_HYPOTHESIS", stance="WILLING", confirmationState="STATED_NOT_MUTUAL")


def boundary(obj):
    return claim("HARD_BOUNDARY", obj, polarity="MUST_NOT")


def unknown(obj):
    return claim("UNKNOWN_FACT", obj, epistemicState="UNKNOWN", confirmationState="UNCONFIRMED")


def withheld(obj):
    return claim("WITHHELD_FACT", obj, epistemicState="WITHHELD", confirmationState="UNCONFIRMED")


def undecided(obj):
    return claim("ACTIVITY_INTENTION", obj, stance="UNDECIDED", confirmationState="UNCONFIRMED")


def no_preference(obj):
    return claim("PREFERS", obj, confirmationState="NO_PREFERENCE", epistemicState="OBSERVED")


def unconfirmed(obj):
    return claim("ACTIVITY", obj, confirmationState="UNCONFIRMED", epistemicState="UNKNOWN", participation="UNSPECIFIED")


def person(name, text, claims, receipt="VALID"):
    return {"name": name, "text": text, "claims": claims, "receipt": receipt}


def hypothesis(family, kind, description, scope, experience, prefer_ab, prefer_ba):
    return {
        "hypothesisId": "l4b02-h-" + family,
        "hypothesisType": kind,
        "description": description,
        "scope": scope,
        "hypothesisScope": scope,
        "experience": experience,
        "preferAB": prefer_ab,
        "preferBA": prefer_ba,
        "evidenceRefs": ["l4b02-h-" + family],
    }


def build(family, category, purpose, domain, description, scope, experience, prefer_ab, prefer_ba, subject, candidates, empty_reason=""):
    names = [item["name"] for item in candidates]
    if subject["name"] in names or len(names) != len(set(names)):
        raise ValueError(family + " 的主体和候选身份重叠：" + subject["name"])
    return {
        "family": family,
        "category": category,
        "purpose": purpose,
        "domain": domain,
        "hypothesis": hypothesis(family, "SCOPED_RELATION", description, scope, experience, prefer_ab, prefer_ba),
        "subject": subject,
        "candidates": candidates,
        "emptyReason": empty_reason,
    }


def same(obj):
    return {"mode": "SAME", "object": obj}


def pair(left, right):
    return {"mode": "COMPLEMENTARY", "leftObject": left, "rightObject": right}


def leading_name(text):
    match = re.match(r"([A-Za-z]{2,}|[\u4e00-\u9fff]{2})", text)
    if not match:
        raise ValueError("候选正文没有独立姓名：" + text[:24])
    return match.group(1)


def eight(sentences, claims):
    if len(sentences) != 8 or len(claims) != 8:
        raise ValueError("每个关系案例必须有 8 个候选，实际 " + str(len(sentences)) + "/" + str(len(claims)))
    rows = []
    receipts = ["VALID"] * 6 + ["WAIT", "REJECT"]
    seen = []
    for index, (text, claim_rows) in enumerate(zip(sentences, claims)):
        name = leading_name(text)
        if name in seen:
            raise ValueError("同一案例里姓名重复：" + name + " / " + text[:24])
        seen.append(name)
        rows.append(person(name, text, claim_rows, receipts[index]))
    return rows


CASES = []


def add(*args, empty_reason=""):
    CASES.append(build(*args, empty_reason=empty_reason))


# S01. Independent people. Paraphrases of one diary are not candidates.
add(
    "s01-rewatch", "S01", "FRIENDSHIP_MATCH", "电影",
    "两人各自确认会隔季重看老片，并且都愿意散场后走路讨论剪辑。",
    "只覆盖重看与剪辑散步，不覆盖一般友情。",
    same("film_rewatch"), "film_rewatch", "film_rewatch",
    person("林澄", "林澄自己会把看熟的老片隔季再放，也想找人散场后慢慢走，聊剪辑哪里太赶。", [activity("film_rewatch"), willing("film_rewatch"), prefers("film_rewatch"), intent()]),
    eight([
        "周屿也把看熟的片子留到换季再看，并且想和别人散场后走路讨论剪辑。",
        "许慢经常去电影院，只看新片，没有写过重看，也没有写想讨论剪辑。",
        "陈麦写明自己不把任何片子看第二遍，也不愿意散场后停留。",
        "韩潮说自己周末会往电影院走，有没有重看并没有写。",
        "宋页每周在家修旧收音机，不看电影。",
        "江晚收集电影海报，自己不进放映厅。",
        "沈酌把同一部片子留到第二年，但没有写想找人一起走。",
        "顾南在植物园写生。",
    ], [
        [activity("film_rewatch"), willing("film_rewatch"), prefers("film_rewatch"), intent()],
        [activity("new_release", participation="ATTENDS")],
        [declined("film_rewatch")],
        [unknown("film_rewatch")],
        [activity("radio_repair")],
        [activity("poster_collecting")],
        [activity("film_rewatch")],
        [activity("sketching")],
    ]),
)
add(
    "s01-clay", "S01", "FRIENDSHIP_MATCH", "手工创作",
    "两人各自亲手拉坯，并且都愿意在同一个周六共用陶轮，不出售成品。",
    "只覆盖一次共同拉坯，不覆盖买卖。",
    same("hand_clay"), "hand_clay", "hand_clay",
    person("许慢", "许慢每周六自己拉坯，杯子留着自用，想找一个也亲手做、不拿去卖的人同场。", [activity("hand_clay", motivation="CRAFT"), willing("hand_clay"), prefers("hand_clay"), intent()]),
    eight([
        "周屿也亲手拉坯，成品不出售，愿意周六和别人共用陶轮。",
        "陈麦只收购烧好的杯子，自己不上轮子。",
        "韩潮写明自己不再碰陶土。",
        "宋页去过那条巷子，有没有拉坯没写。",
        "江晚在家看老电影。",
        "沈酌负责给陶房开门，自己不创作。",
        "顾南会拉坯，但没写愿不愿意和别人同场。",
        "梁舟清晨看店招。",
    ], [
        [activity("hand_clay", motivation="CRAFT"), willing("hand_clay"), prefers("hand_clay"), intent()],
        [activity("cup_collecting")],
        [declined("hand_clay")],
        [unknown("hand_clay")],
        [activity("film_rewatch")],
        [activity("door_keeping")],
        [activity("hand_clay", motivation="CRAFT")],
        [activity("sign_watching")],
    ]),
)
add(
    "s01-reading", "S01", "FRIENDSHIP_MATCH", "人文",
    "两人各自参加要发言的读书讨论，并且都愿意把异议说出来。",
    "只覆盖一场发言讨论，不覆盖独自买书。",
    same("reading"), "reading", "reading",
    person("陈麦", "陈麦每月参加一场要开口的读书讨论，想遇到同样愿意说出异议的人。", [activity("reading", motivation="SOCIAL"), willing("reading"), prefers("reading"), intent()]),
    eight([
        "周屿也读这些章节，并且愿意在讨论里说出自己的不同意见。",
        "许慢只在书店挑书，不参加讨论。",
        "韩潮写明自己拒绝在读书场合发言。",
        "宋页周末会碰到书，读不读没写。",
        "江晚在陶轮上拉杯子。",
        "沈酌只借出房间，自己不读书。",
        "顾南读书，但没写愿不愿意发言。",
        "梁舟修理自行车。",
    ], [
        [activity("reading", motivation="SOCIAL"), willing("reading"), prefers("reading"), intent()],
        [activity("book_shopping")],
        [declined("reading")],
        [unknown("reading")],
        [activity("hand_clay")],
        [activity("room_lending")],
        [activity("reading", motivation="SOLITUDE")],
        [activity("bike_repair")],
    ]),
)
add(
    "s01-stars", "S01", "ROMANTIC_MATCH", "科学",
    "两人各自做肉眼观星记录，并且都愿意交换云层和星等笔记。",
    "只覆盖观星笔记交换，不覆盖恋爱承诺。",
    same("stargazing"), "stargazing", "stargazing",
    person("林澄", "林澄用肉眼记下云层和星等，想找同样做记录、愿意交换笔记的人。", [activity("stargazing", motivation="CRAFT"), willing("stargazing"), prefers("stargazing"), intent()]),
    eight([
        "周屿也做肉眼星等记录，愿意和别人交换云层笔记。",
        "许慢只看天文科普视频，不做记录。",
        "陈麦写明自己不在夜里出门看天空。",
        "韩潮提起过星星，有没有记录没写。",
        "宋页做陶。",
        "江晚在天文馆卖票。",
        "沈酌会看星图，没写想不想交换笔记。",
        "顾南听爵士唱片。",
    ], [
        [activity("stargazing", motivation="CRAFT"), willing("stargazing"), prefers("stargazing"), intent()],
        [activity("astronomy_video", participation="ATTENDS")],
        [declined("stargazing")],
        [unknown("stargazing")],
        [activity("hand_clay")],
        [activity("ticket_selling")],
        [activity("stargazing")],
        [activity("music", participation="ATTENDS", motivation="SOLITUDE")],
    ]),
)
add(
    "s01-gazetteer", "S01", "FRIENDSHIP_MATCH", "人文",
    "两人各自核对旧地名，并且都愿意走路把改过的路牌对上。",
    "只覆盖地名核对。没有足够证据时保持未决。",
    same("gazetteer"), "gazetteer", "gazetteer",
    person("韩潮", "韩潮核对旧地名，想找愿意走路对路牌的人。目前还没有这样的记录出现在候选里。", [activity("gazetteer", motivation="CRAFT"), willing("gazetteer"), prefers("gazetteer")]),
    eight([
        "周屿收集老地图，但不走路，也不核对现在的路牌。",
        "许慢开车经过那些街，不读地名。",
        "陈麦写明自己不参与任何地名核对。",
        "宋页说过自己也看旧纸，看的是不是地名没写。",
        "江晚听现场小号。",
        "沈酌在档案馆值班，自己不研究。",
        "顾南能读繁体，没写是否愿意走路核对。",
        "梁舟做早餐。",
    ], [
        [activity("old_maps")],
        [activity("driving")],
        [declined("gazetteer")],
        [unknown("gazetteer")],
        [activity("live_shows", participation="ATTENDS")],
        [activity("archive_shift")],
        [activity("classical_reading")],
        [activity("cooking", motivation="CRAFT")],
    ]),
    empty_reason="没有候选同时具备核对地名和走路对路牌的自身事实。",
)
add(
    "s01-morning", "S01", "ROMANTIC_MATCH", "生活方式",
    "两人各自在清晨慢走看招牌，并且都愿意这样同行，不计配速。",
    "只覆盖清晨看招牌。夜间配速是另一个事实。",
    same("morning_signs"), "morning_signs", "morning_signs",
    person("林澄", "林澄天刚亮慢走看招牌，想找同样不计配速、愿意清晨同行的人。", [activity("morning_signs", motivation="SOLITUDE"), willing("morning_signs"), prefers("morning_signs")]),
    eight([
        "周屿夜里跑固定圈，只看配速。",
        "许慢开车从店门口经过，人留在车上。",
        "陈麦写明自己清晨不出门。",
        "韩潮说自己也在街上活动，时段没写。",
        "宋页听天文播客。",
        "江晚按班清扫街道，不看招牌内容。",
        "沈酌有时早起，没写是不是看招牌。",
        "顾南练习古筝。",
    ], [
        [activity("night_run")],
        [activity("driving")],
        [declined("morning_signs")],
        [unknown("morning_signs")],
        [activity("podcast")],
        [activity("street_cleaning")],
        [unknown("morning_signs")],
        [activity("music", motivation="CRAFT")],
    ]),
    empty_reason="没有候选写出清晨看招牌并且愿意同行。",
)

# S02. Each person speaks in their own language. None is a translation of A.
add(
    "s02-jazz", "S02", "FRIENDSHIP_MATCH", "音乐鉴赏",
    "两人各自坐着听慢的爵士，都不登台，并且都愿意一起把一首听完。",
    "只覆盖坐着听完一首，不覆盖上台演出。",
    same("music"), "music", "music",
    person("周屿", "周屿自己把听慢爵士当作要做完的事，不登台。他想找一个同样把一首听完、愿意同行的人。", [activity("music", participation="DOES", motivation="SOLITUDE"), willing("music"), prefers("music"), intent(), declined("live_shows")]),
    eight([
        "Mae listens to slow jazz all the way through and will not get on stage. She wants company for listening, not for playing.",
        "许慢自己上台吹很快的即兴，很少把一首听完。",
        "陈麦写明自己不听爵士。",
        "韩潮说自己接触 jazz，听还是演没写。",
        "宋页在门口收票，曲子不听。",
        "江晚只买爵士海报，从不放唱片。",
        "沈酌会放唱片，没写想不想和别人一起听完。",
        "顾南核对旧街名。",
    ], [
        [activity("music", participation="DOES", motivation="SOLITUDE"), willing("music"), prefers("music"), intent(), declined("live_shows")],
        [activity("live_shows", participation="DOES"), declined("music")],
        [declined("music")],
        [unknown("music")],
        [activity("ticket_selling")],
        [activity("poster_collecting")],
        [activity("music", participation="ATTENDS")],
        [activity("gazetteer")],
    ]),
)
add(
    "s02-coffee", "S02", "FRIENDSHIP_MATCH", "生活方式",
    "两人各自手冲一杯偏酸的咖啡，不加奶，并且愿意在开店前互相看一次手法。",
    "只覆盖手冲酸咖啡，不覆盖奶茶经营。",
    same("pour_over"), "pour_over", "pour_over",
    person("许慢", "许慢早上只手冲一杯偏酸的咖啡，不加奶，想看另一个也这样冲的人怎么控温。", [activity("pour_over", motivation="CRAFT"), willing("pour_over"), prefers("pour_over"), intent()]),
    eight([
        "Zhou brews one acidic cup, adds no milk, and is willing to compare the method before opening.",
        "陈麦经营甜奶茶，自己不喝黑咖啡。",
        "韩潮写明自己不喝咖啡。",
        "宋页也做饮料，甜度没写。",
        "江晚听爵士。",
        "沈酌设计杯子，不做饮料。",
        "顾南会手冲，没写加不加奶，也没写想不想比较手法。",
        "梁舟修自行车。",
    ], [
        [activity("pour_over", motivation="CRAFT"), willing("pour_over"), prefers("pour_over"), intent()],
        [activity("milk_tea"), declined("pour_over")],
        [declined("pour_over")],
        [unknown("pour_over")],
        [activity("music", participation="ATTENDS")],
        [activity("cup_design")],
        [activity("pour_over")],
        [activity("bike_repair")],
    ]),
)
add(
    "s02-garden", "S02", "FRIENDSHIP_MATCH", "社区活动",
    "两人各自在社区菜地劳动，并且愿意一起浇同一垄番茄。",
    "拍照打卡不是劳动。",
    same("community_garden"), "community_garden", "community_garden",
    person("陈麦", "陈麦在社区菜地里浇番茄，想找一个也下手干活的人，不是只拍照的人。", [activity("community_garden", motivation="SOCIAL"), willing("community_garden"), prefers("community_garden")]),
    eight([
        "Qiao photographs the plots and does not water them.",
        "韩潮负责开门，不种菜。",
        "宋页写明自己不参加社区劳动。",
        "江晚说过自己周末去园子，做什么没写。",
        "沈酌听复调。",
        "顾南卖种子，自己不种。",
        "梁舟会浇花，没写是不是社区菜地，也没写想不想同行。",
        "裴宁修收音机。",
    ], [
        [activity("photography", participation="DOES"), declined("community_garden")],
        [activity("door_keeping")],
        [declined("community_garden")],
        [unknown("community_garden")],
        [activity("music", participation="ATTENDS")],
        [activity("seed_selling")],
        [activity("watering")],
        [activity("radio_repair")],
    ]),
    empty_reason="没有候选写出自己在社区菜地劳动并愿意同垄浇水。",
)
add(
    "s02-documentary", "S02", "ROMANTIC_MATCH", "电影",
    "两人各自剪自己拍的纪录片，并且愿意交换一版粗剪。",
    "只在影院看商业片不算剪自己的片子。",
    same("own_documentary"), "own_documentary", "own_documentary",
    person("林澄", "林澄剪自己拍的纪录片，想和另一个也剪自己素材的人交换一版粗剪。", [activity("own_documentary", motivation="CRAFT"), willing("own_documentary"), prefers("own_documentary"), intent()]),
    eight([
        "Mara edits footage she shot herself and wants to trade one rough cut.",
        "周屿只在影院看商业片，自己不拍。",
        "许慢写明自己不剪任何影像。",
        "陈麦说自己碰过影像，剪不剪没写。",
        "韩潮看鸟。",
        "宋页在影院卖爆米花。",
        "江晚会拍照，没写是否剪纪录片。",
        "沈酌读古文。",
    ], [
        [activity("own_documentary", motivation="CRAFT"), willing("own_documentary"), prefers("own_documentary"), intent()],
        [activity("commercial_film", participation="ATTENDS"), declined("own_documentary")],
        [declined("own_documentary")],
        [unknown("own_documentary")],
        [activity("bird_notes")],
        [activity("ticket_selling")],
        [activity("photography")],
        [activity("reading", motivation="SOLITUDE")],
    ]),
)
add(
    "s02-classical", "S02", "FRIENDSHIP_MATCH", "人文",
    "两人各自为了弄懂句子而读古文，并且愿意对照注释讨论。",
    "表演朗诵是另一件事。",
    same("reading"), "reading", "reading",
    person("韩潮", "韩潮读古文是为了把句子弄懂，想找愿意对照注释讨论的人，不想找朗诵表演。", [activity("reading", motivation="CRAFT"), willing("reading"), prefers("reading")]),
    eight([
        "Liang recites classical prose on stage and does not discuss the commentary.",
        "宋页写明自己不读古文。",
        "江晚只听别人朗诵，自己不读。",
        "沈酌提起过旧书，是不是古文没写。",
        "顾南游泳。",
        "梁舟在书店收银。",
        "裴宁能读句子，没写想不想讨论注释。",
        "唐柠修椅子。",
    ], [
        [activity("recital", participation="DOES"), declined("reading")],
        [declined("reading")],
        [activity("recital", participation="ATTENDS")],
        [unknown("reading")],
        [activity("swimming")],
        [activity("cashier")],
        [activity("reading")],
        [activity("furniture")],
    ]),
    empty_reason="没有候选同时读古文并愿意讨论注释。",
)
add(
    "s02-swim", "S02", "ROMANTIC_MATCH", "户外活动",
    "两人各自沉默地游长距离，并且愿意保持不聊天。",
    "每圈说话的短冲刺和这项假设冲突。",
    same("long_swim"), "long_swim", "long_swim",
    person("林澄", "林澄沉默地游到浮标，想找同样不聊天的长游同伴。", [activity("long_swim", motivation="SOLITUDE"), willing("long_swim"), prefers("long_swim")]),
    eight([
        "Ren swims short sprints and talks at every turn.",
        "周屿写明自己不下水。",
        "许慢只在池边拍照。",
        "陈麦说自己运动，是否游泳没写。",
        "韩潮听唱片。",
        "宋页卖泳镜。",
        "江晚会游，没写是否说话。",
        "沈酌剪广告。",
    ], [
        [activity("sprint_chat"), declined("long_swim")],
        [declined("long_swim")],
        [activity("photography")],
        [unknown("long_swim")],
        [activity("music", participation="ATTENDS")],
        [activity("goggle_selling")],
        [unknown("long_swim")],
        [activity("advert_edit")],
    ]),
    empty_reason="没有候选写出沉默长游并愿意保持不聊天。",
)

# S03. A link is supported only when both people state it.
add(
    "s03-darkroom", "S03", "FRIENDSHIP_MATCH", "电影",
    "两人都把自己的等待写成同一件事：暗房显影和发酵一样，需要守着，并且愿意一起守一次。",
    "只因为两人自己写出这个联系，不因为作者觉得摄影和发酵相近。",
    same("slow_waiting"), "slow_waiting", "slow_waiting",
    person("林澄", "林澄在暗房等影像显现，他把这件事比作等发酵，并想找一个也愿意一起守着等的人。", [activity("slow_waiting", motivation="CRAFT"), willing("slow_waiting"), prefers("slow_waiting"), intent()]),
    eight([
        "周屿做发酵食物，也把等待写成和暗房显影一样，愿意和别人一起守一次。",
        "许慢只喜欢摄影作品，不愿意等待。",
        "陈麦写明自己拒绝任何需要干等的事。",
        "韩潮提起过暗房，等不等没写。",
        "宋页修车。",
        "江晚出售相纸。",
        "沈酌会显影，没写是否接受发酵这个比方，也没写想不想一起等。",
        "顾南听合唱。",
    ], [
        [activity("slow_waiting", motivation="CRAFT"), willing("slow_waiting"), prefers("slow_waiting"), intent()],
        [activity("photography"), declined("slow_waiting")],
        [declined("slow_waiting")],
        [unknown("slow_waiting")],
        [activity("bike_repair")],
        [activity("paper_selling")],
        [activity("darkroom")],
        [activity("music", participation="ATTENDS")],
    ]),
)
add(
    "s03-choir", "S03", "FRIENDSHIP_MATCH", "音乐鉴赏",
    "两人各自为了分清声部而听复调，并且愿意只听、不上台。",
    "听复调不能推出想唱歌。",
    same("music"), "music", "music",
    person("许慢", "许慢听复调是为了把声部分开，想找一个也只听、不愿意上台的人。", [activity("music", participation="ATTENDS", motivation="CRAFT"), willing("music"), prefers("music"), declined("live_shows")]),
    eight([
        "周屿参加合唱排练，目标是上台。",
        "陈麦写明自己不听复调。",
        "韩潮只收集唱片封面。",
        "宋页说自己接触过合唱，听还是唱没写。",
        "江晚修家具。",
        "沈酌在乐池记谱，自己不选曲。",
        "顾南听复调，没写是否愿意和别人一起听。",
        "梁舟种菜。",
    ], [
        [activity("live_shows", participation="DOES"), declined("music")],
        [declined("music")],
        [activity("poster_collecting")],
        [unknown("music")],
        [activity("furniture")],
        [activity("score_copying")],
        [activity("music", participation="ATTENDS")],
        [activity("community_garden")],
    ]),
    empty_reason="没有候选同时只听复调、拒绝上台并愿意同行。主体自己也没有写出对本假设的共同确认。",
)
add(
    "s03-streets", "S03", "ROMANTIC_MATCH", "人文",
    "两人各自读城市规划是为了看懂街道转弯，并且愿意走路核对。",
    "读规划不能推出想夜跑。",
    same("reading"), "reading", "reading",
    person("陈麦", "陈麦读城市规划，是为了看懂一条街为什么转弯，想找愿意走路核对的人。", [activity("reading", motivation="CRAFT"), willing("reading"), prefers("reading")]),
    eight([
        "周屿约他夜里跑步，自己不读规划。",
        "许慢写明自己不读城市资料。",
        "韩潮只在地图上标美食。",
        "宋页说自己也看城市，看的是不是规划没写。",
        "江晚拉坯。",
        "沈酌卖地图。",
        "顾南读过一条街道史，没写想不想走路核对。",
        "梁舟听爵士。",
    ], [
        [activity("night_run"), declined("reading")],
        [declined("reading")],
        [activity("food_map")],
        [unknown("reading")],
        [activity("hand_clay")],
        [activity("map_selling")],
        [activity("reading")],
        [activity("music", participation="ATTENDS")],
    ]),
    empty_reason="没有候选读规划并愿意走路核对。",
)
add(
    "s03-ferment", "S03", "FRIENDSHIP_MATCH", "科学",
    "两人各自因为想看见微生物起作用而做发酵，并且愿意比较一次记录。",
    "开餐厅不是这个假设。",
    same("fermentation"), "fermentation", "fermentation",
    person("韩潮", "韩潮做发酵是为了看微生物，想和另一个做记录的人比较一次，不想找合伙人。", [activity("fermentation", motivation="CRAFT"), willing("fermentation"), prefers("fermentation")]),
    eight([
        "周屿邀请他合伙开餐厅，自己不做发酵记录。",
        "许慢写明自己不碰发酵。",
        "陈麦只吃成品，不看过程。",
        "宋页提起过罐子，里面是什么没写。",
        "江晚看纪录片。",
        "沈酌卖玻璃罐。",
        "顾南会做泡菜，没写是不是为了观察，也没写想不想比较记录。",
        "梁舟弹贝斯。",
    ], [
        [activity("restaurant"), declined("fermentation")],
        [declined("fermentation")],
        [activity("eating")],
        [unknown("fermentation")],
        [activity("own_documentary")],
        [activity("jar_selling")],
        [activity("fermentation")],
        [activity("bass")],
    ]),
    empty_reason="没有候选为了观察微生物做发酵并愿意比较记录。",
)
add(
    "s03-furniture", "S03", "FRIENDSHIP_MATCH", "手工创作",
    "两人各自修理旧家具，是为了看木材怎么老化，并且愿意一起看一件柜子。",
    "接商业委托不是这个假设。",
    same("furniture"), "furniture", "furniture",
    person("宋页", "宋页修旧柜子是为了看木材老化，想和另一个同样看木材、不接商业委托的人一起看一件。", [activity("furniture", motivation="CRAFT"), willing("furniture"), prefers("furniture"), intent(), boundary("commercial_order")]),
    eight([
        "周屿也修旧家具来看木材，不愿意接商业委托，愿意一起看一件柜子。",
        "许慢承接整屋定制，不看老化。",
        "陈麦写明自己不修家具。",
        "韩潮提起过木头，修不修没写。",
        "梁舟卖油漆。",
        "江晚只拍摄家具照片。",
        "沈酌会修椅子，没写想不想和别人一起看木材。",
        "顾南读规划书。",
    ], [
        [activity("furniture", motivation="CRAFT"), willing("furniture"), prefers("furniture"), intent(), boundary("commercial_order")],
        [activity("commercial_order"), declined("furniture")],
        [declined("furniture")],
        [unknown("furniture")],
        [activity("paint_selling")],
        [activity("photography")],
        [activity("furniture")],
        [activity("reading")],
    ]),
)
add(
    "s03-birds", "S03", "ROMANTIC_MATCH", "户外活动",
    "两人各自把鸟种和季节对齐，并且愿意交换一次记录。",
    "固定伴侣不在这个假设里。",
    same("bird_notes"), "bird_notes", "bird_notes",
    person("林澄", "林澄把鸟种和季节记在一张表上，想交换一次记录，没有写想结成固定同伴。", [activity("bird_notes", motivation="CRAFT"), willing("bird_notes"), prefers("bird_notes")]),
    eight([
        "周屿把一次十钟停留说成已经答应长期同行。",
        "许慢写明自己不观鸟。",
        "陈麦只买图鉴，不出门。",
        "韩潮说周末有空，去不去观察没写。",
        "宋页修椅子。",
        "江晚卖望远镜。",
        "沈酌见过鸟，没写有没有记录。",
        "顾南听复调。",
    ], [
        [activity("long_term_companion"), declined("bird_notes")],
        [declined("bird_notes")],
        [activity("book_shopping")],
        [unknown("bird_notes")],
        [activity("furniture")],
        [activity("scope_selling")],
        [unknown("bird_notes")],
        [activity("music", participation="ATTENDS")],
    ]),
    empty_reason="没有候选自己做季节记录并愿意只交换一次。",
)

# S04. Explicit negation stays on the fact that was negated.
add(
    "s04-horror", "S04", "FRIENDSHIP_MATCH", "电影",
    "两人各自看非恐怖片，并且都明确不看恐怖片，愿意一起选一场。",
    "喜欢电影不能取消对恐怖片的拒绝。",
    same("non_horror_film"), "non_horror_film", "non_horror_film",
    person("许慢", "许慢自己选非恐怖片来看，恐怖片不看。她想找一个同样排除恐怖片、愿意一起选片的人。", [activity("non_horror_film", participation="DOES"), willing("non_horror_film"), prefers("non_horror_film"), intent(), declined("horror")]),
    eight([
        "周屿也看普通故事片，明确不看恐怖片，愿意一起选一场。",
        "陈麦只约恐怖片通宵。",
        "韩潮写明自己不看电影。",
        "宋页说自己什么片都能看，恐怖片的态度没写。",
        "江晚修收音机。",
        "沈酌在影院卖爆米花，自己不选片。",
        "顾南看电影，没写是否接受恐怖片。",
        "梁舟打鼓。",
    ], [
        [activity("non_horror_film", participation="DOES"), willing("non_horror_film"), prefers("non_horror_film"), intent(), declined("horror")],
        [activity("horror"), declined("non_horror_film")],
        [declined("non_horror_film")],
        [unknown("non_horror_film")],
        [activity("radio_repair")],
        [activity("ticket_selling")],
        [activity("non_horror_film", participation="ATTENDS")],
        [activity("drums")],
    ]),
)
add(
    "s04-live", "S04", "ROMANTIC_MATCH", "音乐鉴赏",
    "两人现在都愿意进演出现场。",
    "过去喜欢不能代替现在。现在不进现场的人不符合这项假设。",
    same("live_shows"), "live_shows", "live_shows",
    person("周屿", "周屿以前喜欢现场，现在不进演出现场。这项假设要求的是现在愿意进场，所以他自己并不满足。", [declined("live_shows")]),
    eight([
        "许慢现在每周进小现场，愿意和别人一起听完一场。",
        "陈麦也写明自己现在不进现场。",
        "韩潮只听录音。",
        "宋页说自己以前去过，现在去不去没写。",
        "江晚修乐器。",
        "沈酌在门口收票。",
        "顾南收藏票根，不进场。",
        "梁舟读古文。",
    ], [
        [activity("live_shows", participation="ATTENDS"), willing("live_shows"), prefers("live_shows"), intent()],
        [declined("live_shows")],
        [activity("music", participation="ATTENDS"), declined("live_shows")],
        [unknown("live_shows")],
        [activity("instrument_repair")],
        [activity("ticket_selling")],
        [activity("ticket_collecting")],
        [activity("reading")],
    ]),
    empty_reason="主体自己现在拒绝进场，假设要求双方现在都愿意，因此没有可支持的配对。",
)
add(
    "s04-cook", "S04", "FRIENDSHIP_MATCH", "生活方式",
    "假设是一起下厨。对方会做饭但双方不愿共用灶台时，只否定一起下厨。",
    "会做饭不等于愿意一起做，也不等于整段友情不成立。",
    same("cooking"), "cooking", "cooking",
    person("韩潮", "韩潮希望对方会做家常饭，同时写明自己不愿意一起下厨。", [prefers("cooking"), declined("cooking")]),
    eight([
        "周屿会做家常饭，也愿意和别人一起下厨。",
        "许慢会做饭，但写明不和别人共用灶台。",
        "陈麦写明自己不会做饭。",
        "宋页有没有做过饭没写。",
        "江晚听爵士。",
        "沈酌经营外卖窗口，自己不进厨房。",
        "顾南会煮面，没写想不想和别人一起。",
        "梁舟看鸟。",
    ], [
        [activity("cooking", motivation="SOCIAL"), willing("cooking"), prefers("cooking"), intent()],
        [activity("cooking"), declined("cooking")],
        [declined("cooking")],
        [unknown("cooking")],
        [activity("music", participation="ATTENDS")],
        [activity("takeaway")],
        [activity("cooking")],
        [activity("bird_notes")],
    ]),
    empty_reason="主体明确不愿意一起下厨，所以没有任何配对能支持“一起下厨”。",
)
add(
    "s04-climb", "S04", "ROMANTIC_MATCH", "户外活动",
    "两人各自做平路徒步，并且都明确不登山，愿意一起走平路。",
    "一般喜欢户外不能吞掉不登山这个例外。",
    same("hiking"), "hiking", "hiking",
    person("陈麦", "陈麦喜欢走平路，明确不登山。他想找一个也走平路、不把活动改成登山的人。", [activity("hiking", motivation="SOCIAL"), willing("hiking"), prefers("hiking"), intent(), declined("climbing")]),
    eight([
        "周屿只约登山，不走平路。",
        "许慢也走平路，明确不登山，愿意一起走。",
        "韩潮写明自己不徒步。",
        "宋页说自己喜欢户外，包不包括登山没写。",
        "江晚看地图。",
        "沈酌卖登山杖。",
        "顾南会走路，没写是否接受登山。",
        "梁舟听现场。",
    ], [
        [activity("climbing"), declined("hiking")],
        [activity("hiking"), willing("hiking"), prefers("hiking"), intent(), declined("climbing")],
        [declined("hiking")],
        [unknown("hiking")],
        [activity("reading")],
        [activity("pole_selling")],
        [activity("hiking")],
        [activity("live_shows", participation="ATTENDS")],
    ]),
)
add(
    "s04-ok", "S04", "FRIENDSHIP_MATCH", "生活方式",
    "假设要求双方都写出喜欢清晨走路。只写“还行”不算喜欢。",
    "轻的评价不能升级成偏好满足。",
    same("morning_walk"), "morning_walk", "morning_walk",
    person("宋页", "宋页对清晨走路只写了“还行”，没有写喜欢，也没有邀请别人。", [claim("PREFERS", "morning_walk", strength="SOFT", confirmationState="UNCONFIRMED", epistemicState="UNKNOWN")]),
    eight([
        "周屿写自己喜欢清晨走路，并想找同伴。",
        "许慢写明自己不在清晨出门。",
        "陈麦对清晨走路也只写了还行。",
        "韩潮有没有清晨出门没写。",
        "梁舟修车。",
        "江晚值夜班。",
        "沈酌有时早起买早餐，没写是否走路。",
        "顾南看海报。",
    ], [
        [activity("morning_walk"), willing("morning_walk"), prefers("morning_walk"), intent()],
        [declined("morning_walk")],
        [claim("PREFERS", "morning_walk", strength="SOFT", confirmationState="UNCONFIRMED", epistemicState="UNKNOWN")],
        [unknown("morning_walk")],
        [activity("bike_repair")],
        [activity("night_shift")],
        [unknown("morning_walk")],
        [activity("poster_collecting")],
    ]),
    empty_reason="主体没有确认喜欢，假设不能由“还行”支持。",
)
add(
    "s04-improv", "S04", "ROMANTIC_MATCH", "音乐鉴赏",
    "两人各自听爵士并且明确不即兴，愿意只听。",
    "都提到爵士，不能取消其中一个人的拒绝。",
    same("music"), "music", "music",
    person("林澄", "林澄把听完爵士当作自己的活动，明确不做即兴。他想找一个也这样做的人。", [activity("music", participation="DOES"), willing("music"), prefers("music"), intent(), declined("improvisation")]),
    eight([
        "周屿也只听爵士，明确不即兴，愿意和别人一起听。",
        "许慢专做即兴，不把整首听完。",
        "陈麦写明自己不听爵士。",
        "韩潮说喜欢爵士，是否即兴没写。",
        "宋页修乐器。",
        "江晚卖乐谱。",
        "沈酌听过一场，没写是否接受即兴。",
        "顾南走路看招牌。",
    ], [
        [activity("music", participation="DOES"), willing("music"), prefers("music"), intent(), declined("improvisation")],
        [activity("improvisation", participation="DOES"), declined("music")],
        [declined("music")],
        [unknown("music")],
        [activity("instrument_repair")],
        [activity("score_selling")],
        [activity("music", participation="ATTENDS")],
        [activity("morning_signs")],
    ]),
)

# S05. Roles need willingness. Adjacent roles are not automatically complementary.
add(
    "s05-sound", "S05", "FRIENDSHIP_MATCH", "电影",
    "弹吉他的人希望遇到愿意听现场的人；听现场的人希望遇到弹吉他的人。两人愿意就作品交谈一次。",
    "使用已有的吉他与现场演出互补规则，并且双方都写了愿意。观众身份本身不够。",
    pair("guitar", "live_shows"), "live_shows", "guitar",
    person("许慢", "许慢自己弹吉他，想认识愿意听现场、并能就这一次作品交谈的人。", [activity("guitar", participation="DOES", motivation="CRAFT"), willing("guitar"), prefers("live_shows"), intent()]),
    eight([
        "周屿经常听现场演出，想认识会弹吉他的人，并愿意就作品交谈一次。",
        "陈麦只在现场收票，不听演出。",
        "韩潮写明自己不听现场，也不想认识乐手。",
        "宋页说自己去过小馆，听不听没写。",
        "江晚修柜子。",
        "沈酌卖琴弦。",
        "顾南会听现场，没写想不想认识乐手。",
        "梁舟看鸟。",
    ], [
        [activity("live_shows", participation="ATTENDS", motivation="SOCIAL"), willing("live_shows"), prefers("guitar"), intent()],
        [activity("ticket_selling"), declined("live_shows")],
        [declined("live_shows"), declined("guitar")],
        [unknown("live_shows")],
        [activity("furniture")],
        [activity("string_selling")],
        [activity("live_shows", participation="ATTENDS")],
        [activity("bird_notes")],
    ]),
)
add(
    "s05-teach", "S05", "FRIENDSHIP_MATCH", "手工创作",
    "老师愿意教一次拉坯，学生本人确认愿意学这一次。",
    "学生没决定时不能写成已经互补。",
    same("clay_lesson"), "clay_lesson", "clay_lesson",
    person("许慢", "许慢可以教一次拉坯，想遇到已经确认愿意学这一次的人。", [activity("clay_lesson", participation="DOES", motivation="CRAFT"), willing("clay_lesson"), prefers("clay_lesson")]),
    eight([
        "韩潮还没决定学不学。",
        "周屿确认自己来学这一次，并愿意按这一次的范围上课。",
        "陈麦写明自己不学陶艺。",
        "宋页来陶房参观，学不学没写。",
        "江晚登记来访者。",
        "沈酌卖泥料。",
        "顾南会拉坯，没写想不想教或学。",
        "梁舟读规划。",
    ], [
        [undecided("clay_lesson")],
        [activity("clay_lesson", participation="ATTENDS"), willing("clay_lesson"), prefers("clay_lesson"), intent()],
        [declined("clay_lesson")],
        [unknown("clay_lesson")],
        [activity("registration")],
        [activity("clay_selling")],
        [activity("hand_clay")],
        [activity("reading")],
    ]),
    empty_reason="学生是到场学，老师是亲手教。现有规则只在双方都亲自从事同一活动时给出共享机会，字典里也没有这条互补。不能把一次可能的课写成已经支持。",
)
add(
    "s05-host", "S05", "FRIENDSHIP_MATCH", "人文",
    "读书会需要一个愿意发言的参与者，对方本人写明愿意发言。",
    "复述通知不等于这个人能发言。",
    same("reading"), "reading", "reading",
    person("陈麦", "陈麦主持读书会，空出的位置要发言。他想找本人愿意说出异议的参与者。", [activity("reading", participation="DOES", motivation="SOCIAL"), willing("reading"), prefers("reading"), intent()]),
    eight([
        "周屿自己想在这场讨论里发言，并愿意把不同意见说出来。",
        "许慢只想旁听，明确不发言。",
        "韩潮写明自己不参加读书会。",
        "宋页读过通知，自己去不去没写。",
        "江晚借出场地。",
        "沈酌卖书。",
        "顾南会读书，没写愿不愿意发言。",
        "梁舟游泳。",
    ], [
        [activity("reading", participation="DOES", motivation="SOCIAL"), willing("reading"), prefers("reading"), intent()],
        [activity("reading", participation="ATTENDS"), declined("reading")],
        [declined("reading")],
        [unknown("reading")],
        [activity("room_lending")],
        [activity("book_selling")],
        [activity("reading", participation="ATTENDS")],
        [activity("swimming")],
    ]),
)
add(
    "s05-rhythm", "S05", "ROMANTIC_MATCH", "音乐鉴赏",
    "假设要求双方已经约定一起排练。只有贝斯和鼓两件乐器不够。",
    "没有排练约定时保持证据不足。",
    same("rehearsal"), "rehearsal", "rehearsal",
    person("林澄", "林澄弹贝斯。他没有和鼓手约定排练，也没有拒绝。当前假设要求的是已经约定的排练。", [activity("bass")]),
    eight([
        "周屿打鼓，没有写过排练约定。",
        "许慢自己把贝斯和鼓放在同一句话里，并没有写下排练约定。",
        "陈麦写明自己不排练。",
        "韩潮是否演奏没写。",
        "宋页调音。",
        "江晚卖鼓棒。",
        "沈酌两件乐器都会，没写是否约定排练。",
        "顾南看规划书。",
    ], [
        [activity("drums")],
        [activity("band_claim"), declined("rehearsal")],
        [declined("rehearsal")],
        [unknown("rehearsal")],
        [activity("sound_check")],
        [activity("stick_selling")],
        [activity("bass"), activity("drums")],
        [activity("reading")],
    ]),
    empty_reason="没有任何候选写出已确认的共同排练。",
)
add(
    "s05-kitchen", "S05", "FRIENDSHIP_MATCH", "社区活动",
    "主厨需要一个愿意洗大锅的后厨帮手，对方本人写明愿意。",
    "拒绝进后厨就只否定这个后厨假设。",
    same("pot_washing"), "pot_washing", "pot_washing",
    person("韩潮", "韩潮主厨，这一次需要有人洗大锅。他想找本人愿意进后厨的人。", [activity("pot_washing", participation="DOES"), willing("pot_washing"), prefers("pot_washing"), intent()]),
    eight([
        "周屿愿意这一次洗大锅，并写明自己进后厨。",
        "许慢明确不进后厨。",
        "陈麦写明自己不洗碗。",
        "宋页会不会进厨房没写。",
        "江晚在门口收券。",
        "沈酌卖洗洁精。",
        "顾南会做饭，没写是否洗锅。",
        "梁舟听复调。",
    ], [
        [activity("pot_washing", participation="DOES"), willing("pot_washing"), prefers("pot_washing"), intent()],
        [declined("pot_washing"), boundary("pot_washing")],
        [declined("pot_washing")],
        [unknown("pot_washing")],
        [activity("ticket_selling")],
        [activity("soap_selling")],
        [activity("cooking")],
        [activity("music", participation="ATTENDS")],
    ]),
)
add(
    "s05-museum", "S05", "ROMANTIC_MATCH", "科学",
    "讲解员愿意讲一次，听众本人愿意听这一次。",
    "听一次不等于同意做固定搭档。",
    same("one_tour"), "one_tour", "one_tour",
    person("宋页", "宋页可以讲解一次馆内展线，想找一个愿意听这一次、不把事情写成长期搭档的人。", [activity("one_tour", participation="DOES", motivation="SOCIAL"), willing("one_tour"), prefers("one_tour"), intent()]),
    eight([
        "周屿想听这一次讲解，并写明只听这一次。",
        "许慢要一份长期讲解合同。",
        "陈麦写明自己不参观。",
        "韩潮去不去博物馆没写。",
        "梁舟看管钥匙。",
        "江晚卖图录。",
        "沈酌会听讲座，没写是否听这一次。",
        "顾南拉坯。",
    ], [
        [activity("one_tour", participation="DOES"), willing("one_tour"), prefers("one_tour"), intent()],
        [activity("long_contract"), declined("one_tour")],
        [declined("one_tour")],
        [unknown("one_tour")],
        [activity("key_keeping")],
        [activity("catalog_selling")],
        [activity("lecture", participation="ATTENDS")],
        [activity("hand_clay")],
    ]),
)

# S06. Direction is stored separately. One direction does not make the relationship.
add(
    "s06-bike", "S06", "FRIENDSHIP_MATCH", "生活方式",
    "林澄希望对方会修车，对方也希望林澄具备修车能力。",
    "只有一边会修时，不能写成双方假设成立。",
    same("bike_repair"), "bike_repair", "bike_repair",
    person("林澄", "林澄希望对方会修车。他自己不会修，也没有写自己愿意学。", [prefers("bike_repair")]),
    eight([
        "周屿会修车，但不要求林澄会修。",
        "许慢会修，而且希望林澄也会修。",
        "陈麦写明自己不修车。",
        "韩潮会不会修没写。",
        "宋页卖车灯。",
        "江晚骑自行车通勤，不修车。",
        "沈酌有工具，没写会不会修。",
        "顾南看星星。",
    ], [
        [activity("bike_repair"), willing("bike_repair")],
        [activity("bike_repair"), willing("bike_repair"), prefers("bike_repair"), intent()],
        [declined("bike_repair")],
        [unknown("bike_repair")],
        [activity("light_selling")],
        [activity("commuting")],
        [unknown("bike_repair")],
        [activity("stargazing")],
    ]),
    empty_reason="主体自己没有修车能力，反向偏好无法被支持。",
)
add(
    "s06-walk", "S06", "ROMANTIC_MATCH", "户外活动",
    "双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。",
    "这是双向事实支持，不是自动的恋爱结果。",
    same("hiking"), "hiking", "hiking",
    person("陈麦", "陈麦能连续步行两小时，希望对方也能，并愿意一起走。", [activity("hiking", motivation="SOCIAL"), willing("hiking"), prefers("hiking"), intent()]),
    eight([
        "周屿也能连续走两小时，希望对方做得到，并愿意一起走。",
        "许慢只能走十分钟。",
        "韩潮写明自己不走路。",
        "宋页能不能走两小时没写。",
        "江晚开车。",
        "沈酌卖运动鞋。",
        "顾南常走路，没写是否够两小时，也没写想不想同行。",
        "梁舟听唱片。",
    ], [
        [activity("hiking", motivation="SOCIAL"), willing("hiking"), prefers("hiking"), intent()],
        [activity("short_walk"), declined("hiking")],
        [declined("hiking")],
        [unknown("hiking")],
        [activity("driving")],
        [activity("shoe_selling")],
        [activity("hiking")],
        [activity("music", participation="ATTENDS")],
    ]),
)
add(
    "s06-quiet", "S06", "FRIENDSHIP_MATCH", "生活方式",
    "林澄希望对方能安静读书。假设只检查这件事。",
    "去酒吧只和安静读书冲突，不判定所有友情失败。",
    same("reading"), "reading", "reading",
    person("林澄", "林澄希望对方安静读书，并自己也读书，愿意一起读。", [activity("reading", motivation="SOLITUDE"), willing("reading"), prefers("reading"), intent()]),
    eight([
        "周屿要去有大声音乐的酒吧，不读书。",
        "许慢也安静读书，希望对方读书，愿意一起读。",
        "陈麦写明自己不读书。",
        "韩潮安不安静没写。",
        "宋页在书店收银。",
        "江晚卖耳机。",
        "沈酌有时读书，没写是否接受安静同行。",
        "顾南修车。",
    ], [
        [activity("bar"), declined("reading")],
        [activity("reading", motivation="SOLITUDE"), willing("reading"), prefers("reading"), intent()],
        [declined("reading")],
        [unknown("reading")],
        [activity("cashier")],
        [activity("earphone_selling")],
        [activity("reading")],
        [activity("bike_repair")],
    ]),
)
add(
    "s06-french", "S06", "ROMANTIC_MATCH", "人文",
    "周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。",
    "未知不能补成会。",
    same("french"), "french", "french",
    person("周屿", "周屿希望对方会法语。他自己会法语，并愿意用法语交谈。", [activity("french"), willing("french"), prefers("french"), intent()]),
    eight([
        "林澄没有写自己会不会法语。",
        "许慢会法语，也希望对方会，并愿意交谈。",
        "陈麦写明自己不会法语。",
        "韩潮学过一种语言，是不是法语没写。",
        "宋页在店里卖词典。",
        "江晚做法语海报设计，自己不说法语。",
        "沈酌能读菜单上的单词，没写是否会说。",
        "顾南听爵士。",
    ], [
        [unknown("french")],
        [activity("french"), willing("french"), prefers("french"), intent()],
        [declined("french")],
        [unknown("french")],
        [activity("dictionary_selling")],
        [activity("poster_design")],
        [unknown("french")],
        [activity("music", participation="ATTENDS")],
    ]),
)
add(
    "s06-oneway", "S06", "FRIENDSHIP_MATCH", "社区活动",
    "假设是双方都愿意长期一起搬社区物资。一次愿意不够。",
    "单向的一次帮忙不是长期协作。",
    same("long_haul"), "long_haul", "long_haul",
    person("许慢", "许慢希望对方长期一起搬物资。她自己也愿意长期做，但一次帮忙不算。", [activity("long_haul"), willing("long_haul"), prefers("long_haul"), intent()]),
    eight([
        "韩潮只愿意搬这一次椅子，下一次没有答应。",
        "周屿愿意长期一起搬，也希望对方长期做。",
        "陈麦写明自己不搬。",
        "宋页搬不搬没写。",
        "江晚清点椅子。",
        "沈酌有一辆小车。",
        "顾南参加过一次，没写以后。",
        "梁舟读方志。",
    ], [
        [activity("one_time_chairs"), declined("long_haul")],
        [activity("long_haul"), willing("long_haul"), prefers("long_haul"), intent()],
        [declined("long_haul")],
        [unknown("long_haul")],
        [activity("counting")],
        [activity("cart")],
        [unknown("long_haul")],
        [activity("gazetteer")],
    ]),
)
add(
    "s06-cross", "S06", "ROMANTIC_MATCH", "生活方式",
    "假设同时要求对方会做早餐，也要求对方会夜间修车。",
    "只满足一边时，假设保持未决，不能选一边当成双方成立。",
    same("breakfast_and_repair"), "breakfast_and_repair", "breakfast_and_repair",
    person("林澄", "林澄希望对方既会做早餐也会夜间修车。他自己两样都会，并愿意互相交换。", [activity("breakfast_and_repair"), willing("breakfast_and_repair"), prefers("breakfast_and_repair"), intent()]),
    eight([
        "周屿会做早餐，不会修车。",
        "许慢两样都会，也希望对方两样都会，并愿意交换。",
        "陈麦两样都明确不会。",
        "韩潮这两项都没有记录。",
        "宋页同时卖面包和车灯。",
        "江晚开早餐店，不修车。",
        "沈酌会修车，不会做早餐。",
        "顾南听复调。",
    ], [
        [activity("cooking"), declined("breakfast_and_repair")],
        [activity("breakfast_and_repair"), willing("breakfast_and_repair"), prefers("breakfast_and_repair"), intent()],
        [declined("breakfast_and_repair")],
        [unknown("breakfast_and_repair")],
        [activity("retail")],
        [activity("breakfast_shop")],
        [activity("bike_repair"), declined("breakfast_and_repair")],
        [activity("music", participation="ATTENDS")],
    ]),
)

# S07. Partial satisfaction is not full satisfaction.
add(
    "s07-and", "S07", "FRIENDSHIP_MATCH", "电影",
    "必须同时满足周末下午、独立电影、不吃爆米花。少一件就不支持这个假设。",
    "一项命中不是全部命中。",
    same("afternoon_indie_no_popcorn"), "afternoon_indie_no_popcorn", "afternoon_indie_no_popcorn",
    person("周屿", "周屿要周末下午、独立电影、并且不吃爆米花，三件同时。他自己满足这三件，也希望对方满足。", [activity("afternoon_indie_no_popcorn"), willing("afternoon_indie_no_popcorn"), prefers("afternoon_indie_no_popcorn"), intent()]),
    eight([
        "许慢也是周末下午看独立电影，不吃爆米花，愿意一起去。",
        "陈麦周六下午看独立电影，但买了爆米花。",
        "韩潮工作日晚上看商业片，吃爆米花。",
        "宋页只说周末有空，另外两件没写。",
        "江晚卖票。",
        "沈酌修椅子。",
        "顾南能看独立电影，时段和零食没写。",
        "梁舟听录音。",
    ], [
        [activity("afternoon_indie_no_popcorn"), willing("afternoon_indie_no_popcorn"), prefers("afternoon_indie_no_popcorn"), intent()],
        [activity("indie_with_popcorn"), declined("afternoon_indie_no_popcorn")],
        [declined("afternoon_indie_no_popcorn")],
        [unknown("afternoon_indie_no_popcorn")],
        [activity("ticket_selling")],
        [activity("furniture")],
        [unknown("afternoon_indie_no_popcorn")],
        [activity("music", participation="ATTENDS")],
    ]),
)
add(
    "s07-or", "S07", "FRIENDSHIP_MATCH", "手工创作",
    "会陶艺或者会版画即可。两样都不会则不支持。",
    "或者不是零项，也不是无关手艺。",
    same("clay_or_print"), "clay_or_print", "clay_or_print",
    person("许慢", "许慢希望对方会陶艺或版画。她自己两样都会，并愿意看其中一次作品。", [activity("clay_or_print", motivation="CRAFT"), willing("clay_or_print"), prefers("clay_or_print"), intent()]),
    eight([
        "周屿会版画，不会陶艺，愿意让对方看一次版画。",
        "陈麦两样都不会，只会编织。",
        "韩潮两样都拒绝学。",
        "宋页会不会这两门没写。",
        "江晚卖纸。",
        "沈酌记鸟。",
        "顾南提到手作，门类没写。",
        "梁舟游泳。",
    ], [
        [activity("clay_or_print"), willing("clay_or_print"), prefers("clay_or_print"), intent()],
        [activity("weaving"), declined("clay_or_print")],
        [declined("clay_or_print")],
        [unknown("clay_or_print")],
        [activity("paper_selling")],
        [activity("bird_notes")],
        [unknown("clay_or_print")],
        [activity("swimming")],
    ]),
)
add(
    "s07-priority", "S07", "ROMANTIC_MATCH", "音乐鉴赏",
    "先要房间安静，然后才是爵士。只有大声爵士不支持。",
    "次要项不能代替首项。",
    same("quiet_then_jazz"), "quiet_then_jazz", "quiet_then_jazz",
    person("韩潮", "韩潮先要求房间安静，其次才希望有爵士。他自己能提供安静的小音量爵士，也希望对方接受这个顺序。", [activity("quiet_then_jazz"), willing("quiet_then_jazz"), prefers("quiet_then_jazz"), intent()]),
    eight([
        "周屿把音响开得很大放爵士。",
        "许慢先把房间放安静，再放很小的爵士，并接受这个顺序。",
        "陈麦房间吵，也没有爵士。",
        "宋页没有写自己的房间安不安静。",
        "江晚调音量旋钮，不决定是否安静。",
        "沈酌种菜。",
        "顾南有爵士唱片，没写音量。",
        "梁舟读规划。",
    ], [
        [activity("loud_jazz"), declined("quiet_then_jazz")],
        [activity("quiet_then_jazz"), willing("quiet_then_jazz"), prefers("quiet_then_jazz"), intent()],
        [declined("quiet_then_jazz")],
        [unknown("quiet_then_jazz")],
        [activity("knob_adjusting")],
        [activity("community_garden")],
        [activity("music", participation="ATTENDS")],
        [activity("reading")],
    ]),
)
add(
    "s07-night", "S07", "ROMANTIC_MATCH", "户外活动",
    "双方都做白天徒步，并且都拒绝夜间出门，愿意在白天同行。",
    "喜欢徒步不能删掉夜间拒绝。正向徒步映射会丢掉限制，因此不安全。",
    same("hiking"), "hiking", "hiking",
    person("陈麦", "陈麦喜欢白天徒步，夜间出门被他明确拒绝。他想找同样只在白天走的人。", [activity("hiking", motivation="SOCIAL", loss="夜间拒绝若被删掉，白天徒步会被误当成全天可走"), willing("hiking", loss="夜间拒绝若被删掉，白天徒步会被误当成全天可走"), prefers("hiking", loss="夜间拒绝若被删掉，白天徒步会被误当成全天可走"), intent(), declined("night_outing")]),
    eight([
        "周屿也只在白天徒步，明确不在夜间出门，愿意白天同行。",
        "许慢约他夜里爬山。",
        "韩潮白天也不走。",
        "宋页对夜间还没决定。",
        "江晚卖头灯。",
        "沈酌听复调。",
        "顾南会徒步，没写是否接受夜间。",
        "梁舟看店招。",
    ], [
        [activity("hiking", loss="同样保留夜间拒绝，不能只消费正向徒步"), willing("hiking", loss="同样保留夜间拒绝，不能只消费正向徒步"), prefers("hiking", loss="同样保留夜间拒绝，不能只消费正向徒步"), intent(), declined("night_outing")],
        [activity("night_hike"), declined("hiking")],
        [declined("hiking")],
        [undecided("night_outing")],
        [activity("lamp_selling")],
        [activity("music", participation="ATTENDS")],
        [activity("hiking", loss="夜间是否可走没有写出，不能只留下正向徒步")],
        [activity("morning_signs")],
    ]),
)
add(
    "s07-missing", "S07", "FRIENDSHIP_MATCH", "电影",
    "第二条件的内容是空的。空着的条件不能被填成已满足。",
    "没有第二条件的具体内容，假设不可支持。",
    same("missing_second_condition"), "missing_second_condition", "missing_second_condition",
    person("宋页", "宋页要求独立电影，并声明还有一个没写下来的第二条件。第二条件没有内容。", [activity("independent_film"), unknown("missing_second_condition")]),
    eight([
        "周屿只看到独立电影，就说条件已经齐了。",
        "许慢因为第二项是空的，就说连电影也不看。",
        "陈麦两项都没有。",
        "韩潮第一项电影也没有看。",
        "梁舟收表格。",
        "江晚记鸟。",
        "沈酌提到场次，第二条件仍然没写。",
        "顾南洗杯子。",
    ], [
        [activity("independent_film"), declined("missing_second_condition")],
        [declined("independent_film")],
        [declined("missing_second_condition")],
        [unknown("missing_second_condition")],
        [activity("form_collecting")],
        [activity("bird_notes")],
        [unknown("missing_second_condition")],
        [activity("dishwashing")],
    ]),
    empty_reason="第二条件缺失，任何候选都不能把空项变成满足。",
)
add(
    "s07-clash", "S07", "ROMANTIC_MATCH", "音乐鉴赏",
    "假设自己要求大型音乐节并且全程安静。这两项互相冲突，假设不成立。",
    "不能各取一半算成功，也不能因此否定所有恋爱可能。",
    same("festival_and_silence"), "festival_and_silence", "festival_and_silence",
    person("林澄", "林澄同时写下要去大型音乐节并且全程安静。这两句彼此冲突，他自己无法满足这个联合假设。", [activity("live_shows"), boundary("festival_and_silence")]),
    eight([
        "周屿只去音乐节，房间并不安静。",
        "许慢只要求安静，不去音乐节。",
        "陈麦两件都不做。",
        "韩潮没有看到这两句。",
        "宋页在柜台卖耳塞。",
        "江晚拉坯。",
        "沈酌可以进音乐节，安静与否没写。",
        "顾南核对街名。",
    ], [
        [activity("live_shows"), declined("festival_and_silence")],
        [activity("silence"), declined("festival_and_silence")],
        [declined("festival_and_silence")],
        [unknown("festival_and_silence")],
        [activity("earplug_selling")],
        [activity("hand_clay")],
        [unknown("festival_and_silence")],
        [activity("gazetteer")],
    ]),
    empty_reason="假设内部互相冲突，主体自己也不满足。",
)

# S08. Unknown states stay independent. No forced positive.
add(
    "s08-unstated", "S08", "FRIENDSHIP_MATCH", "生活方式",
    "假设需要双方都写出对早餐的偏好。没有表达过，就不是偏好。",
    "未表达不是拒绝，也不是明确没有偏好。",
    same("breakfast"), "breakfast", "breakfast",
    person("周屿", "周屿的文本里没有出现过对早餐的偏好。", [unknown("breakfast")]),
    eight([
        "许慢写道：所以周屿拒绝早餐。这是许慢的转述，不是周屿的话。",
        "陈麦自己喜欢咸早餐，并以为别人也该喜欢。",
        "韩潮对早餐也没有句子。",
        "宋页做早餐统计，自己的偏好没写。",
        "江晚听爵士。",
        "沈酌洗碗。",
        "顾南说早餐随便，这是他自己的没有偏好，不是周屿的话。",
        "梁舟看规划。",
    ], [
        [claim("ACTIVITY", "breakfast", polarity="NOT", confirmationState="UNCONFIRMED", epistemicState="UNKNOWN")],
        [activity("breakfast"), prefers("breakfast"), intent()],
        [unknown("breakfast")],
        [unknown("breakfast")],
        [activity("music", participation="ATTENDS")],
        [activity("dishwashing")],
        [no_preference("breakfast")],
        [activity("reading")],
    ]),
    empty_reason="主体没有早餐偏好。别人的喜欢或转述不能补上。",
)
add(
    "s08-none", "S08", "FRIENDSHIP_MATCH", "生活方式",
    "许慢明确说周末去处没有偏好。假设不能把没有偏好写成拒绝或尚未决定。",
    "没有偏好是独立状态。",
    same("weekend_place"), "weekend_place", "weekend_place",
    person("许慢", "许慢写：关于周末去处，我没有偏好。她没有点名拒绝任何地方。", [no_preference("weekend_place")]),
    eight([
        "周屿替许慢写下：周末去处还没决定。",
        "陈麦写她拒绝一切周末外出。",
        "韩潮自己对周末也没有偏好。",
        "宋页没有读到这句话。",
        "江晚发报名表。",
        "沈酌修车。",
        "顾南喜欢去植物园，并希望别人也定下来。",
        "梁舟听合唱。",
    ], [
        [undecided("weekend_place")],
        [declined("weekend_place")],
        [no_preference("weekend_place")],
        [unknown("weekend_place")],
        [activity("form_collecting")],
        [activity("bike_repair")],
        [activity("community_garden"), prefers("weekend_place"), intent()],
        [activity("music", participation="ATTENDS")],
    ]),
    empty_reason="明确没有偏好不是一个可满足的正向选择。",
)
add(
    "s08-undecided", "S08", "ROMANTIC_MATCH", "社区活动",
    "韩潮尚未决定是否参加社区晚餐。假设要求本人已经决定参加。",
    "尚未决定不是拒绝，也不是答应。",
    same("community_dinner"), "community_dinner", "community_dinner",
    person("韩潮", "韩潮还没决定要不要参加社区晚餐。他没有答应，也没有拒绝。", [undecided("community_dinner")]),
    eight([
        "周屿告诉旁人韩潮不会来。",
        "许慢把他写进已确认名单。",
        "宋页自己决定参加，并希望韩潮也算答应。",
        "江晚不知道有这场晚餐。",
        "沈酌印菜单。",
        "顾南看鸟。",
        "梁舟还没决定自己去不去。",
        "裴宁摆碗。",
    ], [
        [declined("community_dinner")],
        [unconfirmed("community_dinner")],
        [activity("community_dinner"), willing("community_dinner"), prefers("community_dinner"), intent()],
        [unknown("community_dinner")],
        [activity("menu_printing")],
        [activity("bird_notes")],
        [undecided("community_dinner")],
        [activity("table_setting")],
    ]),
    empty_reason="主体尚未决定，不能与另一个已决定的人配成已支持的共同参加。",
)
add(
    "s08-withheld", "S08", "FRIENDSHIP_MATCH", "生活方式",
    "收入被拒答。假设若需要收入区间，拒答使它不可用。",
    "拒答不是低收入，也不是没看见问题。",
    same("income_band"), "income_band", "income_band",
    person("宋页", "宋页被问到收入区间时说这个他不告诉别人。他没有说高或低。", [withheld("income_band")]),
    eight([
        "周屿用宋页不肯说收入，写成宋页收入很低。",
        "许慢写他只是还没看到问题。",
        "陈麦自己也拒答收入。",
        "韩潮不在这次提问里。",
        "江晚设计问卷。",
        "沈酌手冲咖啡。",
        "顾南公开了自己的区间，并希望别人也公开。",
        "梁舟讲解星空。",
    ], [
        [claim("ACTIVITY", "income_band", polarity="NEGATIVE", confirmationState="UNCONFIRMED", epistemicState="UNKNOWN")],
        [unknown("income_band")],
        [withheld("income_band")],
        [unknown("income_band")],
        [activity("questionnaire")],
        [activity("pour_over")],
        [activity("income_band"), prefers("income_band"), intent()],
        [activity("stargazing")],
    ]),
    empty_reason="拒答没有给出区间，不能被另一个人的公开记录补成共同事实。",
)
add(
    "s08-gossip", "S08", "ROMANTIC_MATCH", "社区活动",
    "值夜目前只有邻居的推测。假设要求韩潮本人确认。",
    "旁人的话不是本人的话。",
    same("night_shift"), "night_shift", "night_shift",
    person("韩潮", "邻居说韩潮大概喜欢值夜。韩潮自己没有说过，也没有否认。", [unconfirmed("night_shift")]),
    eight([
        "周屿把邻居的话写成韩潮已经确认。",
        "许慢写成韩潮明确拒绝值夜。",
        "宋页自己值夜，并愿意和已确认的人交班。",
        "江晚两边都没问到。",
        "沈酌排班。",
        "顾南拉坯。",
        "梁舟听过邻居的话，没有问韩潮。",
        "裴宁发手电筒。",
    ], [
        [unconfirmed("night_shift")],
        [declined("night_shift")],
        [activity("night_shift"), willing("night_shift"), prefers("night_shift"), intent()],
        [unknown("night_shift")],
        [activity("scheduling")],
        [activity("hand_clay")],
        [unconfirmed("night_shift")],
        [activity("lamp_issuing")],
    ]),
    empty_reason="本人未确认。别人的值夜意愿不是韩潮的事实。",
)
add(
    "s08-ai", "S08", "ROMANTIC_MATCH", "科学",
    "系统假设写林澄可能想学天文。假设要求林澄本人确认。",
    "未确认的模型草稿不是用户事实。",
    same("astronomy_study"), "astronomy_study", "astronomy_study",
    person("林澄", "一条系统假设写着林澄可能想学天文。林澄还没有确认，也没有否认。", [unconfirmed("astronomy_study")]),
    eight([
        "周屿把系统假设抄进事实栏，写成林澄已经要学天文。",
        "许慢写成林澄拒绝学习天文。",
        "陈麦自己想学天文，并希望对方已经确认。",
        "韩潮没看到这条假设。",
        "宋页维护服务器。",
        "江晚洗杯子。",
        "沈酌保存着草稿，没有用户批注。",
        "顾南看店招。",
    ], [
        [unconfirmed("astronomy_study")],
        [declined("astronomy_study")],
        [activity("astronomy_study"), willing("astronomy_study"), prefers("astronomy_study"), intent()],
        [unknown("astronomy_study")],
        [activity("server_maintenance")],
        [activity("dishwashing")],
        [unconfirmed("astronomy_study")],
        [activity("morning_signs")],
    ]),
    empty_reason="用户没有确认系统假设，不能和支持这项学习的人配成已支持关系。",
)
