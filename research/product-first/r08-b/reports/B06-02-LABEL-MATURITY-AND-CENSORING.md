# B06-02 Label Maturity and Censoring

## 多任务目标（未训练）

| 任务 | 含义 |
| --- | --- |
| DMM-01 | Directional Acceptance |
| DMM-02 | Mutual Acceptance |
| DMM-03 | Date Conversion |
| DMM-04 | Relationship Continuation |
| DMM-05 | Personalized Candidate Ranking |

联合结果不采用未验证的独立概率乘积。

## 标签状态分布（合成）

| 状态 | 数量 |
| --- | ---: |
| POSITIVE | 607 |
| NEGATIVE | 167 |
| UNKNOWN | 678 |
| NOT_EXPOSED | 2127 |
| NOT_APPLICABLE | 1249 |
| IMMATURE | 135 |
| CENSORED | 797 |

成熟度：MATURE / IMMATURE / CENSORED 分计。

## 规则要点

- 未曝光 → `NOT_EXPOSED`，不作负样本  
- 无回复/超时 → `UNKNOWN`，不作明确拒绝  
- 时间取消 → 可行性范围，不作关系效用负样本  
- 单侧拒绝 → 仅该方向接受任务负向；不自动污染全部后续目标  
- 窗口未关 → `IMMATURE`  
- 授权撤回 → `CENSORED`  
- 禁止统一 SUCCESS/FAILURE 覆盖多目标  

观察窗口为预冻结合成参数（邀请 72h / 约会 336h / 再见面 48h），不锁定生产时长。
