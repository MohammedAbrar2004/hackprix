import { useState } from 'react';
import { BotProvider, useBot } from './context/BotContext.jsx';
import { AuthProvider, useAuth } from './context/AuthContext.jsx';
import { ThemeProvider } from './context/ThemeContext.jsx';
import Sidebar from './layout/Sidebar.jsx';
import Header from './layout/Header.jsx';
import { BOTS } from './bots/index.js';
import Login from './pages/Login.jsx';
import ChangePassword from './pages/ChangePassword.jsx';
import AccessDenied from './pages/AccessDenied.jsx';
import { canAccessBot, getDefaultBot } from './utils/roles.js';

function AppInner() {
  const { currentBot, currentPage, navigate, switchBot } = useBot();
  const { user } = useAuth();
  const [globalView, setGlobalView] = useState(null);

  if (!canAccessBot(user?.role, currentBot)) {
    const defaultBot = getDefaultBot(user?.role);
    return (
      <div className="min-h-screen bg-fb-bg text-fb-text">
        <Sidebar onGlobalNav={setGlobalView} />
        <Header />
        <main className="ml-56 pt-14 min-h-screen p-6">
          <AccessDenied onGoBack={() => switchBot(defaultBot)} />
        </main>
      </div>
    );
  }

  const bot = BOTS[currentBot];
  const PageComponent = bot.pages[currentPage] || bot.pages.dashboard;

  return (
    <div className="min-h-screen bg-fb-bg text-fb-text">
      <Sidebar onGlobalNav={setGlobalView} />
      <Header />
      <main className="ml-56 pt-14 min-h-screen p-6">
        {globalView === 'change-password' ? (
          <div className="fade-in">
            <ChangePassword onBack={() => setGlobalView(null)} />
          </div>
        ) : (
          <div className="fade-in" key={`${currentBot}__${currentPage}`}>
            <PageComponent onNavigate={navigate} />
          </div>
        )}
      </main>
    </div>
  );
}

function AppRouter() {
  const { user } = useAuth();

  if (!user) return <Login />;

  return (
    <BotProvider initialBot={getDefaultBot(user.role)}>
      <AppInner />
    </BotProvider>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <AppRouter />
      </AuthProvider>
    </ThemeProvider>
  );
}
