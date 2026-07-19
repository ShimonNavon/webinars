import { createContext, useContext, useEffect, useState } from "react";

import { api } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/api/auth/me/")
      .then((data) => setUser(data.user))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const value = {
    user,
    loading,
    isOrganizer: user?.role === "organizer" && user?.organizer_status === "approved",
    setUser,
    logout: async () => {
      await api.post("/api/auth/logout/");
      setUser(null);
    },
  };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
