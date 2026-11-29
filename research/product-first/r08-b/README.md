# R08-B 实验目录

这是产品驱动研究的独立实验树。Python 只用于实验调用、数据检查和评估。它不代表 V5 生产技术栈已经选定。

研究基线是 `research/ditto-product-first` 的 `e2044fd58f4d297c5351d4fefa9a4a4932f3cad7`。实验分支是 `research/r08-b-model-validation`。V1 冒烟资产留在 `research/product-first/r08/`，本目录不覆盖它们。

## B01 已经做的事

- 用 Node 原样复现 56 项 V1 冒烟。
- 新增 V2 合成夹具，修正分支、选项、数量与互斥、日期和区间、认识状态、多原因资格、交换稳定性和关系目标假设。
- 年龄和身高的 soft / hard 都是实验配置，两种都跑，都不写成原版规则。
- 关系目标矩阵标记为 `AUTONOMOUS_EXPERIMENT_HYPOTHESIS`。

B02 及以后的模型、召回、推理、决策和学习还没有运行。

## 复现

依赖：Python 标准库，外加 Node.js 18 以上。不需要 `pip install`。本轮记录的版本在 `runtime.txt`。

```bash
node research/product-first/r08/smoke.mjs
cd research/product-first/r08-b
PYTHONPATH=src python3 -m questionnaire.run_b01
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

第二条命令会重写：

- `datasets/fixtures-v2.json`
- `datasets/manifests/fixtures-v2.sha256.json`
- `reports/questionnaire-validation-report.json`
- `reports/regression-results.json`
- `reports/B01-REPORT.md`
- `runs/b01-run.json`

阅读结论在 `BASELINE-UNDERSTANDING.md`。
