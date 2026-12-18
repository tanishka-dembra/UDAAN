import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { getStoredToken, setStoredToken, udaanApi } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadHealth = useCallback(async () => {
    try {
      const res = await udaanApi.getHealth();
      setHealth(res);
    } catch {
      setHealth({ status: 'offline' });
    }
  }, []);

  const bootstrapSession = useCallback(async () => {
    await loadHealth();
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }

    try {
      const profile = await udaanApi.getMe();
      setUser(profile);
    } catch {
      setStoredToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [loadHealth]);

  useEffect(() => {
    bootstrapSession();
  }, [bootstrapSession]);

  useEffect(() => {
    const handleUnauthorized = () => {
      setStoredToken(null);
      setUser(null);
    };
    window.addEventListener('udaan:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('udaan:unauthorized', handleUnauthorized);
  }, []);

  const login = async (credentials) => {
    const res = await udaanApi.login(credentials);
    setStoredToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload) => {
    const res = await udaanApi.register(payload);
    setStoredToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
  };

  const refreshUser = async () => {
    const profile = await udaanApi.getMe();
    setUser(profile);
    return profile;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        health,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider');
  }
  return ctx;
}

