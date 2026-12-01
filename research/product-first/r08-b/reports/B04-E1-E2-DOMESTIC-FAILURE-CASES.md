# B04-E1/E2 国内失败案例

NOT_RUN 保持未运行，不改记为 UNKNOWN，也不算模型回归。空 content 在推理 token 占满 max_tokens 时记 CONTENT_CONSUMED_BY_REASONING。

## hy4-flash

未运行 0。已返回但不一致 36。

```
{"strategy": "E1", "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u11__c01-u12__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u11__c01-u12__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u11__c01-u36__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "UNKNOWN", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "UNKNOWN", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "CONFLICT", "predicted": "SUPPORTED", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u23__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "SUPPORTED", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E1", "pairId": "c01-u13__c01-u21__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "SUPPORTED", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E1", "pairId": "c01-u04__c01-u12__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u03__c01-u04__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "UNKNOWN", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u11__c01-u36__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "UNKNOWN", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u01__c01-u42__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "CONFLICT", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u01__c01-u42__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "CONFLICT", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E2", "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u01__c01-u23__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "SUPPORTED", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E2", "pairId": "c01-u13__c01-u21__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "SUPPORTED", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E2", "pairId": "c01-u04__c01-u12__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH", "direction": "A_TO_B", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E2", "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH", "direction": "B_TO_A", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

`publishesMatch=false`。
