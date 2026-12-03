import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { fetchMe, login as apiLogin, logout as apiLogout, type AdminMe } from "@/api/auth";
import { ApiError } from "@/api/http";
import { clearToken, getToken, hasSession, setSession } from "./session";

type AuthState = {
  loading: boolean;
  me: AdminMe | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  hasPermission: (code: string) => boolean;
};

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [loading, setLoading] = useState(true);
  const [me, setMe] = useState<AdminMe | null>(null);

  const refresh = useCallback(async () => {
    if (!hasSession()) {
      setMe(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await fetchMe();
      setMe(profile);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
        clearToken();
        setMe(null);
      } else {
        throw err;
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh().catch(() => {
      clearToken();
      setMe(null);
      setLoading(false);
    });
  }, [refresh]);

  const login = useCallback(async (username: string, password: string) => {
    const res = await apiLogin(username, password);
    setSession(res.token, res.expiresAt);
    setMe(res.admin);
    // Enrich with env banners from /me
    try {
      const profile = await fetchMe();
      setMe(profile);
    } catch {
      /* keep login admin view */
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      if (getToken()) await apiLogout();
    } catch {
      /* still clear local session */
    } finally {
      clearToken();
      setMe(null);
    }
  }, []);

  const hasPermission = useCallback(
    (code: string) => {
      if (!me?.permissionCodes) return false;
      return me.permissionCodes.includes(code) || me.roles?.includes("SUPER_ADMIN");
    },
    [me],
  );

  const value = useMemo(
    () => ({ loading, me, login, logout, refresh, hasPermission }),
    [loading, me, login, logout, refresh, hasPermission],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
