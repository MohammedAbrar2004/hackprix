import { createContext, useContext, useState, useEffect } from 'react';

const ThemeCtx = createContext(null);
export const useTheme = () => useContext(ThemeCtx);

export function ThemeProvider({ children }) {
  const [dark, setDark] = useState(() => {
    const stored = localStorage.getItem('hivenet-theme');
    return stored ? stored === 'dark' : true;
  });

  useEffect(() => {
    document.body.classList.toggle('light', !dark);
    localStorage.setItem('hivenet-theme', dark ? 'dark' : 'light');
  }, [dark]);

  return (
    <ThemeCtx.Provider value={{ dark, toggle: () => setDark(d => !d) }}>
      {children}
    </ThemeCtx.Provider>
  );
}
