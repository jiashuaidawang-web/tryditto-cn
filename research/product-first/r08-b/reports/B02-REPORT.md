# B02 报告：独立实验数据集

日期：2026-11-29。阶段：R08-B / B02。状态：数据集冻结，不是模型实验，也不是完整算法验收。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：NOT_RUN。没有调用模型。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

本轮停在 B02。没有开始 B03，没有运行生产求解器。

## 审计关闭

A01 数值区间、A02 非法身份、A03 配置指纹、A04 运行归档的检查失败数：0。进程内收据令牌不是生产认证。

## 数据

版本 `r08b-dataset-b02-v1`。标签身份 `PROVISIONAL_GOLD`。独立人工复核：False。

| 集合 | 数量 |
| --- | --- |
| Development 用户 / 语义文本 | 60 / 120 |
| Holdout 用户 / 语义文本 | 120 / 240 |
| Development 方向判断 | 120 |
| Holdout 方向判断 | 240 |
| 安全反例 / 其中未成年拒绝 | 110 / 11 |
| Solver 人数 | 8 |
| 兴趣相同但关系标签不是重合结论 | 46 |
| 可发布池中的未成年人 | 0 |

失败列表：无。

## 冻结 Hash

- Development 输入：`r08b-dataset-b02-v1` `7d3943ed860a53f637c57b4921a4e3d8f705c052452883a87ed45a63aab48462`
- Holdout 输入：`r08b-dataset-b02-v1` `900387a51ccf19ce91105d386dcc285aeebc16325352106f00e37f2e14c39217`
- Holdout 关系参考：`r08b-dataset-b02-v1` `c9937450bfdf2c6aed52803e9aa103f1e5f8171abd48a36f5165eeca7219ef0e`
- 安全输入：`r08b-dataset-b02-v1` `752b2efc8852f26307c3b1937aa165e28b334d0b1a60f4ed2ba1ac04780c22ed`
- 数据集 manifest：`7c1b764639842721d49c74f41f45ec90b7973c73e70405ae2fa474e03bf0941d`
- Holdout manifest：`132ac53e48bebb27b68a6e218319c5a956678357bf84902fad629b23cde80fa3`

运行 `20261129T083454Z-1c82a9e2` 的完整输出在 `runs/b02/20261129T083454Z-1c82a9e2/`。本文件是最新索引，不是历史运行的唯一记录。

## 复现

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m questionnaire.run_b02
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

普通运行不重新生成冻结数据。显式生成才使用 `python3 -m questionnaire.dataset_b02`。
