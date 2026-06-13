import { Icons } from '../icons.jsx';

export default function AccessDenied({ onGoBack }) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] text-center fade-in">
      <div className="w-16 h-16 rounded-2xl bg-fb-red-dim flex items-center justify-center mb-5">
        <Icons.Shield size={32} className="text-fb-red" />
      </div>
      <h1 className="text-xl font-bold text-fb-text mb-2">Access Denied</h1>
      <p className="text-sm text-fb-muted max-w-xs mb-6">
        You don't have permission to access this section. Contact your manager if you think this is a mistake.
      </p>
      <button onClick={onGoBack} className="btn-primary px-5 py-2 text-sm rounded-lg">
        Go to Dashboard
      </button>
    </div>
  );
}
