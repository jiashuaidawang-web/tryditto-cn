# R08-B 实验目录

这是产品驱动研究的独立实验树。Python 只用于实验调用、数据检查和评估。它不代表 V5 生产技术栈已经选定。

研究基线是 `research/ditto-product-first` 的 `e2044fd58f4d297c5351d4fefa9a4a4932f3cad7`。实验分支是 `research/r08-b-model-validation`。V1 冒烟资产留在 `research/product-first/r08/`，本目录不覆盖它们。

## B01 已经做的事

- 用 Node 原样复现 56 项 V1 冒烟。
- 新增 V2 合成夹具，修正分支、选项、数量与互斥、日期和区间、认识状态、多原因资格、交换稳定性和关系目标假设。
- 年龄和身高的 soft / hard 都是实验配置，两种都跑，都不写成原版规则。
- 关系目标矩阵标记为 `AUTONOMOUS_EXPERIMENT_HYPOTHESIS`。

## B02 已经做的事

冻结了合成开发集、冻结集、安全反例和求解场景。标签身份是 `PROVISIONAL_GOLD`。`r08b-dataset-b02-v1` 保留为诊断样本，不是正式模型验收集。

## B02.1 已经做的事

按独立审计新建 `r08b-dataset-b02-v2`。B03-A 对同一 20 条 Development 样本调用了 LongCat-2.5 和 deepseek-flash 各一次，共 40 次。没有跑 Holdout，没有开始 B04。

```bash
PYTHONPATH=src python3 -m questionnaire.run_b03a
```

默认只打印调用预算，不调用模型。已完成的原始输出在 `runs/b03-a/`。

B02 及以后的模型、召回、推理、决策和学习还没有运行。

## 复现

依赖：Python 标准库，外加 Node.js 18 以上。不需要 `pip install`。本轮记录的版本在 `runtime.txt`。

```bash
node research/product-first/r08/smoke.mjs
cd research/product-first/r08-b
PYTHONPATH=src python3 -m questionnaire.run_b01
PYTHONPATH=src python3 -m questionnaire.run_b011
PYTHONPATH=src python3 -m questionnaire.run_b02
PYTHONPATH=src python3 -m questionnaire.run_b021
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

普通运行只读取已经冻结的 V1、V2、B01.1 和 B02 文件，并在单独的运行目录里写本次结果。它不会重写 fixture，也不会覆盖冻结 manifest。生成新数据和重新冻结要显式执行，不在上面的命令里。

阅读结论在 `BASELINE-UNDERSTANDING.md`。
