# B05 frozen research inputs

版本：`b05-frozen-research-input-0.1`  
日期：`2026-12-02`  
状态：`SYNTHETIC_RESEARCH_ONLY`

本目录只有手写合成夹具，供 B05 合同审查。没有真实用户、生产库或生产 Qdrant 导出。

| 文件 | 内容 |
| --- | --- |
| `B05-FROZEN-RESEARCH-INPUT-MANIFEST.json` | 未锁定的漏斗示例配额、P1–P4 示意权重、效用研究臂，以及 7 条合成记录 |

记录覆盖：双侧已知效用、单侧未知（`value=null`，聚合 `UNDEFINED`）、硬边界否决、`NO_REPLY`、`TIME_CONFLICT`、分方向的单侧接受/拒绝、未曝光且 `CENSORED`。

`usableAsTrainingData=false`。`learningConsent=false`。效用数字是示意，公式 `UNVERIFIED`。`N=100/1000/10000` 只被预约，人口包未建。本轮外部模型调用为 0，B05 优化器未执行。

`publishesMatch=false`. `finalRecommendation=false`.
