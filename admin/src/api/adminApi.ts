import { apiRequest, withIdempotency } from "./http";

export type Row = Record<string, unknown>;

export const overviewApi = {
  get: () => apiRequest<Row>("/api/v5/admin/overview"),
};

export const usersApi = {
  list: () => apiRequest<Row[]>("/api/v5/admin/users"),
  detail: (userId: number | string) => apiRequest<Row>(`/api/v5/admin/users/${userId}`),
};

export const providersApi = {
  list: () => apiRequest<Row[]>("/api/v5/admin/providers"),
  create: (body: Row) =>
    apiRequest<Row>("/api/v5/admin/providers", {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  patch: (providerId: string, body: Row) =>
    apiRequest<Row>(`/api/v5/admin/providers/${encodeURIComponent(providerId)}`, {
      method: "PATCH",
      body,
      idempotencyKey: withIdempotency(),
    }),
  connectTest: (providerId: string) =>
    apiRequest<Row>(`/api/v5/admin/providers/${encodeURIComponent(providerId)}/connect-tests`, {
      method: "POST",
      idempotencyKey: withIdempotency(),
    }),
};

export const modelsApi = {
  list: () => apiRequest<Row[]>("/api/v5/admin/models"),
  create: (body: Row) =>
    apiRequest<Row>("/api/v5/admin/models", {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  patch: (modelId: string, body: Row) =>
    apiRequest<Row>(`/api/v5/admin/models/${encodeURIComponent(modelId)}`, {
      method: "PATCH",
      body,
      idempotencyKey: withIdempotency(),
    }),
  listRoutes: () => apiRequest<Row[]>("/api/v5/admin/model-routes"),
  putRoute: (routeKey: string, body: Row) =>
    apiRequest<Row>(`/api/v5/admin/model-routes/${encodeURIComponent(routeKey)}`, {
      method: "PUT",
      body,
      idempotencyKey: withIdempotency(),
    }),
};

export const promptsApi = {
  list: () => apiRequest<Row[]>("/api/v5/admin/prompts"),
  versions: (promptKey: string) =>
    apiRequest<Row[]>(`/api/v5/admin/prompts/${encodeURIComponent(promptKey)}/versions`),
  version: (promptKey: string, version: string) =>
    apiRequest<Row>(
      `/api/v5/admin/prompts/${encodeURIComponent(promptKey)}/versions/${encodeURIComponent(version)}`,
    ),
  createDraft: (
    promptKey: string,
    body: { version?: string; bodyText: string; taskType: string; schemaId: string },
  ) =>
    apiRequest<Row>(`/api/v5/admin/prompts/${encodeURIComponent(promptKey)}/drafts`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  validate: (promptKey: string, version: string) =>
    apiRequest<Row>(
      `/api/v5/admin/prompts/${encodeURIComponent(promptKey)}/versions/${encodeURIComponent(version)}/validate`,
      { method: "POST" },
    ),
  approve: (promptKey: string, version: string) =>
    apiRequest<Row>(
      `/api/v5/admin/prompts/${encodeURIComponent(promptKey)}/versions/${encodeURIComponent(version)}/approve`,
      { method: "POST", idempotencyKey: withIdempotency() },
    ),
  publish: (
    promptKey: string,
    body: { expectedCurrent: string; draftVersion: string; changeReason: string },
  ) =>
    apiRequest<Row>(`/api/v5/admin/prompts/${encodeURIComponent(promptKey)}/publish`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  rollback: (
    promptKey: string,
    body: { sourceVersion: string; expectedCurrent: string; changeReason: string },
  ) =>
    apiRequest<Row>(`/api/v5/admin/prompts/${encodeURIComponent(promptKey)}/rollback`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  schemas: () => apiRequest<Row[]>("/api/v5/admin/output-schemas"),
};

export const budgetApi = {
  accounts: () => apiRequest<Row[]>("/api/v5/admin/budget-accounts"),
  account: (budgetKey: string) =>
    apiRequest<Row>(`/api/v5/admin/budget-accounts/${encodeURIComponent(budgetKey)}`),
  reviseLimit: (
    budgetKey: string,
    body: { expectedBudgetVersion: number; newLimit: number; reason: string },
  ) =>
    apiRequest<Row>(`/api/v5/admin/budget-accounts/${encodeURIComponent(budgetKey)}/revise-limit`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  setBlocked: (budgetKey: string, body: { blocked: boolean; reason: string }) =>
    apiRequest<Row>(`/api/v5/admin/budget-accounts/${encodeURIComponent(budgetKey)}/set-blocked`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  policies: () => apiRequest<Row[]>("/api/v5/admin/budget-policies"),
  createPolicy: (body: Row) =>
    apiRequest<Row>("/api/v5/admin/budget-policies", {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  publishPolicy: (
    policyId: string,
    body: { expectedVersion: number; draftVersion: number; changeReason: string },
  ) =>
    apiRequest<Row>(`/api/v5/admin/budget-policies/${encodeURIComponent(policyId)}/publish`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  invocations: (synthetic?: boolean) => {
    const q = synthetic === undefined ? "" : `?synthetic=${synthetic}`;
    return apiRequest<Row[]>(`/api/v5/admin/model-invocations${q}`);
  },
};

export const tasksApi = {
  sessions: () => apiRequest<Row[]>("/api/v5/admin/tasks/ditto/sessions"),
  session: (sessionId: string) =>
    apiRequest<Row>(`/api/v5/admin/tasks/ditto/sessions/${encodeURIComponent(sessionId)}`),
  turns: (sessionId: string) =>
    apiRequest<Row[]>(`/api/v5/admin/tasks/ditto/sessions/${encodeURIComponent(sessionId)}/turns`),
  toolAudit: () => apiRequest<Row[]>("/api/v5/admin/tasks/ditto/tool-audit"),
};

export const configsApi = {
  list: () => apiRequest<Row[]>("/api/v5/admin/configs"),
  effective: (configKey: string) =>
    apiRequest<Row>(`/api/v5/admin/configs/${encodeURIComponent(configKey)}/effective`),
  createDraft: (configKey: string, body: { payload: Row; changeReason: string }) =>
    apiRequest<Row>(`/api/v5/admin/configs/${encodeURIComponent(configKey)}/drafts`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  validateDraft: (configKey: string, draftId: string) =>
    apiRequest<Row>(
      `/api/v5/admin/configs/${encodeURIComponent(configKey)}/drafts/${encodeURIComponent(draftId)}/validate`,
      { method: "POST" },
    ),
  publish: (
    configKey: string,
    body: { expectedVersion: number; draftVersion: number; changeReason: string },
  ) =>
    apiRequest<Row>(`/api/v5/admin/configs/${encodeURIComponent(configKey)}/publish`, {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  releases: (configKey?: string) => {
    const q = configKey ? `?configKey=${encodeURIComponent(configKey)}` : "";
    return apiRequest<Row[]>(`/api/v5/admin/releases${q}`);
  },
  rollback: (releaseId: string, changeReason: string) =>
    apiRequest<Row>(`/api/v5/admin/releases/${encodeURIComponent(releaseId)}/rollback`, {
      method: "POST",
      body: { changeReason },
      idempotencyKey: withIdempotency(),
    }),
};

export const iamApi = {
  admins: () => apiRequest<Row[]>("/api/v5/admin/administrators"),
  createAdmin: (body: {
    username: string;
    displayName?: string;
    password: string;
    roles: string[];
  }) =>
    apiRequest<Row>("/api/v5/admin/administrators", {
      method: "POST",
      body,
      idempotencyKey: withIdempotency(),
    }),
  patchAdmin: (adminId: number, body: { status?: string; roles?: string[] }) =>
    apiRequest<Row>(`/api/v5/admin/administrators/${adminId}`, {
      method: "PATCH",
      body,
      idempotencyKey: withIdempotency(),
    }),
  roles: () => apiRequest<Row[]>("/api/v5/admin/roles"),
};

export const auditApi = {
  list: (params?: { adminId?: number; action?: string; resourceType?: string; limit?: number }) => {
    const sp = new URLSearchParams();
    if (params?.adminId != null) sp.set("adminId", String(params.adminId));
    if (params?.action) sp.set("action", params.action);
    if (params?.resourceType) sp.set("resourceType", params.resourceType);
    if (params?.limit != null) sp.set("limit", String(params.limit));
    const q = sp.toString();
    return apiRequest<Row[]>(`/api/v5/admin/audit-events${q ? `?${q}` : ""}`);
  },
};

export const safetyApi = {
  gates: () => apiRequest<Row>("/api/v5/admin/safety-gates"),
};
