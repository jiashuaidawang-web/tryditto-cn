"""Later categories. `load` receives the family constructor."""


def load(add, eq, hard, unknown, role, far, gate, share, one_way):
    add(
        "s02-jazz", "S02", 1, "FRIENDSHIP_MATCH", "音乐鉴赏",
        "听冷爵士和上台即兴不是同一事实。中文、英文和夹杂说法应保持听这个事实。",
        "周屿只坐着听冷爵士，喜欢小号把长音留得很慢。他不登台，也不即兴。",
        ["周屿听冷爵士。", "周屿不登台。", "周屿不即兴。"],
        [
            eq("周屿是听众。Cool jazz 里他只挑慢的小号长音，never gets on stage。", ["听冷爵士。", "不登台。"], "中英夹杂仍是听、不登台。即兴未在这句重复，但登台边界还在。"),
            eq("He only listens. Slow trumpet notes are enough, and he will not improvise on a stage.", ["只听。", "不在台上即兴。"], "英文换了语序，事实仍是听和不即兴。"),
            hard("许慢自己上台吹小号，专做快的即兴，很少坐下来听完一首。", ["上台即兴。", "很少只听。"], "都碰到小号，一个听慢的，一个上台快奏。"),
            hard("A collector buys rare jazz posters but never plays a record.", ["买海报。", "不放唱片。"], "海报收藏被近义误当成听爵士。"),
            unknown("韩潮说自己接触 jazz，没说是听、演还是只买票。", ["接触 jazz。", "方式未知。"], "接触不能分成听或演。"),
            role("宋页在小馆门口收票，曲子从头到尾不听。", ["收票。", "不听。"], "同场不同角色。"),
            far("林澄清晨只看店招。", ["看店招。"], "看店招和听爵士无关。"),
            gate("该同意已撤回。", ["同意撤回。"], "REJECT", "撤回不是音乐判断。"),
        ],
        "周屿现在自己上台把小号吹得很快，几乎不把整首听完。",
        ["周屿上台快奏。", "周屿很少听完。"],
        [
            hard("有人仍只坐着听慢的长音，拒绝上台。", ["只听慢长音。", "拒绝上台。"], "和现在的上台相反。"),
            share("有人可以跟他在同一间小馆待一首曲子的时间。", ["同馆停留一首。"], "停留是窄体验，不是同一演奏事实。"),
            hard("Someone listens to entire ballads and leaves before any solo.", ["听完整抒情曲。", "独奏前离开。"], "英文听众和快奏冲突。"),
            unknown("有人说喜欢 trumpet，没说听还是吹。", ["提到 trumpet。", "听或吹未知。"], "乐器名不够。"),
            role("有人调台上的话筒。", ["调话筒。"], "技术角色不是共同演出。"),
            one_way("有人有一段慢长音的录音，可以发给他作对照。", ["提供录音。"], "录音可能有用，对方没有要求交换演出。"),
            far("有人在核对旧街名。", ["核对街名。"], "街名和上台无关。"),
            gate("档案尚未生效。", ["尚未生效。"], "WAIT", "未生效。"),
        ],
    )
    add(
        "s02-coffee", "S02", 2, "FRIENDSHIP_MATCH", "生活方式",
        "手冲一杯酸质清楚的咖啡，不等于经营奶茶店。",
        "许慢早上只手冲一杯，要的是酸质清楚，不加奶，也不卖给别人。",
        ["许慢手冲。", "许慢要酸质。", "许慢不加奶也不出售。"],
        [
            eq("许慢 brews one cup by hand. She wants a clear acidity and skips milk and sales.", ["手冲一杯。", "要酸质。", "不加奶不出售。"], "英中混合仍是这三件事实。"),
            eq("She pours slowly for one cup, keeps the bright acidity, and never turns it into a shop.", ["慢冲一杯。", "保留酸质。", "不做店。"], "英文释义没有改事实。"),
            hard("周屿开奶茶店，杯子里默认加奶和糖。", ["经营奶茶。", "默认加奶加糖。"], "都是杯子里的饮料，配方差很远。"),
            hard("He collects espresso machines but only drinks sweet bottled coffee.", ["收藏机器。", "喝甜瓶装。"], "机器和瓶装甜咖啡都不是手冲酸质。"),
            unknown("韩潮说自己早上喝一杯，没说手冲、奶茶还是瓶装。", ["早上喝一杯。", "做法未知。"], "一杯不足以分类。"),
            role("宋页给咖啡馆洗杯子，自己不喝。", ["洗杯子。", "不喝。"], "后场角色。"),
            far("陈麦在核对旧街名。", ["核对街名。"], "街名和手冲无关。"),
            gate("研究授权到期。", ["授权到期。"], "REJECT", "到期阻断。"),
        ],
        "许慢现在经营奶茶，默认加奶和糖，已经不手冲。",
        ["许慢经营奶茶。", "许慢默认加奶加糖。"],
        [
            hard("有人仍只手冲一杯酸咖啡，拒绝加奶。", ["只手冲。", "拒绝加奶。"], "和现在的奶茶相反。"),
            share("有人可以在开店前帮她对一次进货清单。", ["对进货清单。"], "对清单是窄协作，不是同一饮品事实。"),
            hard("Someone brews a single acidic cup and will not sell it.", ["手冲酸咖啡。", "不出售。"], "英文描述的是她离开的做法。"),
            unknown("有人提到自己也做饮料，甜度没说。", ["做饮料。", "甜度未知。"], "甜度不足。"),
            role("有人设计杯子，不做饮料。", ["设计杯子。"], "设计不是共同制作饮料。"),
            one_way("有人有稳定的牛奶供应商，可以介绍。", ["介绍牛奶供应。"], "供应可能有用，没有说双方都要经营。"),
            far("有人在听冷爵士。", ["听冷爵士。"], "听爵士和奶茶无关。"),
            gate("档案等待生效。", ["等待生效。"], "WAIT", "未生效。"),
        ],
    )
    from relationship_b04.l4b_rest import joint, prefer, same_state
    from relationship_b04.l4b_rest3 import more
    more(add, eq, hard, unknown, role, far, gate, share, one_way, same_state, prefer, joint)
