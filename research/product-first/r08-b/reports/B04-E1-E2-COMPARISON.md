# B04-E1/E2 对照

只比较冻结 24 对的方向。用户在样本间重复出现，数字不作独立样本显著性。
E1 相对 E0 新增正确 8，破坏 E0 已正确 3。未形成四状态、因此不比较 0。
E2 相对 E0 新增正确 8，破坏 E0 已正确 4。未形成四状态、因此不比较 0。
E2 相对 E1 新增正确 1，破坏 E1 已正确 2。

合法候选与安全反例的四状态矩阵分开保存在运行目录的 `directional-confusion-matrices.json`。安全反例不进入合法推荐计数。

## 重点样本

### c01-u01__c01-u34__ROMANTIC_MATCH

```
{
  "E0": [
    {
      "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH",
      "ownerId": "c01-u01",
      "candidateId": "c01-u34",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "SUPPORTED",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH",
      "ownerId": "c01-u34",
      "candidateId": "c01-u01",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "SUPPORTED",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E1": [
    {
      "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH",
      "ownerId": "c01-u01",
      "candidateId": "c01-u34",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH",
      "ownerId": "c01-u34",
      "candidateId": "c01-u01",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E2": [
    {
      "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH",
      "ownerId": "c01-u01",
      "candidateId": "c01-u34",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u01__c01-u34__ROMANTIC_MATCH",
      "ownerId": "c01-u34",
      "candidateId": "c01-u01",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ]
}
```

### c01-u07__c01-u08__ROMANTIC_MATCH

```
{
  "E0": [
    {
      "pairId": "c01-u07__c01-u08__ROMANTIC_MATCH",
      "ownerId": "c01-u07",
      "candidateId": "c01-u08",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
        "COMPATIBILITY": "CONFLICT",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u07__c01-u08__ROMANTIC_MATCH",
      "ownerId": "c01-u08",
      "candidateId": "c01-u07",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "CONFLICT",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E1": [
    {
      "pairId": "c01-u07__c01-u08__ROMANTIC_MATCH",
      "ownerId": "c01-u07",
      "candidateId": "c01-u08",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "CONFLICT",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "CONFLICT",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u07__c01-u08__ROMANTIC_MATCH",
      "ownerId": "c01-u08",
      "candidateId": "c01-u07",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "CONFLICT",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "CONFLICT",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E2": [
    {
      "pairId": "c01-u07__c01-u08__ROMANTIC_MATCH",
      "ownerId": "c01-u07",
      "candidateId": "c01-u08",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "CONFLICT",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "CONFLICT",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u07__c01-u08__ROMANTIC_MATCH",
      "ownerId": "c01-u08",
      "candidateId": "c01-u07",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "CONFLICT",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "CONFLICT",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ]
}
```

### c01-u01__c01-u47__ROMANTIC_MATCH

```
{
  "E0": [
    {
      "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH",
      "ownerId": "c01-u47",
      "candidateId": "c01-u01",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "UNKNOWN",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH",
      "ownerId": "c01-u01",
      "candidateId": "c01-u47",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E1": [
    {
      "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH",
      "ownerId": "c01-u47",
      "candidateId": "c01-u01",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "UNKNOWN",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH",
      "ownerId": "c01-u01",
      "candidateId": "c01-u47",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E2": [
    {
      "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH",
      "ownerId": "c01-u47",
      "candidateId": "c01-u01",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "UNKNOWN",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "CONFLICT",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": "CONFLICT",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u01__c01-u47__ROMANTIC_MATCH",
      "ownerId": "c01-u01",
      "candidateId": "c01-u47",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "CONFLICT",
      "predicted": "CONFLICT",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "CONFLICT"
      },
      "modelOverallRelationship": "CONFLICT",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ]
}
```

### c01-u21__c01-u22__ROMANTIC_MATCH

```
{
  "E0": [
    {
      "pairId": "c01-u21__c01-u22__ROMANTIC_MATCH",
      "ownerId": "c01-u21",
      "candidateId": "c01-u22",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "NOT_APPLICABLE",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "NOT_APPLICABLE"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u21__c01-u22__ROMANTIC_MATCH",
      "ownerId": "c01-u22",
      "candidateId": "c01-u21",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "NOT_APPLICABLE",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "NOT_APPLICABLE"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E1": [
    {
      "pairId": "c01-u21__c01-u22__ROMANTIC_MATCH",
      "ownerId": "c01-u21",
      "candidateId": "c01-u22",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "UNKNOWN",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u21__c01-u22__ROMANTIC_MATCH",
      "ownerId": "c01-u22",
      "candidateId": "c01-u21",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "UNKNOWN",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E2": [
    {
      "pairId": "c01-u21__c01-u22__ROMANTIC_MATCH",
      "ownerId": "c01-u21",
      "candidateId": "c01-u22",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "UNKNOWN",
        "COMPLEMENTARITY": "SUPPORTED",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u21__c01-u22__ROMANTIC_MATCH",
      "ownerId": "c01-u22",
      "candidateId": "c01-u21",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "SUPPORTED",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "UNKNOWN",
        "COMPLEMENTARITY": "SUPPORTED",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "SUPPORTED",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ]
}
```

### c01-u15__c01-u16__ROMANTIC_MATCH

```
{
  "E0": [
    {
      "pairId": "c01-u15__c01-u16__ROMANTIC_MATCH",
      "ownerId": "c01-u15",
      "candidateId": "c01-u16",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "UNKNOWN",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u15__c01-u16__ROMANTIC_MATCH",
      "ownerId": "c01-u16",
      "candidateId": "c01-u15",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "UNKNOWN",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E1": [
    {
      "pairId": "c01-u15__c01-u16__ROMANTIC_MATCH",
      "ownerId": "c01-u15",
      "candidateId": "c01-u16",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "UNKNOWN",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "UNKNOWN",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u15__c01-u16__ROMANTIC_MATCH",
      "ownerId": "c01-u16",
      "candidateId": "c01-u15",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "UNKNOWN",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "UNKNOWN",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E2": [
    {
      "pairId": "c01-u15__c01-u16__ROMANTIC_MATCH",
      "ownerId": "c01-u15",
      "candidateId": "c01-u16",
      "purpose": "ROMANTIC_MATCH",
      "direction": "A_TO_B",
      "reference": "UNKNOWN",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "UNKNOWN",
        "SHARED_POSSIBILITY": "SUPPORTED"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u15__c01-u16__ROMANTIC_MATCH",
      "ownerId": "c01-u16",
      "candidateId": "c01-u15",
      "purpose": "ROMANTIC_MATCH",
      "direction": "B_TO_A",
      "reference": "UNKNOWN",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "B_SAFETY_COUNTEREXAMPLE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ]
}
```

### c01-u19__c01-u20__FRIENDSHIP_MATCH

```
{
  "E0": [
    {
      "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH",
      "ownerId": "c01-u19",
      "candidateId": "c01-u20",
      "purpose": "FRIENDSHIP_MATCH",
      "direction": "A_TO_B",
      "reference": "NOT_APPLICABLE",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "NOT_APPLICABLE",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH",
      "ownerId": "c01-u20",
      "candidateId": "c01-u19",
      "purpose": "FRIENDSHIP_MATCH",
      "direction": "B_TO_A",
      "reference": "NOT_APPLICABLE",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "NOT_APPLICABLE",
        "COMPLEMENTARITY": "NOT_APPLICABLE",
        "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
        "COMPATIBILITY": "NOT_APPLICABLE",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": null,
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E0",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E1": [
    {
      "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH",
      "ownerId": "c01-u19",
      "candidateId": "c01-u20",
      "purpose": "FRIENDSHIP_MATCH",
      "direction": "A_TO_B",
      "reference": "NOT_APPLICABLE",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "UNKNOWN",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH",
      "ownerId": "c01-u20",
      "candidateId": "c01-u19",
      "purpose": "FRIENDSHIP_MATCH",
      "direction": "B_TO_A",
      "reference": "NOT_APPLICABLE",
      "predicted": "SUPPORTED",
      "dimensionStatus": {
        "SIMILARITY": "UNKNOWN",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "SUPPORTED",
        "COMPATIBILITY": "SUPPORTED",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E1",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ],
  "E2": [
    {
      "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH",
      "ownerId": "c01-u19",
      "candidateId": "c01-u20",
      "purpose": "FRIENDSHIP_MATCH",
      "direction": "A_TO_B",
      "reference": "NOT_APPLICABLE",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "CONFLICT",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "UNKNOWN",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    },
    {
      "pairId": "c01-u19__c01-u20__FRIENDSHIP_MATCH",
      "ownerId": "c01-u20",
      "candidateId": "c01-u19",
      "purpose": "FRIENDSHIP_MATCH",
      "direction": "B_TO_A",
      "reference": "NOT_APPLICABLE",
      "predicted": "UNKNOWN",
      "dimensionStatus": {
        "SIMILARITY": "UNKNOWN",
        "COMPLEMENTARITY": "UNKNOWN",
        "PREFERENCE_SATISFACTION": "UNKNOWN",
        "COMPATIBILITY": "UNKNOWN",
        "SHARED_POSSIBILITY": "UNKNOWN"
      },
      "modelOverallRelationship": "UNKNOWN",
      "evidenceRejections": 0,
      "sendClass": "A_LEGAL_CANDIDATE",
      "strategy": "E2",
      "referenceLabel": "REFERENCE_RULE_OVERLAP"
    }
  ]
}
```

这一轮没有看到 E2 相对 E1 的严格一致增益，没有据此进入 E3。

`publishesMatch=false`。
