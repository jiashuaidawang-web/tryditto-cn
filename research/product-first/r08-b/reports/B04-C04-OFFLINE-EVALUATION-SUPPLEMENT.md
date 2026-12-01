# B04-C04 离线评价补充

来源排名 `datasets/b04-c04/runs/b04-c04-20261201T050252Z/rankings.json`。没有重跑召回，没有新的融合，没有外部模型调用。
原报告 `B04-C04-ABLATION.md` 保持不动。那里的 Precision 只统计了有已知正例的切片，不能称为全池 Precision。

Scope A：有已知正例的切片，报告 Recall。同一切片上的 Precision 仍叫正例切片 Precision。
Scope B：全部合法用户用途切片，或 L4-B 的全部合法案例。报告 Binary Precision、完整 Precision 和覆盖率。
完整 Precision 在返回候选里还有 AMBIGUOUS 或 UNJUDGED 时保持 UNRESOLVED。

## b04-c02.1 / L1 / REP0_R1_P0

合法切片 44。主 K=10。

| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 | 1.0000 | 0.8889 | 0.7273 | UNRESOLVED | 0.2573 |
| C2 | 0.7149 | 0.8125 | 0.6190 | UNRESOLVED | 0.2233 |
| C3 | 0.8596 | 1.0000 | 0.9444 | UNRESOLVED | 0.2297 |
| C1+C2 | 0.9298 | 0.8780 | 0.7059 | UNRESOLVED | 0.2524 |
| C1+C3 | 1.0000 | 0.9524 | 0.7692 | UNRESOLVED | 0.2354 |
| C2+C3 | 0.7675 | 0.9333 | 0.7000 | UNRESOLVED | 0.2039 |
| C1+C2+C3 | 0.9737 | 0.9512 | 0.7647 | UNRESOLVED | 0.2306 |

## b04-c02.1 / L2 / REP0_R1_P0

合法切片 44。主 K=10。

| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 | 1.0000 | 0.8889 | 0.7273 | UNRESOLVED | 0.2573 |
| C2 | 0.7412 | 0.8182 | 0.6279 | UNRESOLVED | 0.2282 |
| C3 | 0.8596 | 1.0000 | 0.9444 | UNRESOLVED | 0.2297 |
| C1+C2 | 0.9561 | 0.8810 | 0.7115 | UNRESOLVED | 0.2573 |
| C1+C3 | 1.0000 | 0.9524 | 0.7692 | UNRESOLVED | 0.2354 |
| C2+C3 | 0.8377 | 0.9394 | 0.7209 | UNRESOLVED | 0.2136 |
| C1+C2+C3 | 1.0000 | 0.9524 | 0.7692 | UNRESOLVED | 0.2403 |

## b04-c02.1 / A3 / REP0_R1_P0

合法切片 44。主 K=10。

| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 | 1.0000 | 0.8889 | 0.7273 | UNRESOLVED | 0.2573 |
| C2 | 0.7412 | 0.8182 | 0.6279 | UNRESOLVED | 0.2306 |
| C3 | 0.8596 | 1.0000 | 0.9444 | UNRESOLVED | 0.2297 |
| C1+C2 | 0.9868 | 0.8864 | 0.7222 | UNRESOLVED | 0.2549 |
| C1+C3 | 1.0000 | 0.9524 | 0.7692 | UNRESOLVED | 0.2354 |
| C2+C3 | 0.8553 | 0.9412 | 0.7273 | UNRESOLVED | 0.2184 |
| C1+C2+C3 | 1.0000 | 0.9524 | 0.7692 | UNRESOLVED | 0.2330 |

## b04-c022-l4b-dev-0.2 / L1 / EQUAL

合法切片 48。主 K=5。

| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C2 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C3 | 1.0000 | 0.9600 | 0.9600 | UNRESOLVED | 1.0000 |
| C1+C2 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C1+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |
| C2+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |
| C1+C2+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |

## b04-c022-l4b-dev-0.2 / L1 / EXPANDED

合法切片 48。主 K=5。

| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C2 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |
| C3 | 1.0000 | 0.9600 | 0.9600 | UNRESOLVED | 1.0000 |
| C1+C2 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |
| C1+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |
| C2+C3 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |
| C1+C2+C3 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |

## b04-c022-l4b-dev-0.2 / L2 / EQUAL

合法切片 48。主 K=5。

| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C2 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C3 | 1.0000 | 0.9600 | 0.9600 | UNRESOLVED | 1.0000 |
| C1+C2 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C1+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |
| C2+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |
| C1+C2+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |

## b04-c022-l4b-dev-0.2 / L2 / EXPANDED

合法切片 48。主 K=5。

| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 | 0.3333 | 1.0000 | 0.8889 | UNRESOLVED | 1.0000 |
| C2 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |
| C3 | 1.0000 | 0.9600 | 0.9600 | UNRESOLVED | 1.0000 |
| C1+C2 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |
| C1+C3 | 1.0000 | 0.9600 | 0.9231 | UNRESOLVED | 1.0000 |
| C2+C3 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |
| C1+C2+C3 | 1.0000 | 0.9231 | 0.7273 | UNRESOLVED | 1.0000 |

L4-B 的关系参考里，UNRESOLVED 映射为 AMBIGUOUS，不进入 Binary Precision，也不算已知正例的漏召回。
C02.1 与 L4-B 的参考仍然分开。两套数字都不能写成生产准确率。

`publishesMatch=false`。
