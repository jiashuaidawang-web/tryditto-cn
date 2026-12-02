# B04-CLOSE RelationshipAssessment Contract

Date: 2026-12-02  
Extends: `B04-E0-RELATIONSHIP-ASSESSMENT-CONTRACT.md`  
Purpose: freeze the research handoff object for B05 Decision Intelligence.  
Not a production API freeze.

## Required fields

| field | meaning |
| --- | --- |
| `pairId` | stable pair identity |
| `purpose` | relationship purpose under evaluation |
| `ownerId` / `candidateId` | directional endpoints |
| `snapshotVersions` | both users' knowledge snapshot versions at assessment time |
| `sourceDigests` | digests of evidence / claim packs consumed |
| `contextDigest` | digest of reasoning context |
| `assessmentVersion` | contract/schema version |
| `assessmentDigest` | digest of this assessment body |
| `researchProvenance` | research run / prompt / model lineage |
| `reasoningStrategy` | e.g. `E0`, `E1`, `E1+E3`, `E1+E3+E4` |
| `directionAssessments` | `A_TO_B` / `B_TO_A` hypothesis sets |
| `similarityEvidence` | SIMILARITY hypotheses only |
| `complementarityEvidence` | COMPLEMENTARITY hypotheses only |
| `preferenceSatisfaction` | PREFERENCE_SATISFACTION hypotheses only |
| `compatibilityEvidence` | COMPATIBILITY hypotheses only |
| `sharedPossibilities` | SHARED_POSSIBILITY hypotheses / scenarios |
| `criticalConflicts` | conflicts and hard-boundary hits |
| `missingKnowledge` | unknowns / clarification needs |
| `clarificationQuestions` | questions that may feed Message Ditto |
| `evidenceValidationStatus` | validator outcome |
| `semanticVerificationStatus` | usually `UNRESOLVED` / `EVIDENCE_ENTAILMENT_UNVERIFIED` unless human-verified |
| `eligibilityDecision` | independent gate result |
| `purposeEligibility` | purpose-scoped eligibility |
| `researchCandidateStatus` | whether pair may enter research candidate pools |
| `effectiveRecommendation` | always false in B04 research outputs |
| `publishesMatch` | always false in B04 research outputs |
| `finalRecommendation` | always false in B04 research outputs |

## Separation rules

1. Relationship evidence ≠ utility features ≠ research eligibility ≠ user authorization to publish.
2. Do **not** average the five relation dimensions into a compatibility total score.
3. One direction's `SUPPORTED` never implies the reverse direction.
4. Scenario / shared possibility existence never implies mutual consent.
5. Model-generated revisions and reviews are hypotheses until evidence validation accepts them; provenance remains `MODEL_INFERENCE_NOT_USER_EVIDENCE`.
6. B05 may derive directional utility features from this object, but must keep assessment digests immutable for learning snapshots.

## Status vocabulary

Hypothesis status: `SUPPORTED` | `CONFLICT` | `UNKNOWN` | `NOT_APPLICABLE`  
Scenario marks: `hypothetical=true`, `realConsent=false`  
Recommendation marks for all B04 research artifacts: `publishesMatch=false`, `finalRecommendation=false`, `effectiveRecommendation=false`

`publishesMatch=false`  
`finalRecommendation=false`
