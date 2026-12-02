# B05-03 Invitation and Mutual Acceptance

Separate per-side invitation states: NOT_EXPOSED / EXPOSED|PENDING / ACCEPTED / DECLINED / EXPIRED / WITHDRAWN.

- System invite ≠ user saw
- Exposure ≠ accept
- One side accept does not mutate the other side
- One side decline does not invent counterpart decline
- MUTUAL_ACCEPTED only when both independent user accepts exist
- AI_MODEL / SYSTEM_JOB cannot accept for a user

Flows covering accept/decline/timeout/withdraw/wrong-user/model-forge included (2 security, 8 abnormal).

`publishesMatch=false`  
`finalRecommendation=false`
