# R10-M2 Question → Claim Mapping

Mapping version: `onboarding-map-1`  
Questionnaire version: `questions-export-1`  
Algorithm: `DETERMINISTIC_STRUCTURED_V1` (no LLM)

Source of truth: `cn.aiditto.domain.knowledge.OnboardingClaimMapping`

## Rules

- Six dimensions organize knowledge; missing dimensions stay UNKNOWN.
- Self hobby / interest (`ownerScope=SELF`) never becomes partner hard requirement.
- Partner expectations use `PARTNER_EXPECTATION` / `targetScope=PARTNER`.
- Free text → evidence only (`createsCandidate=false`), often `needs_clarification`.
- Missing answer ≠ `NO_PREFERENCE`.
- `prefer_not_to_say` / withheld → `WITHHELD` (no invented value).
- Explicit tokens `no_preference`, `no preference`, `无偏好`, and questionnaire `noPref` (case-insensitive) → `NO_PREFERENCE` with a null value. Missing answers stay unknown and do not become `NO_PREFERENCE`.

## Deterministic candidates (excerpt)

| Question | Dimension | Predicate | Owner | Deterministic |
| --- | --- | --- | --- | --- |
| isStudent | PERSONA | persona.is_student | SELF | yes |
| name | PERSONA | persona.display_name | SELF | yes |
| gender | PERSONA | persona.gender | SELF | yes |
| expectedGender | TASTE | taste.expected_gender | PARTNER_EXPECTATION | yes |
| birthday | PERSONA | persona.birthday | SELF | yes |
| hobbies | TASTE | taste.self_hobbies | SELF | yes |
| cookingStyle…artMediums | TASTE | taste.* | SELF | yes |
| expectedAgeRange | TASTE | taste.expected_age_range | PARTNER_EXPECTATION | yes |
| height / heightRange | PERSONA / TASTE | persona.height_cm / taste.expected_height_range | SELF / PARTNER | yes |
| relationshipLooking | INTENT | intent.relationship_looking | RELATIONSHIP_INTENT | yes |
| matchingStyle | MATCHING_POLICY | matching.style | SELF | yes |
| firstDateBudget | TASTE | taste.first_date_budget | SELF | yes |
| educationLevel | PERSONA | persona.education_level | SELF | yes |
| datingHelp | COACH_NEEDS | coach.dating_help | SELF | yes |

## Evidence-only / unsupported as trusted candidates

| Question | Reason |
| --- | --- |
| *SignatureDish / NowPlaying / free hobby text | free text |
| occupation / dealbreakers / firstMessage | free text; dealbreakers never auto-hard |
| schoolEmail / personalEmail / emailVerify | ops / contact |
| photos / preferencesIntro / hearAbout | media / UI / acquisition |

Full enum list: `OnboardingClaimMapping.allSpecs()` / `unsupportedQuestionIds()`.
