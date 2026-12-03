const TOKEN_KEY = "ditto_admin_token";
const EXPIRES_KEY = "ditto_admin_expires";

export function getToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function getExpiresAt(): string | null {
  return sessionStorage.getItem(EXPIRES_KEY);
}

export function setSession(token: string, expiresAt?: string): void {
  sessionStorage.setItem(TOKEN_KEY, token);
  if (expiresAt) sessionStorage.setItem(EXPIRES_KEY, expiresAt);
  else sessionStorage.removeItem(EXPIRES_KEY);
}

export function clearToken(): void {
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(EXPIRES_KEY);
}

export function hasSession(): boolean {
  return Boolean(getToken());
}
