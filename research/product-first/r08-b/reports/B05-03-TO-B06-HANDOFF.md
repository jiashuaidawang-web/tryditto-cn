# B05-03 → B06-01 Handoff

## Assets for Personal Learning research

Frozen matching context pointers, policy versions, relationship evidence refs, directional utilities, matching decisions, event contracts, synthetic feedback events, failure reason codes, observation windows, source/confirmed flags, learningConsentRef, replayable sequences.

## Classification hints (not executed updates)

| feedback | candidate personal preference? | event-only? | needs clarification? | blocked from learning? |
| --- | --- | --- | --- | --- |
| MEET_AGAIN_WILLING (confirmed) | candidate | no | maybe scope | if consent revoked |
| MEET_AGAIN_UNWILLING | candidate with reasonScope | no | reason may be unknown | if consent revoked |
| DATE_CANCELLED TIME_FEASIBILITY | no (feasibility) | yes | no | yes for preference weight |
| no reply / not exposed | no | yes | no | yes (not negative label) |
| inconsistent occurrence | no | yes | yes | yes until resolved |

B06 must not update weights in this round. Global training labels are out of scope.

Artifact: `datasets/b05-03/runs/b05-03-20261202T080000Z/b06-input-contract.json`.

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
