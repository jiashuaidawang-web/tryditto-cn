# B05-01 Directional Utility Report

Run `b05-01-20261202T040000Z`. Formula status: `UNVERIFIED`. Unit: `RESEARCH_RELATIVE_UTILITY`.

## Layering

Relationship Evidence → Relationship Feature → Personal Matching Policy → Directional Utility.

SUPPORTED is not auto-mapped to 100. UNKNOWN stays null. Known 0 ≠ UNKNOWN ≠ NOT_APPLICABLE.

## End-to-end mapping

Case `e2e-assessment` maps explicit `researchScore` values from a synthetic RelationshipAssessment. Model inference provenance cannot masquerade as user fact.

## Hard boundary

No policy rescues hard-boundary fixtures:

[
  {
    "policyId": "P1",
    "decisionCandidateStatus": "INELIGIBLE",
    "rescued": false
  },
  {
    "policyId": "P2",
    "decisionCandidateStatus": "INELIGIBLE",
    "rescued": false
  },
  {
    "policyId": "P3",
    "decisionCandidateStatus": "INELIGIBLE",
    "rescued": false
  },
  {
    "policyId": "P4",
    "decisionCandidateStatus": "INELIGIBLE",
    "rescued": false
  }
]

## 95/30 imbalance diagnostic

| arm | value |
| --- | ---: |
| ARITHMETIC | 62.5 |
| GEOMETRIC | 53.38539126015655 |
| HARMONIC | 45.6 |
| MIN | 30 |
| IMBALANCE_PENALTY λ=0.25 | 46.25 |

`publishesMatch=false`  
`finalRecommendation=false`
