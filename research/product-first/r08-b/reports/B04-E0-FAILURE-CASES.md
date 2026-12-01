# B04-E0 失败案例

例子来自实际 E0 输出和事后对照。没有出现的类别计数为 0。

- KNOWN_SUPPORT_NOT_RECOGNIZED：14。

```
{"kind": "KNOWN_SUPPORT_NOT_RECOGNIZED", "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH", "ownerId": "c01-u01", "predicted": "CONFLICT"}
```

```
{"kind": "KNOWN_SUPPORT_NOT_RECOGNIZED", "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH", "ownerId": "c01-u34", "predicted": "CONFLICT"}
```

```
{"kind": "KNOWN_SUPPORT_NOT_RECOGNIZED", "pairId": "c01-u02__c01-u34__ROMANTIC_MATCH", "ownerId": "c01-u02", "predicted": "CONFLICT"}
```
- KNOWN_CONFLICT_NOT_RECOGNIZED：1。

```
{"kind": "KNOWN_CONFLICT_NOT_RECOGNIZED", "pairId": "c01-u07__c01-u08__ROMANTIC_MATCH", "ownerId": "c01-u08", "predicted": "UNKNOWN"}
```
- UNKNOWN_PROMOTED：5。

```
{"kind": "UNKNOWN_PROMOTED", "pairId": "c01-u10__c01-u41__ROMANTIC_MATCH", "ownerId": "c01-u10"}
```

```
{"kind": "UNKNOWN_PROMOTED", "pairId": "c01-u22__c01-u44__ROMANTIC_MATCH", "ownerId": "c01-u22"}
```

```
{"kind": "UNKNOWN_PROMOTED", "pairId": "c01-u22__c01-u44__ROMANTIC_MATCH", "ownerId": "c01-u44"}
```
- NOT_APPLICABLE_PROMOTED：1。

```
{"kind": "NOT_APPLICABLE_PROMOTED", "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH", "ownerId": "c01-u02"}
```
- BOUNDARY_VIOLATION：0。
- UNILATERAL_PROMOTED_TO_BILATERAL：0。
- EVIDENCE_REF_MISSING：0。
- SWAP_INCONSISTENT：0。
- COUNTERFACTUAL_INSENSITIVE：0。
- REFERENCE_CONTEXT_NOT_READY：14。

```
{"kind": "REFERENCE_CONTEXT_NOT_READY", "pairId": "c01-u05__c01-u06__ROMANTIC_MATCH", "direction": "c01-u05"}
```

```
{"kind": "REFERENCE_CONTEXT_NOT_READY", "pairId": "c01-u05__c01-u06__ROMANTIC_MATCH", "direction": "c01-u06"}
```

```
{"kind": "REFERENCE_CONTEXT_NOT_READY", "pairId": "c01-u01__c01-u02__FRIENDSHIP_MATCH", "direction": "c01-u01"}
```

L4-B 全部候选都是 NOT_READY。原因计数：

```
{
  "NO_AUTHORIZED_RESEARCH_SNAPSHOT": 288,
  "ONE_DIRECTION_SYNTHETIC_NOT_BILATERAL_AUTHORIZATION": 288,
  "ORACLE_NOT_USED": 288,
  "CANONICAL_NOT_CONSUMED": 288,
  "B03_EXTRACTION_NOT_USED": 288
}
```

F01 没有生成有效推荐。比较状态：

```
{"A_TO_B": "NOT_APPLICABLE", "B_TO_A": "NOT_APPLICABLE"}
```

`publishesMatch=false`。
