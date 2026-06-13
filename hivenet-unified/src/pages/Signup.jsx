import { useState } from 'react';
import { useAuth } from '../context/AuthContext.jsx';
import { Icons } from '../icons.jsx';
import {
  AuthPageWrapper,
  AuthCard,
  AuthField,
  AuthInput,
  PasswordInput,
  PasswordStrength,
  RoleCard,
} from './AuthShared.jsx';

export default function Signup({ onSwitch }) {
  const { signup } = useAuth();

  const [role, setRole]             = useState('employee');
  const [fullName, setFullName]     = useState('');
  const [email, setEmail]           = useState('');
  const [password, setPassword]     = useState('');
  const [confirm, setConfirm]       = useState('');
  const [showPw, setShowPw]         = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [terms, setTerms]           = useState(false);
  const [loading, setLoading]       = useState(false);
  const [error, setError]           = useState('');
  const [shake, setShake]           = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  function validate() {
    const errs = {};
    if (!fullName.trim())                         errs.fullName = 'Full name is required';
    if (!email.trim())                            errs.email = 'Email is required';
    else if (!/\S+@\S+\.\S+/.test(email))         errs.email = 'Enter a valid email';
    if (!password)                                errs.password = 'Password is required';
    else if (password.length < 8)                 errs.password = 'Minimum 8 characters';
    if (!confirm)                                 errs.confirm = 'Please confirm your password';
    else if (confirm !== password)                errs.confirm = 'Passwords do not match';
    if (!terms)                                   errs.terms = 'You must accept the terms';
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
      await signup({ fullName, email, password, role });
    } catch (err) {
      setError(err.message || 'Signup failed. Please try again.');
      triggerShake();
    } finally {
      setLoading(false);
    }
  }

  function triggerShake() {
    setShake(true);
    setTimeout(() => setShake(false), 400);
  }

  function clearField(key) {
    setFieldErrors(p => ({ ...p, [key]: '' }));
  }

  return (
    <AuthPageWrapper>
      <div className="w-full max-w-md slide-up">
        {/* Title */}
        <div className="text-center mb-7">
          <h1 className="text-2xl font-bold text-fb-text">Create an account</h1>
          <p className="text-sm text-fb-muted mt-1">Join HiveNet — intelligent operations await</p>
        </div>

        {/* Role selection */}
        <div className="grid grid-cols-2 gap-3 mb-6">
          <RoleCard role="employee" selected={role === 'employee'} onSelect={setRole} />
          <RoleCard role="employer" selected={role === 'employer'} onSelect={setRole} />
        </div>

        {/* Form card */}
        <div className={shake ? 'shake' : ''}>
          <AuthCard>
            <h2 className="text-sm font-semibold text-fb-text mb-5">
              Register as <span className="text-fb-accent capitalize">{role}</span>
            </h2>

            <form onSubmit={handleSubmit} noValidate className="space-y-4">
              {/* Global error */}
              {error && (
                <div className="flex items-center gap-2.5 p-3 rounded-lg bg-fb-red-dim border border-fb-red/20 fade-in">
                  <Icons.Alert size={14} className="text-fb-red flex-shrink-0" />
                  <p className="text-xs text-fb-red">{error}</p>
                </div>
              )}

              {/* Full Name */}
              <AuthField label="Full Name" error={fieldErrors.fullName}>
                <AuthInput
                  type="text"
                  placeholder="Jane Smith"
                  value={fullName}
                  onChange={e => { setFullName(e.target.value); clearField('fullName'); }}
                  autoComplete="name"
                />
              </AuthField>

              {/* Email */}
              <AuthField label="Email" error={fieldErrors.email}>
                <AuthInput
                  type="email"
                  placeholder="you@company.com"
                  value={email}
                  onChange={e => { setEmail(e.target.value); clearField('email'); }}
                  autoComplete="email"
                />
              </AuthField>

              {/* Password + strength */}
              <AuthField label="Password" error={fieldErrors.password}>
                <PasswordInput
                  placeholder="Create a strong password"
                  value={password}
                  onChange={e => { setPassword(e.target.value); clearField('password'); }}
                  show={showPw}
                  onToggle={() => setShowPw(v => !v)}
                  autoComplete="new-password"
                />
                <PasswordStrength password={password} />
              </AuthField>

              {/* Confirm Password */}
              <AuthField label="Confirm Password" error={fieldErrors.confirm}>
                <PasswordInput
                  placeholder="Repeat your password"
                  value={confirm}
                  onChange={e => { setConfirm(e.target.value); clearField('confirm'); }}
                  show={showConfirm}
                  onToggle={() => setShowConfirm(v => !v)}
                  autoComplete="new-password"
                />
              </AuthField>

              {/* Terms checkbox */}
              <div className="pt-1">
                <label className="flex items-start gap-2.5 cursor-pointer group">
                  <div
                    onClick={() => { setTerms(v => !v); clearField('terms'); }}
                    className={`mt-0.5 w-4 h-4 rounded border flex-shrink-0 flex items-center justify-center transition-all duration-150 cursor-pointer
                      ${terms
                        ? 'bg-fb-accent border-fb-accent'
                        : 'border-fb-border bg-fb-card2 group-hover:border-fb-accent/50'}`}>
                    {terms && <Icons.Check size={10} strokeWidth={3} className="text-fb-sidebar" />}
                  </div>
                  <span className="text-xs text-fb-muted leading-relaxed">
                    I agree to the{' '}
                    <button type="button" className="text-fb-accent hover:underline">Terms of Service</button>
                    {' '}and{' '}
                    <button type="button" className="text-fb-accent hover:underline">Privacy Policy</button>
                  </span>
                </label>
                {fieldErrors.terms && (
                  <p className="text-[11px] text-fb-red mt-1 ml-6">{fieldErrors.terms}</p>
                )}
              </div>

              {/* Submit */}
              <button
                type="submit"
                disabled={loading}
                className="btn-primary w-full py-2.5 rounded-xl text-sm font-semibold flex items-center justify-center gap-2 mt-1 disabled:opacity-60">
                {loading ? (
                  <>
                    <span className="w-4 h-4 border-2 border-fb-sidebar/30 border-t-fb-sidebar rounded-full animate-spin" />
                    Creating account…
                  </>
                ) : (
                  <>
                    <Icons.Shield size={14} />
                    Create Account
                  </>
                )}
              </button>
            </form>
          </AuthCard>
        </div>

        {/* Switch to Login */}
        <p className="text-center text-xs text-fb-muted mt-5">
          Already have an account?{' '}
          <button
            onClick={onSwitch}
            className="text-fb-accent hover:underline font-medium transition-colors">
            Sign in
          </button>
        </p>
      </div>
    </AuthPageWrapper>
  );
}
