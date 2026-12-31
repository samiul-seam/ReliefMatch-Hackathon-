import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { apiGet, apiPatch, apiPost, clearTokens, saveTokens } from "../lib/apiClient.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState("loading");

  useEffect(() => {
    if (!sessionStorage.getItem("reliefmatch.access")) {
      setStatus("signed-out");
      return;
    }
    apiGet("/accounts/me/")
      .then((account) => { setUser(account); setStatus("signed-in"); })
      .catch(() => { clearTokens(); setUser(null); setStatus("signed-out"); });
  }, []);

  async function login(email, password) {
    const tokens = await apiPost("/auth/token/", { username: email.trim().toLowerCase(), password }, { auth: false });
    saveTokens(tokens);
    try {
      const account = await apiGet("/accounts/me/");
      setUser(account);
      setStatus("signed-in");
      return account;
    } catch (error) {
      clearTokens();
      throw error;
    }
  }

  async function register(values) {
    return apiPost("/auth/register/", values, { auth: false });
  }

  async function updateProfile(values) {
    const account = await apiPatch("/accounts/profile/", values);
    setUser(account);
    return account;
  }

  function logout() {
    clearTokens();
    setUser(null);
    setStatus("signed-out");
  }

  const value = useMemo(() => ({ user, status, login, register, updateProfile, logout }), [user, status]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
