import { createContext, useContext, useState } from 'react';

const AuthCtx = createContext(null);
export const useAuth = () => useContext(AuthCtx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);

  async function parseJsonOrThrow(res) {
    const ct = res.headers.get('content-type') || '';
    if (!ct.includes('application/json')) {
      // Backend is down or proxy returned HTML fallback
      throw new Error(
        res.status === 503
          ? 'HRBot backend is not running. Start it with: cd hrbot && npm run dev'
          : `Unexpected server response (${res.status}). Please check the backend is running.`
      );
    }
    return res.json();
  }

  const login = async ({ identifier, password }) => {
    const res = await fetch('/hrbot/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ identifier: identifier.trim(), password }),
    });
    const data = await parseJsonOrThrow(res);
    if (!res.ok) throw new Error(data.error || 'Login failed');
    setUser(data);
  };

  const changePassword = async ({ currentPassword, newPassword }) => {
    const res = await fetch('/hrbot/api/auth/change-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ emp_id: user.id, currentPassword, newPassword }),
    });
    const data = await parseJsonOrThrow(res);
    if (!res.ok) throw new Error(data.error || 'Failed to update password');
    return data;
  };

  const logout = () => setUser(null);

  return (
    <AuthCtx.Provider value={{ user, login, changePassword, logout }}>
      {children}
    </AuthCtx.Provider>
  );
}
