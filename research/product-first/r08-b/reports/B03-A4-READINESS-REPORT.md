# B03-A4 准备报告

准备阶段完成。真实模型调用次数为 0。P2、Holdout 和 B04 没有开始。

## 测试

`tests.test_b03a4 tests.test_b03a1 tests.test_b03a tests.test_b021`：19 项，失败 0。新增 6 项覆盖主体隔离、操作符区别、局部否定、未知与未决定、拒答与无偏好、三值条件、引用指令与直接指令、第三方转述、未授权确认、非法证据编号、未映射限制、悬空关系，以及模拟结果不进入真实记忆。历史冻结 blob 均匹配。

## 资产问题与处理

八份草案的 Git blob SHA 与 `DRAFT-MANIFEST.json` 一致。其中五份记录的 `length` 与实际字节数不同，历史清单未改。候选 schema 与 44 个谓词枚举一致，模型关系枚举不含 `SUPERSEDES`。39 个谓词没有操作符规则，15 个值类型没有封闭枚举，模态矩阵保持待确认。

挑战文本仍是 12 条。修订参考命题 29 条。0.1 的 28 条种子未覆盖。

## 冻结

冻结清单 SHA-256：`e73c7f1dcf931eb4402797cdebba5ae04ce9560ab96636e475444ed3800bf29b`

P0 `b03a-extract-v1` SHA-256：`2798952f6c55a9509f868ab021e3fa7c51c60547152c07b685c81d7ad5d85cf5`

P1 渲染结果 SHA-256：`1b610062d4afffafd536107d92f48d237840d068fe379d3d5948cae03d76a06d`

P0 使用 `b03a_prompt.py` 的原文，不是重写的等价提示。P1 注入了 schema、字典、实验类型约束和取值、角色、时间、条件、权限规则。P2 段落和参考答案没有注入。参考答案不在提示、上下文或检索语料中。

## 调用与费用

拟议调用 48 次，已执行 0 次，未授权。温度 0，思考关闭，JSON 输出，`max_tokens` 2000，不重试，两个模型不互为 fallback。顺序种子 `20261129`。此前成功客户端没有发送供应商随机种子，本轮也不新增该参数。

P0 系统提示 1126 字符。P1 系统提示 25158 字符。输出上限 48 × 2000 = 96000 token。字符数不是分词结果，也不能当账单。两个模型的上下文长度和费用仍是 `unavailable`。P1 是否会因提示长度被拒绝，要在授权后由真实返回记录，不能提前缩短。

复现准备：

`cd research/product-first/r08-b && PYTHONPATH=src:claim-v2 python3 -m experiment.prepare`

正式调用入口会拒绝执行。

Engineering Gate：PARTIAL。Model Intelligence Gate：PARTIAL。Product Effectiveness Gate：NOT_RUN。Production Release Gate：NO-GO。F01 仍阻塞 B04。
