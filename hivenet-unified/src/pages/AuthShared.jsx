import { Icons } from '../icons.jsx';
import logo from '../layout/HiveNetLogo.png';
import { ThemeToggle } from '../components.jsx';

export { ThemeToggle };

/* ── Role selection card ──────────────────────────────────────────── */
export function RoleCard({ role, selected, onSelect }) {
  const isEmployee = role === 'employee';
  return (
    <button
      type="button"
      onClick={() => onSelect(role)}
      className={`flex flex-col items-center gap-2.5 p-4 rounded-xl border-2 transition-all duration-200 cursor-pointer w-full
        ${selected
          ? 'border-fb-accent bg-fb-accent-dim text-fb-accent'
          : 'border-fb-border card-glass text-fb-muted hover:border-fb-accent/50 hover:text-fb-accent'
        }`}>
      <div className={`w-10 h-10 rounded-lg flex items-center justify-center transition-all duration-200
        ${selected ? 'bg-fb-accent/20' : 'bg-fb-card2'}`}>
        {isEmployee
          ? <Icons.UserCircle size={20} />
          : <Icons.Briefcase size={20} />}
      </div>
      <div className="text-center">
        <div className={`text-sm font-semibold ${selected ? 'text-fb-accent' : 'text-fb-text'}`}>
          {isEmployee ? 'Employee' : 'Employer'}
        </div>
        <div className={`text-[10px] mt-0.5 ${selected ? 'text-fb-accent/70' : 'text-fb-muted'}`}>
          {isEmployee ? 'Staff & Worker' : 'Manager & Owner'}
        </div>
      </div>
      {selected && (
        <div className="w-4 h-4 rounded-full bg-fb-accent flex items-center justify-center">
          <Icons.Check size={10} strokeWidth={2.5} className="text-fb-sidebar" />
        </div>
      )}
    </button>
  );
}

/* ── Full-page auth wrapper with header ──────────────────────────── */
export function AuthPageWrapper({ children }) {
  return (
    <div className="min-h-screen bg-fb-bg text-fb-text flex flex-col">
      {/* Auth header */}
      <header className="flex items-center justify-between px-6 py-4 border-b border-fb-border flex-shrink-0">
        <div className="flex items-center gap-3">
          <img src={logo} alt="HiveNet" className="w-9 h-9 object-contain" />
          <div>
            <div className="text-sm font-bold text-fb-text tracking-tight">HiveNet</div>
            <div className="text-[9px] text-fb-muted">Unified Intelligence Platform</div>
          </div>
        </div>
        <ThemeToggle />
      </header>

      {/* Page content */}
      <div className="flex-1 flex items-center justify-center p-6">
        {children}
      </div>
    </div>
  );
}

/* ── Password input with show/hide toggle ────────────────────────── */
export function PasswordInput({ show, onToggle, ...props }) {
  return (
    <div className="relative">
      <input
        type={show ? 'text' : 'password'}
        className="w-full bg-fb-card2 border border-fb-border rounded-lg px-3 py-2.5 pr-10
                   text-sm text-fb-text placeholder-fb-dim focus:border-fb-accent/60 transition-colors"
        {...props}
      />
      <button
        type="button"
        onClick={onToggle}
        tabIndex={-1}
        className="absolute right-3 top-1/2 -translate-y-1/2 text-fb-muted hover:text-fb-accent transition-colors">
        {show ? <Icons.EyeOff size={15} /> : <Icons.Eye size={15} />}
      </button>
    </div>
  );
}

/* ── Auth card container ──────────────────────────────────────────── */
export function AuthCard({ children }) {
  return (
    <div className="card-glass rounded-2xl border border-fb-border p-6 shadow-2xl">
      {children}
    </div>
  );
}

/* ── Form field wrapper ───────────────────────────────────────────── */
export function AuthField({ label, error, children }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label className="text-xs font-medium text-fb-muted uppercase tracking-wider">{label}</label>
      {children}
      {error && <p className="text-[11px] text-fb-red">{error}</p>}
    </div>
  );
}

/* ── Standard text input ─────────────────────────────────────────── */
export function AuthInput(props) {
  return (
    <input
      className="w-full bg-fb-card2 border border-fb-border rounded-lg px-3 py-2.5
                 text-sm text-fb-text placeholder-fb-dim focus:border-fb-accent/60 transition-colors"
      {...props}
    />
  );
}

/* ── Password strength indicator ─────────────────────────────────── */
const STRENGTH_COLORS = ['bg-fb-red', 'bg-orange-400', 'bg-fb-accent', 'bg-fb-green'];
const STRENGTH_LABELS = ['Weak', 'Fair', 'Good', 'Strong'];

export function PasswordStrength({ password }) {
  const score = calcStrength(password);
  if (!password) return null;
  return (
    <div className="flex items-center gap-2 mt-1">
      <div className="flex gap-1 flex-1">
        {[0, 1, 2, 3].map(i => (
          <div
            key={i}
            className={`strength-seg flex-1 ${i <= score ? STRENGTH_COLORS[score] : 'bg-fb-border'}`}
          />
        ))}
      </div>
      <span className={`text-[10px] font-medium ${STRENGTH_COLORS[score].replace('bg-', 'text-')}`}>
        {STRENGTH_LABELS[score]}
      </span>
    </div>
  );
}

function calcStrength(pw) {
  if (!pw) return 0;
  let s = 0;
  if (pw.length >= 8)                    s++;
  if (/[A-Z]/.test(pw))                  s++;
  if (/[0-9]/.test(pw))                  s++;
  if (/[^A-Za-z0-9]/.test(pw))           s++;
  return Math.min(s, 3);
}
