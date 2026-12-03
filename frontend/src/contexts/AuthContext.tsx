import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api, { getActiveTenantId, setActiveTenantId } from '@/lib/api';
import type { User, AuthResponse, Institution } from '@/types';

interface AuthContextType {
  user: User | null;
  token: string | null;
  institutions: Institution[];
  currentInstitution: Institution | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  isSuperAdmin: boolean;
  isInstitutionAdmin: boolean;
  isFaculty: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => void;
  updateUser: (user: User) => void;
  switchInstitution: (institutionId: number) => void;
}

interface RegisterData {
  email: string;
  password: string;
  full_name: string;
  department?: string;
  phone?: string;
  institution_id?: number;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [currentInstitution, setCurrentInstitution] = useState<Institution | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Fetch available institutions
  const fetchInstitutions = useCallback(async () => {
    try {
      const res = await api.get<Institution[]>('/institutions');
      setInstitutions(res.data);
      const activeId = Number(getActiveTenantId());
      const matched = res.data.find((inst) => inst.id === activeId) || res.data[0] || null;
      if (matched) {
        setCurrentInstitution(matched);
        setActiveTenantId(matched.id);
      }
    } catch (err) {
      console.warn('Failed to fetch institutions, using default context', err);
    }
  }, []);

  useEffect(() => {
    fetchInstitutions();
    const storedToken = localStorage.getItem('token');
    const storedUser = localStorage.getItem('user');
    if (storedToken && storedUser) {
      setToken(storedToken);
      try {
        const parsed = JSON.parse(storedUser);
        setUser(parsed);
        if (parsed.institution_id) {
          setActiveTenantId(parsed.institution_id);
        }
      } catch {
        localStorage.removeItem('user');
      }
      // Verify token is still valid
      api.get('/auth/me')
        .then((res) => {
          setUser(res.data);
          localStorage.setItem('user', JSON.stringify(res.data));
          if (res.data.institution_id) {
            setActiveTenantId(res.data.institution_id);
          }
        })
        .catch(() => {
          localStorage.removeItem('token');
          localStorage.removeItem('user');
          setToken(null);
          setUser(null);
        })
        .finally(() => setIsLoading(false));
    } else {
      setIsLoading(false);
    }
  }, [fetchInstitutions]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await api.post<AuthResponse>('/auth/login', { email, password });
    const { access_token, user: userData } = res.data;
    setToken(access_token);
    setUser(userData);
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(userData));

    if (userData.institution_id) {
      setActiveTenantId(userData.institution_id);
    }
    await fetchInstitutions();
  }, [fetchInstitutions]);

  const register = useCallback(async (data: RegisterData) => {
    await api.post('/auth/register', data);
    await login(data.email, data.password);
  }, [login]);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  }, []);

  const updateUser = useCallback((updatedUser: User) => {
    setUser(updatedUser);
    localStorage.setItem('user', JSON.stringify(updatedUser));
  }, []);

  const switchInstitution = useCallback((institutionId: number) => {
    setActiveTenantId(institutionId);
    const matched = institutions.find((i) => i.id === institutionId) || null;
    setCurrentInstitution(matched);
    // Reload window so all components and cache re-query with the new X-Tenant-ID
    window.location.reload();
  }, [institutions]);

  const isSuperAdmin = user?.role === 'super_admin';
  const isInstitutionAdmin = user?.role === 'institution_admin' || user?.is_admin === true;
  const isFaculty = user?.role === 'faculty';

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        institutions,
        currentInstitution,
        isLoading,
        isAuthenticated: !!token && !!user,
        isAdmin: isSuperAdmin || isInstitutionAdmin,
        isSuperAdmin,
        isInstitutionAdmin,
        isFaculty,
        login,
        register,
        logout,
        updateUser,
        switchInstitution,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
