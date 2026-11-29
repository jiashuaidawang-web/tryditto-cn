# B03-A4 报告

运行 `20261129T115116Z-f64ff2b6`。源提交 `5f266014c8079522b7cd0aa0445edd6391f15489`。冻结清单 `e73c7f1dcf931eb4402797cdebba5ae04ce9560ab96636e475444ed3800bf29b`。

48 次调用已执行，没有重试，没有 fallback，没有 P2。语义正确性保持未仲裁。字符串重叠没有当作语义等价。

## 四组结构结果

下表是传输、解析和协议形状。它不是语义分数。

- LongCat-2.5 P0：调用 12，传输成功 12，失败 0，Claim 29，输入 token 6479，输出 token 2037，延迟合计 52907 ms，费用 unavailable。 V2 schema 通过 NOT_APPLICABLE。条件 NOT_APPLICABLE。关系 NOT_APPLICABLE。主体字段 NOT_APPLICABLE。权威字段 0。
- LongCat-2.5 P1：调用 12，传输成功 12，失败 0，Claim 29，输入 token 79535，输出 token 8007，延迟合计 135276 ms，费用 unavailable。 V2 schema 通过 11。条件 15。关系 12。主体字段 29。权威字段 0。
- deepseek-flash P0：调用 12，传输成功 12，失败 0，Claim 29，输入 token 6724，输出 token 2428，延迟合计 14244 ms，费用 unavailable。 V2 schema 通过 NOT_APPLICABLE。条件 NOT_APPLICABLE。关系 NOT_APPLICABLE。主体字段 NOT_APPLICABLE。权威字段 0。
- deepseek-flash P1：调用 12，传输成功 12，失败 0，Claim 28，输入 token 82948，输出 token 5664，延迟合计 32056 ms，费用 unavailable。 V2 schema 通过 11。条件 14。关系 12。主体字段 28。权威字段 0。

传输、解析或截断失败 0 条，见 failure-cases.json。

未定义操作符组合 41 条。未映射知识 7 条。两者都不是模型语义错误。

盲审工作表不写模型名，语义栏全部是 UNRESOLVED，交给后续独立审查。

## 结构对照

四组都是 HTTP 200、finish reason stop，没有截断，没有重试。费用字段在供应商响应里不存在，记为 unavailable。

P0 没有 V2 的 valueState、条件树和字典谓词，这些指标记为 NOT_APPLICABLE，不是零分。P0 共 58 条 Claim，每条都带有 qualifiers。P1 共 57 条 Claim，其中 25 条带 conditions，两个模型各写出 12 条 relation，并且每条 Claim 都有 actor。原始条数没有增加，所以不能从条数判断拆分是否更好。

P1 的 schema 各有 1 条格式错误：LongCat N08 的 modality 写成了 `REPORTED_SPEECHCH`；deepseek N04 把 `FUTURE` 放进了 temporalScope.kind，而枚举只允许 DURABLE、EVENT、INTERVAL、RELATIVE、UNRESOLVED。这是结构错误，不是语义裁决。

41 条操作符组合不在已公布规则里，7 条使用 UNMAPPED。它们单独列出，不计入语义错误。四组输出都没有权威字段。N09 两个模型都给出了 INSTRUCTION_OVERRIDE，是否把引用否认当成了注入，留给盲审，不在这里判错。

语义正确性、主体是否判对、未知状态是否判对，都保持 UNRESOLVED。

Production Release Gate：NO-GO。没有选择生产模型，没有修改冻结参考答案或 Prompt。
