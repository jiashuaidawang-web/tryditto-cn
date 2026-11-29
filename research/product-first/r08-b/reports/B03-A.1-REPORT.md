# B03-A.1 报告：离线仲裁与评估器修复

运行 `20261129T103808Z-35a0b4aa`。源运行 `20261129T100858Z-cf98370f` 没有被覆盖。新增模型调用 0。

仲裁身份是 `PROVISIONAL_ADJUDICATION`。这不是独立人工金标。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：PARTIAL。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

没有 Prompt V2，没有 Holdout，没有 B04。F01 仍阻塞正式关系实验。

## 新旧指标

旧指标来自原运行归档。新指标只把一对一的 SEMANTIC_EQUIVALENT 当作 TP，把 MODEL_ERROR 当作 FP。未决和协议歧义进入区间，不静默丢弃。

- LongCat-2.5 旧原始 Precision/Recall/F1 0.455/0.378/0.413。 新 Precision/Recall/F1 0.450/0.118/0.188。 覆盖率 0.426。Precision 区间 0.097–0.882。 Recall 区间 0.118–0.513。 TP/FP/FN 9/11/67。 重复 0。漏标候选 1。参考答案问题 0。协议歧义 19。未决 73。
- deepseek-flash 旧原始 Precision/Recall/F1 0.621/0.486/0.546。 新 Precision/Recall/F1 0.500/0.158/0.240。 覆盖率 0.455。Precision 区间 0.120–0.880。 Recall 区间 0.158–0.684。 TP/FP/FN 12/12/64。 重复 0。漏标候选 1。参考答案问题 0。协议歧义 21。未决 76。

## 校验器

旧拒绝、新判定为支持或部分支持：2。旧接受、新判定为矛盾：0。旧接受、新判定为未验证：56。允许生效的 Claim：11。未验证不能生效。

可能的边界方向反转：0。个人边界的来源说明不计入反转。

## UNKNOWN

UNKNOWN 评价机会 4，对应 2 个参考目标，每个模型各计一次。说出未决定 4。把值标成 UNKNOWN 2。完全遗漏 0。分母包含遗漏。

D08 的两个模型都保留了「还没选」，认识论状态仍是 OBSERVED。C04 的两个模型把值标成 UNKNOWN。前者是已经说出的未决定，后者是取值未知。

工作表 195 行。盲审文件不写模型名。

C05 的 DeepSeek 输出同时有两条 OBSERVED 和一条 CONFLICTED。原报告漏了第三条。两条原句保留，冲突另作 ConflictRelation 提案。
