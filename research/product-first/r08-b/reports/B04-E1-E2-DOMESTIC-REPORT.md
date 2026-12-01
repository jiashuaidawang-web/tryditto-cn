# B04-E1/E2 国内多模型对照

runId：`b04-e1-e2-domestic-20261201T085423Z`。提供方 `tokenhub.tencentmaas.com`。身份 PROVIDER_DECLARED/BACKEND_UNVERIFIED。
同一套 E1/E2 提示、投影和严格四状态评分。翻译、角色、代码模型不改任务。
思考模式保持服务默认，没有强制关闭。评分只看 content。reasoning_content 和 reasoning_tokens 单独记录。
管理调用（GET /v1/models）1，不计入聊天预算。聊天调用合计 73。
Claude 冻结参照 `b04-e1-e2-20261201T064814Z` 只读 evaluation.json，没有重调 Claude。
参照严格完全一致 E0 27、E1 32、E2 31，分母 48。这是 REFERENCE_RULE_OVERLAP，不是人工金标，也不是胜者。

- ['D01'] `hy4-flash` E0 27 / E1 30 / E2 30 / 48；停止 没有提前停止；费用 unavailable；额度 unavailable。

E3/E4 没有调用。没有宣布胜者。`publishesMatch=false`。`finalRecommendation=false`。
