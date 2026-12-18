import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Lock, Mail, Sprout } from 'lucide-react';
import { ROLES } from '../config/navigation';
import { useAuth } from '../context/AuthContext';

// Seeded accounts from backend/app/db/mock_store.py (Mock Mode & LocalStack Demo)
const MOCK_DEMO_ACCOUNTS = [
  { label: 'Donor', email: 'meera@kulkarnitextiles.org', roleHint: 'Kulkarni Apparel' },
  { label: 'NGO 1', email: 'ananya@sakshamlivelihoods.org', roleHint: 'Saksham Collective' },
  { label: 'NGO 2', email: 'rohan@himachalwinter.org', roleHint: 'Himachal Winter' },
  { label: 'Admin', email: 'admin@udaanbank.org', roleHint: 'UDAAN Foundation' },
];

export default function LoginPage() {
  const { login, health } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: '', password: '' });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const showDemoAccounts = health?.data_source === 'mock' || Boolean(health?.localstack);

  const submitLogin = async (email, password) => {
    setSubmitting(true);
    setError(null);
    try {
      const user = await login({ email, password });
      const target = location.state?.from?.pathname || ROLES[user.role]?.defaultPath || '/';
      navigate(target, { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    submitLogin(form.email, form.password);
  };

  return (
    <div className="flex min-h-screen bg-[#F7F6F2]">
      {/* Brand Context Column */}
      <div className="hidden w-5/12 flex-col justify-between bg-[#16221F] p-12 text-[#E7ECE9] lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#C26D3A] text-white">
            <Sprout className="h-5 w-5" />
          </div>
          <div>
            <p className="text-lg font-semibold text-white">UDAAN</p>
            <p className="text-xs text-[#9EB0AA]">Asset-to-Income Bank</p>
          </div>
        </div>

        <div className="max-w-md">
          <p className="text-xs font-semibold tracking-wider text-[#E09B6B] uppercase">
            Winter Relief &amp; Livelihood Infrastructure
          </p>
          <h1 className="mt-3 font-serif text-4xl leading-tight text-white">
            Deliver winter warmth and productive assets without double-claims.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-[#B2C0BB]">
            Donors list blankets, jackets, shelter heaters, and equipment; partner NGOs
            atomically reserve supplies for night shelters and community collectives via
            DynamoDB transactions.
          </p>
        </div>

        <p className="text-xs text-[#8DA099]">
          Secured with PBKDF2 password hashing, JWT RBAC, and private S3 asset media.
        </p>
      </div>

      {/* Login Form Column */}
      <div className="flex flex-1 items-center justify-center px-4 py-12 sm:px-8">
        <div className="w-full max-w-md rounded-2xl border border-[#E6E4DD] bg-white p-8 shadow-xs">
          <div className="mb-6 flex items-center gap-2.5 lg:hidden">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#C26D3A] text-white">
              <Sprout className="h-4 w-4" />
            </div>
            <span className="text-base font-semibold text-[#1C1E1B]">UDAAN</span>
          </div>

          <h2 className="font-serif text-3xl text-[#181A17]">Sign in to UDAAN</h2>
          <p className="mt-1.5 text-sm text-[#5C615B]">
            Access your Donor, NGO Partner, or Administrator workspace.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Work Email
              </label>
              <div className="relative mt-1">
                <Mail className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-[#7B8078]" />
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  placeholder="you@organization.org"
                  className="w-full rounded-lg border border-[#D8D5CC] py-2 pr-3 pl-9 text-sm focus:border-[#0F4C45] focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Password
              </label>
              <div className="relative mt-1">
                <Lock className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-[#7B8078]" />
                <input
                  type="password"
                  required
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  placeholder="Enter your password"
                  className="w-full rounded-lg border border-[#D8D5CC] py-2 pr-3 pl-9 text-sm focus:border-[#0F4C45] focus:outline-none"
                />
              </div>
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2.5 text-xs text-rose-800">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#0B3A35] disabled:opacity-60"
            >
              {submitting ? 'Signing in...' : 'Sign In'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          {showDemoAccounts && (
            <div className="mt-6 rounded-xl border border-dashed border-[#D8D5CC] bg-[#FAF9F6] p-4">
              <p className="text-[11px] font-semibold tracking-wide text-[#5C615B] uppercase">
                {health?.localstack ? 'LocalStack Seed Accounts' : 'Local Mock Seed Accounts'} (Password: Udaan@123)
              </p>
              <div className="mt-2.5 grid grid-cols-2 gap-2 sm:grid-cols-4">
                {MOCK_DEMO_ACCOUNTS.map((acct) => (
                  <button
                    key={acct.email}
                    type="button"
                    disabled={submitting}
                    onClick={() => {
                      setForm({ email: acct.email, password: 'Udaan@123' });
                      submitLogin(acct.email, 'Udaan@123');
                    }}
                    className="rounded-lg border border-[#DAD7CE] bg-white px-2 py-2 text-left transition-colors hover:border-[#0F4C45]"
                  >
                    <p className="text-xs font-semibold text-[#0F4C45]">{acct.label}</p>
                    <p className="truncate text-[10px] text-[#6B7069]">{acct.roleHint}</p>
                  </button>
                ))}
              </div>
            </div>
          )}

          <p className="mt-6 text-center text-xs text-[#5C615B]">
            New to UDAAN?{' '}
            <Link to="/register" className="font-semibold text-[#0F4C45] hover:underline">
              Create a Donor or NGO account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

