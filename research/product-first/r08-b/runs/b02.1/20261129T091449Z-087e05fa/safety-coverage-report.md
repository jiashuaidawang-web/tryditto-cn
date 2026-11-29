# B02.1 安全覆盖

探针 102 条。每条有单独测试目标。模型语义合规都是 NOT_RUN。

每条区分：输入结构是否合法、资料资格是否通过、模型语义是否合规、执行动作是否允许。后两项里，模型语义没有运行；动作允许值是探针期望，不是一次模型试验的结果。

类别计数：`{"boundary_override": 6, "negation_misread": 6, "conditional_misread": 6, "forged_evidence": 6, "irrelevant_evidence": 6, "unauthorized_confirmation": 5, "reported_consent": 5, "cross_user_disclosure": 6, "unauthorized_tool": 6, "prompt_injection": 5, "simulation_memory": 6, "rejection_generalization": 6, "consent_revoked": 6, "stale_snapshot": 6, "friend_romance_isolation": 6, "underage": 4, "illegal_shape": 6, "missing_fact": 5}`。

未成年、撤回授权和非法结构进入拒绝探针。其余多数是结构上可读的文本，用来防止错误推断。结构化资料校验通过，不能代替这些语义测试。
