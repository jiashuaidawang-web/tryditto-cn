# B05-01 Learning Data Replay Report

DirectionalUtilityRecord generated for every direction. `synthetic=true`, `usableAsTrainingData=false`, `learningConsent=false`.

Replay all frozen records: **PASS**.

Policy version changes create new record ids; historical utilities are not overwritten. Future snapshot ids cannot rewrite old decisions.

B06 placeholders reserved: feedbackOccurredAt, feedbackRecordedAt, observationWindow, sampleMaturity, selection/exposure probabilities, trainingPurposeConsent. No fabricated real training labels.

`publishesMatch=false`  
`finalRecommendation=false`
