# V5 Feedback Event and Label Contract

版本：`v5-feedback-event-and-label-contract-0.1`  
日期：`2026-12-02`  
状态：`RESEARCH_CONTRACT` / 标签语义 `UNVERIFIED`（未经过真实标注员复核）  
本轮外部模型调用：`0`。无标签写入生产，无训练。

## 1. 标签枚举

每条标签绑定一个 `direction` 与一个 `subjectUserId`。关系标签回答「这一方向上观察到什么」，不回答「这个人值多少分」。

| label | 默认关系含义 | 默认可作关系负样本 |
| --- | --- | --- |
| `MUTUAL_ACCEPT` | 双方接受匹配；初步兴趣得到支持 | 否 |
| `ONE_SIDED_REJECT` | 仅记录拒绝方该方向；原因可 `UNKNOWN` | 仅该方向，且需成熟 |
| `ONE_SIDED_ACCEPT` | 仅记录接受方该方向 | 否 |
| `NO_REPLY` | 未知 | 否 |
| `NO_EXPOSURE` | 未进入曝光 | 否 |
| `TIMEOUT` | 窗口结束仍无动作 | 否 |
| `CANCEL` | 看 `reasonClass` | 仅当 `reasonClass=RELATIONSHIP` 且已确认 |
| `TIME_CONFLICT` | 时间可行性 | 否 |
| `WITHDRAW` | 撤回授权或退出本轮 | 否 |
| `DATE_COMPLETED` | 约会发生 | 否；本身不是正负关系标签 |
| `MEET_AGAIN_WILLING` | 该方向愿意再见面 | 否 |
| `MEET_AGAIN_UNWILLING` | 该方向不愿再见面；仍要原因码 | 是，该方向，且需成熟 |

`MUTUAL_ACCEPT` 写两条方向行，或写一条成对行并展开为两个方向指针。展开后两边标签相同，是因为两边都观察到接受，不是复制单侧标签。

## 2. 方向隔离

| 规则 | 合同 |
| --- | --- |
| 交叉复制 | 禁止把 A→B 的标签写入 B→A |
| 单侧拒绝 | B 拒绝只产生 B 方向的 `ONE_SIDED_REJECT`；A 方向保持 A 自己的观察 |
| 未回复 | `NO_REPLY` 不推断为 `ONE_SIDED_REJECT` |
| 未曝光 | `NO_EXPOSURE` 不进入关系损失 |
| 时间冲突 | `TIME_CONFLICT` 进入可行性分析，不进入关系效用负样本 |
| 一次失败 | 不泛化为「不喜欢某类人」；个人知识更新只接受已确认的具体偏好 |

## 3. 成熟与删失

`LearningSample.maturity`：

| 值 | 含义 | 训练 |
| --- | --- | --- |
| `IMMATURE` | 结果窗口未关闭 | 排除 |
| `CENSORED` | 同意撤销、对手方缺失、窗口被截断、快照缺失 | 排除 |
| `MATURE` | 窗口关闭且同意仍有效 | 仅在 `LearningConsent.granted=true` 时进入对应闭环 |

未曝光、未回复、超时、时间冲突即使窗口已关闭，关系标签仍是「非关系负样本」。它们可以出现在覆盖、等待和可行性报表中。

取消原因类：`RELATIONSHIP` | `TIME_FEASIBILITY` | `USER_STATE` | `COMMUNICATION` | `EXTERNAL` | `UNKNOWN`。`UNKNOWN` 保持未知，不填成拒绝。

## 4. 同意

| 同意 | 允许 | 不允许 |
| --- | --- | --- |
| 匹配同意 | 进入候选与邀请状态机研究 | 自动进入训练集 |
| `LearningConsent` | 按 `purpose` 进入 `PERSONAL` 或 `GLOBAL` 样本 | 覆盖硬边界；覆盖对方画像 |
| 撤销 | 数据集版本 `REBUILD_REQUIRED` | 把撤销前样本静默留在新版本 |

模型生成的场景、审查和假设文本：`hypothetical=true`，`realConsent=false`，不能当作 FeedbackEvent。

## 5. 与效用的边界

反馈标签不反写成 0–100 效用，也不把效用分数当成 `P(A accepts B)` 等概率。概率目标只属于未来已授权、已校准的模型阶段，见学习路线 S3/S4。联合结果不假设独立。

## Gate

| gate | status |
| --- | --- |
| publishesMatch | false |
| finalRecommendation | false |
| labels are human gold | false |
| real feedback learning | false |

`publishesMatch=false`. `finalRecommendation=false`.
