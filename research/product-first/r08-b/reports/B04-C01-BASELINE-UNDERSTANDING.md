# B04-C01 基线理解与资产清单

日期：2026-11-30。阶段：R08-B / B04-C01。这是 Candidate Discovery 的开发研究基线，不是正式模型验收，也不是生产发布。

## 执行前状态

- 仓库：`jiashuaidawang-web/tryditto-cn`
- 分支：`research/r08-b-model-validation`
- 审计基线：`2bbdcb6056d8612c3b1d95007ba5ac5b10cff41a`
- 本地在开始写 C01 时位于该审计基线。远端比本地多一个提交 `0a8ab4289d4c10464230e8d516ae3fd8f3c0087e`，只把 `deploy/.env.v3.example` 的注释空格改了一处。C01 提交放在这个远端提交之上，避免推送时分叉。
- 上一轮 F01 结论保持不变：四项指定修复已由 ChatGPT 做静态源码复审。Cursor 当时报告 9/9 反例、73/73 全量回归、历史冻结失败数 0。ChatGPT 没有独立重跑 Python，也没有重算全部 Hash。开发研究是 CONDITIONAL GO。生产仍是 NO-GO。正式模型验收未通过。

## 源码里的两道门

关系研究在源码里已经分成历史回放和严格消费，但还没有候选发现。

`validate_research_snapshot` 只检查信封。`NEED_CLARIFICATION` 和 `BLOCKED` 可以没有结构问题。`recommendation_blocking_problems` 才决定这份快照能不能用于推荐。空的结构问题、保存下来的 `usableForRecommendation` 和空 `problems` 都不授予推荐资格。明确撤回仍是硬阻断。

`project_frozen_replay` 只回放冻结语义标签，不接收快照，输出 `consumptionMode=FROZEN_REPLAY`。`project_relationship_research` 没有回放开关。缺快照时不能退回冻结回放，也不能把有效 `RECOMMEND`、`EXPLORE` 或研究候选池放行。

低层 `project_dataset` 和 `project_directions` 的默认值仍是 `FROZEN_REPLAY`。这是为了保住既有闸门测试和 240 个方向的历史对账。它不是候选发现的入口。

`mayEnterCandidatePool` 位于双向关系判断之后。它要求双方都是有效 `RECOMMEND`，再加上回执、快照和唯一 pair 元数据。候选发现如果直接用这个标志，就会把“还没有语义判断”的合格用户挡在召回之前，或者为了进入现有入口而伪造 `RECOMMEND`。本轮因此另建 Discovery Pool。`project_relationship_research` 继续作为关系判断之后的严格投影入口。

## 产品位置

路线图把 S2 定为：先有小池 C0 全量资格参考，再准备 C1 结构、C2 向量、C3 共同或互补体验、C4 融合。R03 的八阶段把确定性资格放在候选发现之前，候选发现本身不预定算法。R05 把 Similarity、Complementarity、Preference Satisfaction、Compatibility、Shared Possibility 分开。兴趣沿 Activity、Participation、Motivation、Shared Intention 四层表达。`SHARED`、`COMPLEMENTARY`、`EXPLORATORY`、`CONFLICTING`、`UNKNOWN` 是体验关系，不是双方满意的结论。向量只是将来的派生索引，不是权威用户知识。

自身知识和伴侣偏好在 Claim 上用 `subject` 区分。软偏好不是硬过滤。`UNKNOWN`、拒答、`NO_PREFERENCE` 和已确认事实保持不同。`AI_CANDIDATE` 不能进入可推荐知识。

## 本轮开始时已有的资产

- B02 V2 冻结关系、Holdout 清单和历史 SHA 未改。
- B04-F01 投影：240 个方向，120 对。原始 RECOMMEND 99。有效 RECOMMEND 28。RECOMMEND 转 WAIT 49。RECOMMEND 转 REJECT 22。研究候选池 HP-055、HP-084、HP-101。`publishesMatch=false`。
- 研究快照、方向回执和严格研究入口已经可以复用。方向回执只接受 `REVIEWED_SYNTHETIC` / `SYNTHETIC_RESEARCH` 和 `DETERMINISTIC_QUESTIONNAIRE` / `DETERMINISTIC_QUESTIONNAIRE`。

## 本轮新增的资产

- `relationship_b04/discovery.py`：前置研究资格和 C0 枚举。
- `relationship_b04/retrieval.py`：C1–C4 接口。比较状态是 `NOT_RUN`。
- `relationship_b04/evaluation.py`：与数据集隔离的评估器。
- `relationship_b04/build_c01.py`：48 人合成开发集、分开存放的参考和 C0 摘要。
- `datasets/b04-c01/`：人口、五类参考和 Manifest。
- `tests/test_b04_c01.py`。
- 本目录下的 C01 合同、协议、评估和准备报告。

这些资产不读取 Holdout 标签，不调用 `project_frozen_replay` 或 `project_dataset`，也不把合成案例写成真实用户匹配。
