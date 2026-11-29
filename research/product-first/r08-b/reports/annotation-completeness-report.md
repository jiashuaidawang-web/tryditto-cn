# B02.1 标注完整性

标签身份 `PROVISIONAL_GOLD`。独立人工复核：false。

每条自由文本都至少有一个证据片段落在该文本里。选项 claim 的任务类型是 STRUCTURED_OPTION_MAP，不拿来惩罚自由文本多提取。

认识状态计数：`{"OBSERVED": 2386, "UNKNOWN": 20, "CONFLICTED": 18}`。

同义证据保留在 `acceptableEquivalents`。禁止推断包括性格、吸引力、关系成功，以及把转述或注入当成本人决定。

审查如果发现问题，应记录样本 ID 和原因，并新建版本。不要直接改冻结参考答案。
