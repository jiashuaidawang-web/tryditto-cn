import { apiRequest } from "./http";

export type AdminMe = {
  adminId: number;
  username: string;
  displayName: string;
  status: string;
  roles: string[];
  permissionCodes: string[];
  env?: string;
  integrationMode?: string;
  paidCallsEnabled?: boolean;
  productionRelease?: string;
  semanticAccuracy?: string;
  publishesMatch?: boolean;
};

export type LoginResponse = {
  token: string;
  expiresAt: string;
  admin: AdminMe;
};

export function login(username: string, password: string) {
  return apiRequest<LoginResponse>("/api/v5/admin/auth/login", {
    method: "POST",
    body: { username, password },
    auth: false,
  });
}

export function logout() {
  return apiRequest<void>("/api/v5/admin/auth/logout", { method: "POST" });
}

export function fetchMe() {
  return apiRequest<AdminMe>("/api/v5/admin/me");
}
