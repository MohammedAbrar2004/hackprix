import { useState } from 'react';
import { useAuth } from '../context/AuthContext.jsx';
import { Icons } from '../icons.jsx';
import {
  AuthPageWrapper,
  AuthCard,
  AuthField,
  AuthInput,
  PasswordInput,
} from './AuthShared.jsx';

export default function Login() {
  const { login } = useAuth();

  const [identifier, setIdentifier] = useState('');
  const [password, setPassword]     = useState('');
  const [showPw, setShowPw]         = useState(false);
  const [loading, setLoading]       = useState(false);
  const [error, setError]           = useState('');
  const [shake, setShake]           = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  function validate() {
    const errs = {};
    if (!identifier.trim()) errs.identifier = 'Email or Employee Code is required';
    if (!password)          errs.password   = 'Password is required';
    return errs;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length) {
      setFieldErrors(errs);
      triggerShake();
      return;
    }
    setFieldErrors({});
    setError('');
    setLoading(true);
    try {
      await login({ identifier, password });
    } catch (err) {
      setError(err.message || 'Login failed. Please try again.');
      triggerShake();
    } finally {
      setLoading(false);
    }
  }

  function triggerShake() {
    setShake(true);
    setTimeout(() => setShake(false), 400);
  }

  return (
    <AuthPageWrapper>
      <div className="w-full max-w-md slide-up">
        {/* Title */}
        <div className="text-center mb-7">
          <h1 className="text-2xl font-bold text-fb-text">Welcome back</h1>
          <p className="text-sm text-fb-muted mt-1">Sign in to your HiveNet account</p>
        </div>

        {/* Form card */}
        <div className={shake ? 'shake' : ''}>
          <AuthCard>
            <h2 className="text-sm font-semibold text-fb-text mb-5">Sign in to HiveNet</h2>

            <form onSubmit={handleSubmit} noValidate className="space-y-4">
              {/* Global error */}
              {error && (
                <div className="flex items-center gap-2.5 p-3 rounded-lg bg-fb-red-dim border border-fb-red/20 fade-in">
                  <Icons.Alert size={14} className="text-fb-red flex-shrink-0" />
                  <p className="text-xs text-fb-red">{error}</p>
                </div>
              )}

              {/* Identifier */}
              <AuthField label="Email or Employee Code" error={fieldErrors.identifier}>
                <AuthInput
                  type="text"
                  placeholder="Enter Email or Employee Code"
                  value={identifier}
                  onChange={e => {
                    setIdentifier(e.target.value);
                    setFieldErrors(p => ({ ...p, identifier: '' }));
                  }}
                  autoComplete="username"
                  autoFocus
                />
              </AuthField>

              {/* Password */}
              <AuthField label="Password" error={fieldErrors.password}>
                <PasswordInput
                  placeholder="Enter your password"
                  value={password}
                  onChange={e => {
                    setPassword(e.target.value);
                    setFieldErrors(p => ({ ...p, password: '' }));
                  }}
                  show={showPw}
                  onToggle={() => setShowPw(v => !v)}
                  autoComplete="current-password"
                />
              </AuthField>

              {/* Submit */}
              <button
                type="submit"
                disabled={loading}
                className="btn-primary w-full py-2.5 rounded-xl text-sm font-semibold flex items-center justify-center gap-2 mt-2 disabled:opacity-60">
                {loading ? (
                  <>
                    <span className="w-4 h-4 border-2 border-fb-sidebar/30 border-t-fb-sidebar rounded-full animate-spin" />
                    Signing in…
                  </>
                ) : (
                  <>
                    <Icons.Lock size={14} />
                    Sign In
                  </>
                )}
              </button>
            </form>
          </AuthCard>
        </div>

        {/* Footer note */}
        <p className="text-center text-xs text-fb-muted mt-5">
          Contact your administrator if you need access.
        </p>
      </div>
    </AuthPageWrapper>
  );
}
