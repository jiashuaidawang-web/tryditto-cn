# B04-E1/E2 实验协议

运行 `b04-e1-e2-20261201T064814Z`。提示 `b04-e1-e2-prompt-0.1`。输出 `b04-e1-e2-output-0.1`。聚合 `b04-e0-relationship-comparison-0.1`。
模型请求名 `claude-sonnet-4-6`。提供方 `api.gpt.ge`。地址 `https://api.gpt.ge/v1/chat/completions`。身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。
上一轮 `b04-e1-e2-20261201T061857Z` 打到 api.vveai.com，探针 HTTP 401。本轮改用项目负责人给出的 api.gpt.ge。模型名没有更换。
冻结队列文件的 approved 字段保持 false。这一轮的发送许可只记在运行清单里。
E1 先对全部可发送对各调用一次，同时要求两个方向。E2 在全部 E1 之后进行，每对两个独立请求，汇总前互不可见，不把 E1 输出送入 E2，也不增加模型汇总调用。
对照状态使用已冻结的关系聚合：非相似度假设里冲突优先，其次支持，其次未知，否则不适用。相似度重叠本身不提升关系对照状态。
模型自己的 overallRelationship 原样保留，不覆盖程序算出的 comparisonStatus。
温度 0 只表示请求了低随机性。若探针返回温度不支持，随后请求省略温度。这不表示结果绝对确定。
安全反例会发送，但单独计数，不混入合法候选指标。不可发送的冻结对保持 NOT_RUN，不替换样本。

`publishesMatch=false`。
