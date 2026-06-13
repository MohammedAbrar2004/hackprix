import { useState } from 'react';
import { useAuth } from '../context/AuthContext.jsx';
import { Icons } from '../icons.jsx';
import { Card } from '../components.jsx';
import { AuthField, PasswordInput, PasswordStrength } from './AuthShared.jsx';

export default function ChangePassword({ onBack }) {
  const { changePassword } = useAuth();

  const [currentPw, setCurrentPw]   = useState('');
  const [newPw, setNewPw]           = useState('');
  const [confirmPw, setConfirmPw]   = useState('');
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNew, setShowNew]         = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [loading, setLoading]       = useState(false);
  const [error, setError]           = useState('');
  const [success, setSuccess]       = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [shake, setShake]           = useState(false);

  function validate() {
    const errs = {};
    if (!currentPw)                          errs.currentPw  = 'Current password is required';
    if (!newPw)                              errs.newPw      = 'New password is required';
    else if (newPw.length < 8)              errs.newPw      = 'Must be at least 8 characters';
    else if (newPw === currentPw)           errs.newPw      = 'New password must differ from current';
    if (!confirmPw)                          errs.confirmPw  = 'Please confirm your new password';
    else if (confirmPw !== newPw)           errs.confirmPw  = 'Passwords do not match';
    return errs;
  }

  function triggerShake() {
    setShake(true);
    setTimeout(() => setShake(false), 400);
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
      await changePassword({ currentPassword: currentPw, newPassword: newPw });
      setSuccess(true);
    } catch (err) {
      setError(err.message || 'Failed to update password. Please try again.');
      triggerShake();
    } finally {
      setLoading(false);
    }
  }

  /* ── Success state ─────────────────────────────────────────────────── */
  if (success) {
    return (
      <div className="max-w-md mx-auto mt-8 slide-up">
        <Card className="p-8 text-center">
          <div className="w-14 h-14 rounded-full bg-fb-green-dim flex items-center justify-center mx-auto mb-4">
            <Icons.Check size={26} className="text-fb-green" strokeWidth={2.5} />
          </div>
          <h2 className="text-base font-semibold text-fb-text mb-1">Password Updated</h2>
          <p className="text-xs text-fb-muted mb-6">Your password has been changed successfully.</p>
          <button
            onClick={onBack}
            className="btn-primary px-6 py-2.5 rounded-xl text-sm font-semibold inline-flex items-center gap-2">
            <Icons.Dashboard size={14} />
            Back to Dashboard
          </button>
        </Card>
      </div>
    );
  }

  /* ── Form ──────────────────────────────────────────────────────────── */
  return (
    <div className="max-w-md mx-auto mt-8 slide-up">
      {/* Page header */}
      <div className="flex items-center gap-3 mb-6">
        <button
          onClick={onBack}
          className="w-8 h-8 rounded-lg bg-fb-card2 border border-fb-border flex items-center justify-center
                     text-fb-muted hover:text-fb-accent hover:border-fb-accent/40 transition-colors">
          <Icons.ChevronDown size={14} style={{ transform: 'rotate(90deg)' }} />
        </button>
        <div>
          <h1 className="text-sm font-semibold text-fb-text">Change Password</h1>
          <p className="text-xs text-fb-muted">Update your account password securely</p>
        </div>
      </div>

      {/* Form card */}
      <div className={shake ? 'shake' : ''}>
        <Card className="p-6">
          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            {/* Global error */}
            {error && (
              <div className="flex items-center gap-2.5 p-3 rounded-lg bg-fb-red-dim border border-fb-red/20 fade-in">
                <Icons.Alert size={14} className="text-fb-red flex-shrink-0" />
                <p className="text-xs text-fb-red">{error}</p>
              </div>
            )}

            {/* Current password */}
            <AuthField label="Current Password" error={fieldErrors.currentPw}>
              <PasswordInput
                placeholder="Enter current password"
                value={currentPw}
                onChange={e => { setCurrentPw(e.target.value); setFieldErrors(p => ({ ...p, currentPw: '' })); }}
                show={showCurrent}
                onToggle={() => setShowCurrent(v => !v)}
                autoComplete="current-password"
              />
            </AuthField>

            {/* New password */}
            <AuthField label="New Password" error={fieldErrors.newPw}>
              <PasswordInput
                placeholder="Enter new password"
                value={newPw}
                onChange={e => { setNewPw(e.target.value); setFieldErrors(p => ({ ...p, newPw: '' })); }}
                show={showNew}
                onToggle={() => setShowNew(v => !v)}
                autoComplete="new-password"
              />
              <PasswordStrength password={newPw} />
            </AuthField>

            {/* Confirm new password */}
            <AuthField label="Confirm New Password" error={fieldErrors.confirmPw}>
              <PasswordInput
                placeholder="Re-enter new password"
                value={confirmPw}
                onChange={e => { setConfirmPw(e.target.value); setFieldErrors(p => ({ ...p, confirmPw: '' })); }}
                show={showConfirm}
                onToggle={() => setShowConfirm(v => !v)}
                autoComplete="new-password"
              />
            </AuthField>

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full py-2.5 rounded-xl text-sm font-semibold
                         flex items-center justify-center gap-2 mt-2 disabled:opacity-60">
              {loading ? (
                <>
                  <span className="w-4 h-4 border-2 border-fb-sidebar/30 border-t-fb-sidebar rounded-full animate-spin" />
                  Updating…
                </>
              ) : (
                <>
                  <Icons.Shield size={14} />
                  Update Password
                </>
              )}
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
}
