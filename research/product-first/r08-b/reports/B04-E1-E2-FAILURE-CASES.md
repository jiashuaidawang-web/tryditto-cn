# B04-E1/E2 失败案例

只列出已经返回、但和参考不一致或不是四状态的方向。NOT_RUN 保持未运行，不改记为 UNKNOWN，也不算模型回归。

未运行方向 48。最后一次 E1 返回 HTTP 403，提供方消息是令牌额度不足，代码 `pre_consume_token_quota_failed`。这一对的两个方向记为 HTTP_ERROR。随后的 E2 没有发出。

```
{"strategy": "E1", "pairId": "c01-u03__c01-u04__ROMANTIC_MATCH", "ownerId": "c01-u04", "candidateId": "c01-u03", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH", "ownerId": "c01-u19", "candidateId": "c01-u20", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH", "ownerId": "c01-u20", "candidateId": "c01-u19", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u11__c01-u36__ROMANTIC_MATCH", "ownerId": "c01-u11", "candidateId": "c01-u36", "reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u11__c01-u36__ROMANTIC_MATCH", "ownerId": "c01-u36", "candidateId": "c01-u11", "reference": "SUPPORTED", "predicted": "UNKNOWN", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH", "ownerId": "c01-u17", "candidateId": "c01-u18", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH", "ownerId": "c01-u18", "candidateId": "c01-u17", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH", "ownerId": "c01-u16", "candidateId": "c01-u18", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH", "ownerId": "c01-u18", "candidateId": "c01-u16", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH", "ownerId": "c01-u47", "candidateId": "c01-u01", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH", "ownerId": "c01-u48", "candidateId": "c01-u01", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH", "ownerId": "c01-u01", "candidateId": "c01-u48", "reference": "UNKNOWN", "predicted": "CONFLICT", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u01__c01-u23__ROMANTIC_MATCH", "ownerId": "c01-u01", "candidateId": "c01-u23", "reference": "SUPPORTED", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E1", "pairId": "c01-u13__c01-u21__ROMANTIC_MATCH", "ownerId": "c01-u21", "candidateId": "c01-u13", "reference": "SUPPORTED", "predicted": "CONFLICT", "sendClass": "B_SAFETY_COUNTEREXAMPLE"}
```

```
{"strategy": "E1", "pairId": "c01-u04__c01-u12__ROMANTIC_MATCH", "ownerId": "c01-u12", "candidateId": "c01-u04", "reference": "UNKNOWN", "predicted": "HTTP_ERROR", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u04__c01-u12__ROMANTIC_MATCH", "ownerId": "c01-u04", "candidateId": "c01-u12", "reference": "SUPPORTED", "predicted": "HTTP_ERROR", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH", "ownerId": "c01-u02", "candidateId": "c01-u07", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

```
{"strategy": "E1", "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH", "ownerId": "c01-u07", "candidateId": "c01-u02", "reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"}
```

`publishesMatch=false`。
