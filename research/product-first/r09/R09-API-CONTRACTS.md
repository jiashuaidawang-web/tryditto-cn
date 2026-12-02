# R09 API Contracts

版本：`r09-api-contracts-0.1`  
风格：REST JSON；认证：既有会话/Bearer（REUSE）。  
标记：`REUSE` 现有 · `EXTEND` · `NEW`。  
本轮仅草案，不实现。

## 通用

- 错误码：`AUTH_REQUIRED`, `FORBIDDEN`, `CONSENT_MISSING`, `IDEMPOTENCY_CONFLICT`, `STALE_VERSION`, `VALIDATION_FAILED`, `NOT_READY`, `GATE_BLOCKED`
- 幂等：写接口 `Idempotency-Key`
- 分页：`cursor` + `limit`
- 版本：`/api/v5/...` 新前缀；LEGACY `/api/...` 保留
- 脱敏：跨用户仅最小可见字段

## 1. Account / Auth — REUSE
既有登录注册、`/api/me` 类端点。补：资格只读 `GET /api/v5/me/eligibility`。

## 2. Consent — EXTEND
既有 `GET/POST /api/me/matching-consent`（REUSE）。  
NEW：
- `GET /api/v5/me/consents`
- `PUT /api/v5/me/consents/{purpose}` body `{granted, policyVersion}` → `{receiptDigest, status}`
- `POST /api/v5/me/consents/{purpose}/revoke`

## 3. Onboarding — REUSE/EXTEND
既有 onboarding 提交。EXTEND：提交后返回 `evidenceIds[]`。

## 4. Knowledge — NEW
- `GET /api/v5/me/knowledge/snapshot`
- `GET /api/v5/me/knowledge/claims?state=`
- `POST /api/v5/me/knowledge/claims/{claimId}/confirm` `{proposalDigest}`
- `POST /api/v5/me/knowledge/claims/{claimId}/reject`
- `POST /api/v5/me/knowledge/corrections`

## 5. Message Ditto — NEW
- `POST /api/v5/me/ditto/threads`
- `POST /api/v5/me/ditto/threads/{id}/messages`
- `GET /api/v5/me/ditto/threads/{id}`
- 响应可含 `proposals[]`（待确认）

## 6. Matching — NEW（并行 LEGACY match）
- `POST /api/v5/me/matching/cycle/join`
- `GET /api/v5/me/matching/status`
- `GET /api/v5/me/matching/result`（可能 empty）
- Admin：`POST /api/v5/admin/matching/runs`（隔离环境）

## 7. Invitation — NEW
- `GET /api/v5/me/invitations`
- `POST /api/v5/me/invitations/{id}/accept`
- `POST /api/v5/me/invitations/{id}/decline`

## 8. Date — NEW
- `GET /api/v5/me/dates/{id}`
- `POST /api/v5/me/dates/{id}/propose`（系统/用户）
- `POST /api/v5/me/dates/{id}/confirm` `{planDigest}`
- `POST /api/v5/me/dates/{id}/cancel`

## 9. Feedback — NEW
- `POST /api/v5/me/feedback` `{direction, label, reasonCode, idempotency}`

## 10. Personal Learning — NEW
- `GET /api/v5/me/learning/proposals`
- `POST /api/v5/me/learning/proposals/{id}/confirm` `{proposalDigest}`
- `POST /api/v5/me/learning/proposals/{id}/reject`

## 11. Admin / Model Gateway / Evaluation — NEW
- `GET /api/v5/admin/model-runs`
- `GET /api/v5/admin/cost/ledger`
- `POST /api/v5/admin/model/kill-switch`
- `GET /api/v5/admin/eval/gates`
- 举报：`POST /api/v5/me/reports`

## OpenAPI 草案（节选）

```yaml
openapi: 3.0.3
info:
  title: Ditto V5 API (R09 Draft)
  version: 0.1.0-r09
paths:
  /api/v5/me/consents/{purpose}:
    put:
      operationId: putConsent
      parameters:
        - in: path
          name: purpose
          schema: { type: string, enum: [MATCH, PERSONAL_LEARNING, GLOBAL_MODEL_TRAINING] }
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [granted, policyVersion]
              properties:
                granted: { type: boolean }
                policyVersion: { type: string }
      responses:
        "200":
          description: Consent receipt
          content:
            application/json:
              schema:
                type: object
                properties:
                  status: { type: string }
                  receiptDigest: { type: string }
        "409":
          description: IDEMPOTENCY_CONFLICT or STALE_VERSION
  /api/v5/me/invitations/{id}/accept:
    post:
      operationId: acceptInvitation
      parameters:
        - in: header
          name: Idempotency-Key
          required: true
          schema: { type: string }
      responses:
        "200": { description: Accepted by current user only }
        "403": { description: FORBIDDEN / actor not user }
```

完整路径表在实现里程碑拆 PR 时扩写；本草案覆盖评审所需形状。
