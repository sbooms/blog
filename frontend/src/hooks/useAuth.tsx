import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { authApi } from "../api/auth";
import type { AuthState, LoginRequest, User } from "../types";

interface AuthContextType extends AuthState {
  login: (data: LoginRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    isAuthenticated: false,
    user: null,
    isLoading: true,
  });

  useEffect(() => {
    authApi
      .getMe()
      .then((res) => {
        setState({ isAuthenticated: true, user: res.data as User, isLoading: false });
      })
      .catch(() => {
        setState({ isAuthenticated: false, user: null, isLoading: false });
      });
  }, []);

  const login = useCallback(async (data: LoginRequest) => {
    await authApi.login(data);
    const res = await authApi.getMe();
    setState({ isAuthenticated: true, user: res.data as User, isLoading: false });
  }, []);

  const logout = useCallback(async () => {
    await authApi.logout();
    setState({ isAuthenticated: false, user: null, isLoading: false });
  }, []);

  return (
    <AuthContext.Provider value={{ ...state, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
