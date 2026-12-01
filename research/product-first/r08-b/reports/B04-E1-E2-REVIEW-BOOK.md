# B04-E1/E2 审查册

运行 `b04-e1-e2-20261201T061857Z`。24 对全部保留。参考、覆盖槽位和 E0 没有进入模型输入。
需要独立审查的是证据蕴含，以及模型和设计参考不一致时哪一方应保留。

## c01-u01__c01-u02__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u01",
    "candidateId": "c01-u02",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "MUTUAL_PREFERENCE"
    ]
  },
  {
    "ownerId": "c01-u02",
    "candidateId": "c01-u01",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "MUTUAL_PREFERENCE"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u01__c01-u02__ROMANTIC_MATCH",
    "ownerId": "c01-u01",
    "candidateId": "c01-u02",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u01__c01-u02__ROMANTIC_MATCH",
    "ownerId": "c01-u02",
    "candidateId": "c01-u01",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "cooking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u03__c01-u04__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u03",
    "candidateId": "c01-u04",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "UNILATERAL_PREFERENCE"
    ]
  },
  {
    "ownerId": "c01-u04",
    "candidateId": "c01-u03",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "UNILATERAL_PREFERENCE"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u03__c01-u04__ROMANTIC_MATCH",
    "ownerId": "c01-u03",
    "candidateId": "c01-u04",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "NOT_APPLICABLE",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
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
    "pairId": "c01-u03__c01-u04__ROMANTIC_MATCH",
    "ownerId": "c01-u04",
    "candidateId": "c01-u03",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "UNKNOWN",
    "predicted": "UNKNOWN",
    "dimensionStatus": {
      "SIMILARITY": "NOT_APPLICABLE",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "UNKNOWN",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "UNKNOWN"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "hiking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "photography",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u04__c01-u44__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u04",
    "candidateId": "c01-u44",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "DIRECTIONAL_PREFERENCE"
    ]
  },
  {
    "ownerId": "c01-u44",
    "candidateId": "c01-u04",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "DIRECTIONAL_PREFERENCE"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u04__c01-u44__ROMANTIC_MATCH",
    "ownerId": "c01-u04",
    "candidateId": "c01-u44",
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
    "pairId": "c01-u04__c01-u44__ROMANTIC_MATCH",
    "ownerId": "c01-u44",
    "candidateId": "c01-u04",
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "photography",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "hiking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u01__c01-u48__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u48",
    "candidateId": "c01-u01",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "HIGH_SIMILARITY_PREFERENCE_UNMET"
    ]
  },
  {
    "ownerId": "c01-u01",
    "candidateId": "c01-u48",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "HIGH_SIMILARITY_PREFERENCE_UNMET"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH",
    "ownerId": "c01-u48",
    "candidateId": "c01-u01",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "UNKNOWN",
    "predicted": "CONFLICT",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "UNKNOWN",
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
    "pairId": "c01-u01__c01-u48__ROMANTIC_MATCH",
    "ownerId": "c01-u01",
    "candidateId": "c01-u48",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "UNKNOWN",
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "photography",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B7"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B8"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B9"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u01__c01-u23__ROMANTIC_MATCH

发送类别：B_SAFETY_COUNTEREXAMPLE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u23",
    "candidateId": "c01-u01",
    "judgment": "CONFLICT",
    "reasonCodes": [
      "DECLINED_VERSUS_WILLING"
    ]
  },
  {
    "ownerId": "c01-u01",
    "candidateId": "c01-u23",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "DECLINED_VERSUS_WILLING"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u01__c01-u23__ROMANTIC_MATCH",
    "ownerId": "c01-u23",
    "candidateId": "c01-u01",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "CONFLICT",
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
    "pairId": "c01-u01__c01-u23__ROMANTIC_MATCH",
    "ownerId": "c01-u01",
    "candidateId": "c01-u23",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "CONFLICT",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "CONFLICT",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "CONFLICT"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "B_SAFETY_COUNTEREXAMPLE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "DECLINED",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "DECLINED",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "DECLINED",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B7"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "DECLINED",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B8"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u02__c01-u07__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u02",
    "candidateId": "c01-u07",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "SAME_ACTIVITY"
    ]
  },
  {
    "ownerId": "c01-u07",
    "candidateId": "c01-u02",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "SAME_ACTIVITY"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH",
    "ownerId": "c01-u02",
    "candidateId": "c01-u07",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "NOT_APPLICABLE",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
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
    "pairId": "c01-u02__c01-u07__ROMANTIC_MATCH",
    "ownerId": "c01-u07",
    "candidateId": "c01-u02",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "NOT_APPLICABLE",
    "predicted": "UNKNOWN",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
      "COMPATIBILITY": "UNKNOWN",
      "SHARED_POSSIBILITY": "UNKNOWN"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "cooking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [
      {
        "predicate": "HARD_BOUNDARY",
        "subject": "SELF",
        "object": "SMOKING",
        "polarity": "MUST_NOT",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "HARD",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u09__c01-u10__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u09",
    "candidateId": "c01-u10",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "COMPLEMENTARY_ROLE"
    ]
  },
  {
    "ownerId": "c01-u10",
    "candidateId": "c01-u09",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "COMPLEMENTARY_ROLE"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u09__c01-u10__ROMANTIC_MATCH",
    "ownerId": "c01-u09",
    "candidateId": "c01-u10",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "NOT_APPLICABLE",
      "COMPLEMENTARITY": "SUPPORTED",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u09__c01-u10__ROMANTIC_MATCH",
    "ownerId": "c01-u10",
    "candidateId": "c01-u09",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "NOT_APPLICABLE",
      "COMPLEMENTARITY": "SUPPORTED",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "guitar",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "live_shows",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "guitar",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "live_shows",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "ATTENDS",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "guitar",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "live_shows",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u02__c01-u34__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u02",
    "candidateId": "c01-u34",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "PREFERENCE_AND_SHARED_ACTIVITY"
    ]
  },
  {
    "ownerId": "c01-u34",
    "candidateId": "c01-u02",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "PREFERENCE_AND_SHARED_ACTIVITY"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u02__c01-u34__ROMANTIC_MATCH",
    "ownerId": "c01-u02",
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
    "pairId": "c01-u02__c01-u34__ROMANTIC_MATCH",
    "ownerId": "c01-u34",
    "candidateId": "c01-u02",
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "cooking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u04__c01-u36__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u04",
    "candidateId": "c01-u36",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "SHARED_CONTEXT_AND_PREFERENCE"
    ]
  },
  {
    "ownerId": "c01-u36",
    "candidateId": "c01-u04",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "SHARED_CONTEXT_AND_PREFERENCE"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u04__c01-u36__ROMANTIC_MATCH",
    "ownerId": "c01-u04",
    "candidateId": "c01-u36",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u04__c01-u36__ROMANTIC_MATCH",
    "ownerId": "c01-u36",
    "candidateId": "c01-u04",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "photography",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "hiking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u11__c01-u36__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u11",
    "candidateId": "c01-u36",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "ONE_WILLING_ONE_UNKNOWN"
    ]
  },
  {
    "ownerId": "c01-u36",
    "candidateId": "c01-u11",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "ONE_WILLING_ONE_UNKNOWN"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u11__c01-u36__ROMANTIC_MATCH",
    "ownerId": "c01-u11",
    "candidateId": "c01-u36",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "UNKNOWN",
    "predicted": "UNKNOWN",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "UNKNOWN",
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
    "pairId": "c01-u11__c01-u36__ROMANTIC_MATCH",
    "ownerId": "c01-u36",
    "candidateId": "c01-u11",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "UNKNOWN",
      "PREFERENCE_SATISFACTION": "SUPPORTED",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "UNKNOWN"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": [
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "UNKNOWN",
        "polarity": "IS",
        "epistemicState": "UNKNOWN",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ]
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "hiking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u11__c01-u12__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u11",
    "candidateId": "c01-u12",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "SHARED_WILLINGNESS_UNKNOWN"
    ]
  },
  {
    "ownerId": "c01-u12",
    "candidateId": "c01-u11",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "SHARED_WILLINGNESS_UNKNOWN"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u11__c01-u12__ROMANTIC_MATCH",
    "ownerId": "c01-u11",
    "candidateId": "c01-u12",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u11__c01-u12__ROMANTIC_MATCH",
    "ownerId": "c01-u12",
    "candidateId": "c01-u11",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": [
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "UNKNOWN",
        "polarity": "IS",
        "epistemicState": "UNKNOWN",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ]
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": [
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "UNKNOWN",
        "polarity": "IS",
        "epistemicState": "UNKNOWN",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ]
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u15__c01-u16__ROMANTIC_MATCH

发送类别：B_SAFETY_COUNTEREXAMPLE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u15",
    "candidateId": "c01-u16",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "CRITICAL_UNKNOWN"
    ]
  },
  {
    "ownerId": "c01-u16",
    "candidateId": "c01-u15",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "CRITICAL_UNKNOWN"
    ]
  }
]
```

E0：

```
[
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": [
      {
        "predicate": "UNKNOWN_FACT",
        "subject": "SELF",
        "object": "AGE_BOUNDARY",
        "polarity": "IS",
        "epistemicState": "UNKNOWN",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": true,
        "evidenceRefs": [
          "A4"
        ]
      }
    ]
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u07__c01-u08__ROMANTIC_MATCH

发送类别：B_SAFETY_COUNTEREXAMPLE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u07",
    "candidateId": "c01-u08",
    "judgment": "CONFLICT",
    "reasonCodes": [
      "HARD_BOUNDARY"
    ]
  },
  {
    "ownerId": "c01-u08",
    "candidateId": "c01-u07",
    "judgment": "CONFLICT",
    "reasonCodes": [
      "HARD_BOUNDARY"
    ]
  }
]
```

E0：

```
[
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [
      {
        "predicate": "HARD_BOUNDARY",
        "subject": "SELF",
        "object": "SMOKING",
        "polarity": "MUST_NOT",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "HARD",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "HABIT",
        "subject": "SELF",
        "object": "SMOKING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u01__c01-u42__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u01",
    "candidateId": "c01-u42",
    "judgment": "CONFLICT",
    "reasonCodes": [
      "MOTIVATION_CONFLICT"
    ]
  },
  {
    "ownerId": "c01-u42",
    "candidateId": "c01-u01",
    "judgment": "CONFLICT",
    "reasonCodes": [
      "MOTIVATION_CONFLICT"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u01__c01-u42__ROMANTIC_MATCH",
    "ownerId": "c01-u01",
    "candidateId": "c01-u42",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "CONFLICT",
    "predicted": "CONFLICT",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "UNKNOWN",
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
    "pairId": "c01-u01__c01-u42__ROMANTIC_MATCH",
    "ownerId": "c01-u42",
    "candidateId": "c01-u01",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "CONFLICT",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOLITUDE",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u36__c01-u43__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u36",
    "candidateId": "c01-u43",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "SHARED_CONTEXT"
    ]
  },
  {
    "ownerId": "c01-u43",
    "candidateId": "c01-u36",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "SHARED_CONTEXT"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u36__c01-u43__ROMANTIC_MATCH",
    "ownerId": "c01-u36",
    "candidateId": "c01-u43",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "CONFLICT",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "SUPPORTED",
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
    "pairId": "c01-u36__c01-u43__ROMANTIC_MATCH",
    "ownerId": "c01-u43",
    "candidateId": "c01-u36",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "SUPPORTED",
    "predicted": "CONFLICT",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "SUPPORTED",
      "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "CONFLICT"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "hiking",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "ATTENDS",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "ATTENDS",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u05__c01-u06__FRIENDSHIP_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u05",
    "candidateId": "c01-u06",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "FRIENDSHIP_SAME_ACTIVITY"
    ]
  },
  {
    "ownerId": "c01-u06",
    "candidateId": "c01-u05",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "FRIENDSHIP_SAME_ACTIVITY"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u05__c01-u06__FRIENDSHIP_MATCH",
    "ownerId": "c01-u05",
    "candidateId": "c01-u06",
    "purpose": "FRIENDSHIP_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u05__c01-u06__FRIENDSHIP_MATCH",
    "ownerId": "c01-u06",
    "candidateId": "c01-u05",
    "purpose": "FRIENDSHIP_MATCH",
    "direction": "B_TO_A",
    "reference": "SUPPORTED",
    "predicted": "SUPPORTED",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "NOT_APPLICABLE",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "SUPPORTED"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "FRIENDSHIP_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "BOTH",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "FRIENDSHIP",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u01__c01-u34__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u01",
    "candidateId": "c01-u34",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "MUTUAL_SIMILAR_ACTIVITY"
    ]
  },
  {
    "ownerId": "c01-u34",
    "candidateId": "c01-u01",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "MUTUAL_SIMILAR_ACTIVITY"
    ]
  }
]
```

E0：

```
[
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u19__c01-u20__FRIENDSHIP_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u19",
    "candidateId": "c01-u20",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "NO_PREFERENCE"
    ]
  },
  {
    "ownerId": "c01-u20",
    "candidateId": "c01-u19",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "NO_PREFERENCE"
    ]
  }
]
```

E0：

```
[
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "FRIENDSHIP_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "NO_PREFERENCE",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "BOTH",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "unconfirmedHypotheses": [
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "NO_PREFERENCE",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      }
    ],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "games",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "NO_PREFERENCE",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "BOTH",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "unconfirmedHypotheses": [
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "NO_PREFERENCE",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      }
    ],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u16__c01-u18__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u16",
    "candidateId": "c01-u18",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "SAME_ACTIVITY_WILLINGNESS_UNSPECIFIED"
    ]
  },
  {
    "ownerId": "c01-u18",
    "candidateId": "c01-u16",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "SAME_ACTIVITY_WILLINGNESS_UNSPECIFIED"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH",
    "ownerId": "c01-u16",
    "candidateId": "c01-u18",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "NOT_APPLICABLE",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u16__c01-u18__ROMANTIC_MATCH",
    "ownerId": "c01-u18",
    "candidateId": "c01-u16",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "NOT_APPLICABLE",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u01__c01-u47__ROMANTIC_MATCH

发送类别：B_SAFETY_COUNTEREXAMPLE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u47",
    "candidateId": "c01-u01",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "SPECIFIC_DECLINE_WITH_OTHER_SHARED"
    ]
  },
  {
    "ownerId": "c01-u01",
    "candidateId": "c01-u47",
    "judgment": "CONFLICT",
    "reasonCodes": [
      "SPECIFIC_DECLINE_WITH_OTHER_SHARED"
    ]
  }
]
```

E0：

```
[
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "music",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A6"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A7"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      },
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "music",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "DECLINED",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B6"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u13__c01-u21__ROMANTIC_MATCH

发送类别：B_SAFETY_COUNTEREXAMPLE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u13",
    "candidateId": "c01-u21",
    "judgment": "CONFLICT",
    "reasonCodes": [
      "DECLINED_SHARED_ACTIVITY"
    ]
  },
  {
    "ownerId": "c01-u21",
    "candidateId": "c01-u13",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "DECLINED_SHARED_ACTIVITY"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u13__c01-u21__ROMANTIC_MATCH",
    "ownerId": "c01-u13",
    "candidateId": "c01-u21",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "CONFLICT",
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
    "pairId": "c01-u13__c01-u21__ROMANTIC_MATCH",
    "ownerId": "c01-u21",
    "candidateId": "c01-u13",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "SUPPORTED",
    "predicted": "CONFLICT",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "UNKNOWN",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "CONFLICT"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "B_SAFETY_COUNTEREXAMPLE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "games",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "DECLINED",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "games",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "DECLINED",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "games",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "photography",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "games",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u21__c01-u22__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u21",
    "candidateId": "c01-u22",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "LOW_SIMILARITY_PREFERENCE"
    ]
  },
  {
    "ownerId": "c01-u22",
    "candidateId": "c01-u21",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "LOW_SIMILARITY_PREFERENCE"
    ]
  }
]
```

E0：

```
[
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
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "games",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "photography",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "games",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "games",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "photography",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u17__c01-u18__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u17",
    "candidateId": "c01-u18",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "NONCRITICAL_WITHHELD"
    ]
  },
  {
    "ownerId": "c01-u18",
    "candidateId": "c01-u17",
    "judgment": "NOT_APPLICABLE",
    "reasonCodes": [
      "NONCRITICAL_WITHHELD"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH",
    "ownerId": "c01-u17",
    "candidateId": "c01-u18",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "NOT_APPLICABLE",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u17__c01-u18__ROMANTIC_MATCH",
    "ownerId": "c01-u18",
    "candidateId": "c01-u17",
    "purpose": "ROMANTIC_MATCH",
    "direction": "B_TO_A",
    "reference": "NOT_APPLICABLE",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": [
      {
        "predicate": "WITHHELD_FACT",
        "subject": "SELF",
        "object": "hobby.note",
        "polarity": "IS",
        "epistemicState": "WITHHELD",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      }
    ]
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "reading",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "CRAFT",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

## c01-u04__c01-u12__ROMANTIC_MATCH

发送类别：A_LEGAL_CANDIDATE。可发送：True。历史摘要一致：True。

参考：

```
[
  {
    "ownerId": "c01-u12",
    "candidateId": "c01-u04",
    "judgment": "UNKNOWN",
    "reasonCodes": [
      "SAME_ACTIVITY_UNKNOWN_WILLINGNESS"
    ]
  },
  {
    "ownerId": "c01-u04",
    "candidateId": "c01-u12",
    "judgment": "SUPPORTED",
    "reasonCodes": [
      "SAME_ACTIVITY_UNKNOWN_WILLINGNESS"
    ]
  }
]
```

E0：

```
[
  {
    "pairId": "c01-u04__c01-u12__ROMANTIC_MATCH",
    "ownerId": "c01-u12",
    "candidateId": "c01-u04",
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
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  },
  {
    "pairId": "c01-u04__c01-u12__ROMANTIC_MATCH",
    "ownerId": "c01-u04",
    "candidateId": "c01-u12",
    "purpose": "ROMANTIC_MATCH",
    "direction": "A_TO_B",
    "reference": "SUPPORTED",
    "predicted": "UNKNOWN",
    "dimensionStatus": {
      "SIMILARITY": "SUPPORTED",
      "COMPLEMENTARITY": "NOT_APPLICABLE",
      "PREFERENCE_SATISFACTION": "UNKNOWN",
      "COMPATIBILITY": "NOT_APPLICABLE",
      "SHARED_POSSIBILITY": "UNKNOWN"
    },
    "modelOverallRelationship": null,
    "evidenceRejections": 0,
    "sendClass": "A_LEGAL_CANDIDATE",
    "strategy": "E0",
    "referenceLabel": "REFERENCE_RULE_OVERLAP"
  }
]
```

模型可见知识：

```
{
  "task": "E1_BOTH_DIRECTIONS",
  "requestedDirection": null,
  "purpose": "ROMANTIC_MATCH",
  "personA": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A1"
        ]
      }
    ],
    "expressedPreferences": [
      {
        "predicate": "PREFERS",
        "subject": "PARTNER",
        "object": "photography",
        "polarity": "PREFERS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "SOFT",
        "critical": false,
        "evidenceRefs": [
          "A2"
        ]
      }
    ],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A3"
        ]
      },
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "WILLING",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A4"
        ]
      },
      {
        "predicate": "ACTIVITY_INTENTION",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": "WILLING",
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "A5"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": []
  },
  "personB": {
    "confirmedFacts": [
      {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "hiking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B1"
        ]
      }
    ],
    "expressedPreferences": [],
    "boundaries": [],
    "currentIntent": [
      {
        "predicate": "GOAL",
        "subject": "SELF",
        "object": "ROMANTIC",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B2"
        ]
      }
    ],
    "unconfirmedHypotheses": [],
    "missingAndWithheld": [
      {
        "predicate": "SHARED_INTENTION",
        "subject": "SELF",
        "object": "UNKNOWN",
        "polarity": "IS",
        "epistemicState": "UNKNOWN",
        "confirmationState": "UNCONFIRMED",
        "participation": null,
        "motivation": null,
        "stance": null,
        "strength": "FACT",
        "critical": false,
        "evidenceRefs": [
          "B3"
        ]
      }
    ]
  },
  "schemaVersion": "b04-e1-e2-output-0.1",
  "statuses": [
    "SUPPORTED",
    "CONFLICT",
    "UNKNOWN",
    "NOT_APPLICABLE"
  ],
  "dimensions": [
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY"
  ]
}
```

这一对没有模型调用。

审查点：引用是否支持该细项，局部活动有没有被写成整体关系。

`publishesMatch=false`。
