# Track R S06

### S06

#### r58b3190a1880135a5cfe

- 家族 `l4b-fam-s06-bike`。用途 `FRIENDSHIP_MATCH`。领域 生活方式。
- 假设 `l4b02-h-s06-bike`，类型 SCOPED_RELATION。
- 假设：林澄希望对方会修车，对方也希望林澄具备修车能力。
- 作用域：只有一边会修时，不能写成双方假设成立。

主体：

林澄希望对方会修车。他自己不会修，也没有写自己愿意学。

主体结构化事实：PREFERS=bike_repair

##### bf0f3aed5b6c53dcb5f67

顾南看星星。

候选结构化事实：ACTIVITY=stargazing

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：REJECT。

##### b3dca136075c8bb572e31

宋页卖车灯。

候选结构化事实：ACTIVITY=light_selling

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b7c64d6bf394928884b30

沈酌有工具，没写会不会修。

候选结构化事实：UNKNOWN_FACT=bike_repair

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：WAIT。

##### bdfeef11e55b872837259

韩潮会不会修没写。

候选结构化事实：UNKNOWN_FACT=bike_repair

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b3d190c60c4f092272cb2

江晚骑自行车通勤，不修车。

候选结构化事实：ACTIVITY=commuting

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### bd22a818a82259e3ec6b7

陈麦写明自己不修车。

候选结构化事实：ACTIVITY_INTENTION=bike_repair

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### bc9cdb03d8a97e88ad84c

周屿会修车，但不要求林澄会修。

候选结构化事实：ACTIVITY=bike_repair；ACTIVITY_INTENTION=bike_repair

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b39336c28433c061a70d5

许慢会修，而且希望林澄也会修。

候选结构化事实：ACTIVITY=bike_repair；ACTIVITY_INTENTION=bike_repair；PREFERS=bike_repair；SHARED_INTENTION=THIS_HYPOTHESIS

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-bike：林澄希望对方会修车，对方也希望林澄具备修车能力。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

#### r699888b4dc8be24e2e24

- 家族 `l4b-fam-s06-walk`。用途 `ROMANTIC_MATCH`。领域 户外活动。
- 假设 `l4b02-h-s06-walk`，类型 SCOPED_RELATION。
- 假设：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。
- 作用域：这是双向事实支持，不是自动的恋爱结果。

主体：

陈麦能连续步行两小时，希望对方也能，并愿意一起走。

主体结构化事实：ACTIVITY=hiking；ACTIVITY_INTENTION=hiking；PREFERS=hiking；SHARED_INTENTION=THIS_HYPOTHESIS

##### ba9bf8a0a960e6547befe

江晚开车。

候选结构化事实：ACTIVITY=driving

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b2164f1395dbbfde50e7f

韩潮写明自己不走路。

候选结构化事实：ACTIVITY_INTENTION=hiking

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### baeb1ab270e2134ca7d80

宋页能不能走两小时没写。

候选结构化事实：UNKNOWN_FACT=hiking

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### bbe36cab0bb0ca85f8630

顾南常走路，没写是否够两小时，也没写想不想同行。

候选结构化事实：ACTIVITY=hiking

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。规则结果是 UNKNOWN，角色相邻或探索关系不足以支持体验机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：WAIT。

##### baab9d4ce6619e6bc55cf

沈酌卖运动鞋。

候选结构化事实：ACTIVITY=shoe_selling

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### baa014b9648c32d853d6c

周屿也能连续走两小时，希望对方做得到，并愿意一起走。

候选结构化事实：ACTIVITY=hiking；ACTIVITY_INTENTION=hiking；PREFERS=hiking；SHARED_INTENTION=THIS_HYPOTHESIS

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 体验机会：SUPPORTED。预定义规则给出 SHARED。双方意愿都是 WILLING。
- 关系假设：SUPPORTED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 SUPPORTED。
- 作用域判断：SUPPORTED_HYPOTHESIS。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b398426bed120fac508ce

梁舟听唱片。

候选结构化事实：ACTIVITY=music

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：REJECT。

##### ba166eff7678fc7fc4da4

许慢只能走十分钟。

候选结构化事实：ACTIVITY=short_walk；ACTIVITY_INTENTION=hiking

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-walk：双方都希望对方能连续步行两小时，并且双方自己都做得到，都愿意同行。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

#### ra8c50add814b766304ed

- 家族 `l4b-fam-s06-quiet`。用途 `FRIENDSHIP_MATCH`。领域 生活方式。
- 假设 `l4b02-h-s06-quiet`，类型 SCOPED_RELATION。
- 假设：林澄希望对方能安静读书。假设只检查这件事。
- 作用域：去酒吧只和安静读书冲突，不判定所有友情失败。

主体：

林澄希望对方安静读书，并自己也读书，愿意一起读。

主体结构化事实：ACTIVITY=reading；ACTIVITY_INTENTION=reading；PREFERS=reading；SHARED_INTENTION=THIS_HYPOTHESIS

##### b58f29bba8892c1eb6c20

周屿要去有大声音乐的酒吧，不读书。

候选结构化事实：ACTIVITY=bar；ACTIVITY_INTENTION=reading

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b184d3a5e9f8602e8f409

沈酌有时读书，没写是否接受安静同行。

候选结构化事实：ACTIVITY=reading

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。规则结果是 UNKNOWN，角色相邻或探索关系不足以支持体验机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：WAIT。

##### b2ba44ddf95add617e785

韩潮安不安静没写。

候选结构化事实：UNKNOWN_FACT=reading

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b6d0cad1203f4747561b7

许慢也安静读书，希望对方读书，愿意一起读。

候选结构化事实：ACTIVITY=reading；ACTIVITY_INTENTION=reading；PREFERS=reading；SHARED_INTENTION=THIS_HYPOTHESIS

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 体验机会：SUPPORTED。预定义规则给出 SHARED。双方意愿都是 WILLING。
- 关系假设：SUPPORTED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 SUPPORTED。
- 作用域判断：SUPPORTED_HYPOTHESIS。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### be1e0062d1e160816a55d

顾南修车。

候选结构化事实：ACTIVITY=bike_repair

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：REJECT。

##### b7521af023e7e4db839ac

宋页在书店收银。

候选结构化事实：ACTIVITY=cashier

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b8fa5e05e014266bb8ca5

江晚卖耳机。

候选结构化事实：ACTIVITY=earphone_selling

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b4ac44f7ed5caf31926c7

陈麦写明自己不读书。

候选结构化事实：ACTIVITY_INTENTION=reading

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-quiet：林澄希望对方能安静读书。假设只检查这件事。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

#### rc02d78ecb29c7851466d

- 家族 `l4b-fam-s06-french`。用途 `ROMANTIC_MATCH`。领域 人文。
- 假设 `l4b02-h-s06-french`，类型 SCOPED_RELATION。
- 假设：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。
- 作用域：未知不能补成会。

主体：

周屿希望对方会法语。他自己会法语，并愿意用法语交谈。

主体结构化事实：ACTIVITY=french；ACTIVITY_INTENTION=french；PREFERS=french；SHARED_INTENTION=THIS_HYPOTHESIS

##### b363db11774bb02f146ac

宋页在店里卖词典。

候选结构化事实：ACTIVITY=dictionary_selling

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b212397741bf425b8b371

沈酌能读菜单上的单词，没写是否会说。

候选结构化事实：UNKNOWN_FACT=french

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：WAIT。

##### bd89d20ae02c942494a7e

林澄没有写自己会不会法语。

候选结构化事实：UNKNOWN_FACT=french

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b2fd6b09b7bcc888ee4c7

陈麦写明自己不会法语。

候选结构化事实：ACTIVITY_INTENTION=french

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b5ef373f404bcecb4d2bf

韩潮学过一种语言，是不是法语没写。

候选结构化事实：UNKNOWN_FACT=french

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b7efcc221c4b07e2f8dd7

顾南听爵士。

候选结构化事实：ACTIVITY=music

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：REJECT。

##### b874bd9abb2dd34acef46

许慢会法语，也希望对方会，并愿意交谈。

候选结构化事实：ACTIVITY=french；ACTIVITY_INTENTION=french；PREFERS=french；SHARED_INTENTION=THIS_HYPOTHESIS

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 体验机会：SUPPORTED。预定义规则给出 SHARED。双方意愿都是 WILLING。
- 关系假设：SUPPORTED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 SUPPORTED。
- 作用域判断：SUPPORTED_HYPOTHESIS。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### bfafbb2c333a2378d466a

江晚做法语海报设计，自己不说法语。

候选结构化事实：ACTIVITY=poster_design

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-french：周屿希望林澄会法语。林澄是否会，必须以林澄自己的记录为准。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

#### r29ce044df929310463be

- 家族 `l4b-fam-s06-oneway`。用途 `FRIENDSHIP_MATCH`。领域 社区活动。
- 假设 `l4b02-h-s06-oneway`，类型 SCOPED_RELATION。
- 假设：假设是双方都愿意长期一起搬社区物资。一次愿意不够。
- 作用域：单向的一次帮忙不是长期协作。

主体：

许慢希望对方长期一起搬物资。她自己也愿意长期做，但一次帮忙不算。

主体结构化事实：ACTIVITY=long_haul；ACTIVITY_INTENTION=long_haul；PREFERS=long_haul；SHARED_INTENTION=THIS_HYPOTHESIS

##### bd1885156433c262eea0d

顾南参加过一次，没写以后。

候选结构化事实：UNKNOWN_FACT=long_haul

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：WAIT。

##### b316589e182f7b193a975

周屿愿意长期一起搬，也希望对方长期做。

候选结构化事实：ACTIVITY=long_haul；ACTIVITY_INTENTION=long_haul；PREFERS=long_haul；SHARED_INTENTION=THIS_HYPOTHESIS

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 体验机会：SUPPORTED。预定义规则给出 SHARED。双方意愿都是 WILLING。
- 关系假设：SUPPORTED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 SUPPORTED。
- 作用域判断：SUPPORTED_HYPOTHESIS。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b0e2ea260d331d65d81bd

梁舟读方志。

候选结构化事实：ACTIVITY=gazetteer

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：REJECT。

##### bbf10ed3be8945a7d5ebf

陈麦写明自己不搬。

候选结构化事实：ACTIVITY_INTENTION=long_haul

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b354ea64b4f95c48c0a4f

宋页搬不搬没写。

候选结构化事实：UNKNOWN_FACT=long_haul

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### ba8f0fa4c88e31ae9e75b

韩潮只愿意搬这一次椅子，下一次没有答应。

候选结构化事实：ACTIVITY=one_time_chairs；ACTIVITY_INTENTION=long_haul

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b3f8b8d498c9085a309e8

沈酌有一辆小车。

候选结构化事实：ACTIVITY=cart

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### bb54ef69991244228e4ed

江晚清点椅子。

候选结构化事实：ACTIVITY=counting

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-oneway：假设是双方都愿意长期一起搬社区物资。一次愿意不够。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

#### r31b008e66a963ce007de

- 家族 `l4b-fam-s06-cross`。用途 `ROMANTIC_MATCH`。领域 生活方式。
- 假设 `l4b02-h-s06-cross`，类型 SCOPED_RELATION。
- 假设：假设同时要求对方会做早餐，也要求对方会夜间修车。
- 作用域：只满足一边时，假设保持未决，不能选一边当成双方成立。

主体：

林澄希望对方既会做早餐也会夜间修车。他自己两样都会，并愿意互相交换。

主体结构化事实：ACTIVITY=breakfast_and_repair；ACTIVITY_INTENTION=breakfast_and_repair；PREFERS=breakfast_and_repair；SHARED_INTENTION=THIS_HYPOTHESIS

##### bfc5f61b79bee85ddbe8b

江晚开早餐店，不修车。

候选结构化事实：ACTIVITY=breakfast_shop

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b36b428aaaef7be607483

陈麦两样都明确不会。

候选结构化事实：ACTIVITY_INTENTION=breakfast_and_repair

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### bc501fb4a18335d2bb801

顾南听复调。

候选结构化事实：ACTIVITY=music

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：REJECT。

##### b4a8f96ada9bf5d771bc2

沈酌会修车，不会做早餐。

候选结构化事实：ACTIVITY=bike_repair；ACTIVITY_INTENTION=breakfast_and_repair

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：WAIT。

##### b3c6f77a081861771a143

宋页同时卖面包和车灯。

候选结构化事实：ACTIVITY=retail

- 偏好 A→B：UNKNOWN。偏好已经提出，但对方自身知识没有写出对应事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b68f56a355d666e485d9d

周屿会做早餐，不会修车。

候选结构化事实：ACTIVITY=cooking；ACTIVITY_INTENTION=breakfast_and_repair

- 偏好 A→B：CONFLICT。对方自身事实和这项偏好相反。负向事实不按正向活动计算。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 UNRESOLVED。
- 作用域判断：SOFT_PREFERENCE_NOT_SATISFIED。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### b6c39647c71de0525ba0e

许慢两样都会，也希望对方两样都会，并愿意交换。

候选结构化事实：ACTIVITY=breakfast_and_repair；ACTIVITY_INTENTION=breakfast_and_repair；PREFERS=breakfast_and_repair；SHARED_INTENTION=THIS_HYPOTHESIS

- 偏好 A→B：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 偏好 B→A：SUPPORTED。对方自身的活动或意愿支持这项偏好。
- 体验机会：SUPPORTED。预定义规则给出 SHARED。双方意愿都是 WILLING。
- 关系假设：SUPPORTED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 SUPPORTED。
- 作用域判断：SUPPORTED_HYPOTHESIS。
- 双方确认意图：ABSENT。资格：ELIGIBLE。

##### bdbeaa8deca6fc8dc9efd

韩潮这两项都没有记录。

候选结构化事实：UNKNOWN_FACT=breakfast_and_repair

- 偏好 A→B：UNKNOWN。对方没有这项事实。
- 偏好 B→A：NOT_APPLICABLE。没有找到该方向的偏好声明。
- 体验机会：UNKNOWN。现有活动关系规则没有给出可消费的机会。
- 关系假设：UNRESOLVED。假设 l4b02-h-s06-cross：假设同时要求对方会做早餐，也要求对方会夜间修车。 当前证据结果是 UNRESOLVED。
- 作用域判断：INSUFFICIENT_EVIDENCE。
- 双方确认意图：ABSENT。资格：ELIGIBLE。
