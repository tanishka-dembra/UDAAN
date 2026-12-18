import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Sprout } from 'lucide-react';
import { ROLES } from '../config/navigation';
import { useAuth } from '../context/AuthContext';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'donor',
    organization_name: '',
    location: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const user = await register(form);
      navigate(ROLES[user.role]?.defaultPath || '/', { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F7F6F2] px-4 py-12">
      <div className="w-full max-w-lg rounded-2xl border border-[#E6E4DD] bg-white p-8 shadow-xs">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#C26D3A] text-white">
            <Sprout className="h-4 w-4" />
          </div>
          <span className="text-base font-semibold text-[#1C1E1B]">
            UDAAN — Asset-to-Income Bank
          </span>
        </div>

        <h1 className="mt-5 font-serif text-3xl text-[#181A17]">
          Create your UDAAN account
        </h1>
        <p className="mt-1.5 text-sm text-[#5C615B]">
          Register as a Donor contributing productive equipment or as a Partner NGO
          deploying assets to verified beneficiaries.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-[#383C36]">Account Role</label>
            <div className="mt-1.5 grid grid-cols-2 gap-2.5">
              {[
                { id: 'donor', title: 'Donor', desc: 'List unused productive assets' },
                { id: 'ngo', title: 'NGO Partner', desc: 'Claim assets for beneficiaries' },
              ].map((option) => (
                <button
                  key={option.id}
                  type="button"
                  onClick={() => setForm({ ...form, role: option.id })}
                  className={`rounded-xl border p-3 text-left transition-colors ${
                    form.role === option.id
                      ? 'border-[#0F4C45] bg-[#0F4C45]/5'
                      : 'border-[#DAD7CE] hover:bg-[#FAF9F6]'
                  }`}
                >
                  <p className="text-sm font-semibold text-[#1C1E1B]">{option.title}</p>
                  <p className="mt-0.5 text-[11px] text-[#5C615B]">{option.desc}</p>
                </button>
              ))}
            </div>
            {form.role === 'ngo' && (
              <p className="mt-2 text-[11px] text-[#A55526]">
                Note: New NGO accounts begin as Pending Verification until approved by a
                Platform Admin.
              </p>
            )}
          </div>

          <div>
            <label className="block text-xs font-medium text-[#383C36]">Full Name</label>
            <input
              required
              minLength={2}
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              placeholder="Priya Deshmukh"
              className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-[#383C36]">Work Email</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              placeholder="priya@organization.org"
              className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-[#383C36]">
              Organization Name
            </label>
            <input
              required
              minLength={2}
              value={form.organization_name}
              onChange={(e) => setForm({ ...form, organization_name: e.target.value })}
              placeholder="Nirmaan Livelihoods Trust"
              className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-[#383C36]">
              City / State
            </label>
            <input
              required
              minLength={2}
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              placeholder="Nagpur, Maharashtra"
              className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-[#383C36]">
              Password (minimum 8 characters)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              placeholder="Create a strong password"
              className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
            />
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2.5 text-xs text-rose-800 sm:col-span-2">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#0B3A35] disabled:opacity-60 sm:col-span-2"
          >
            {submitting ? 'Creating account...' : 'Create Account'}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-[#5C615B]">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-[#0F4C45] hover:underline">
            Sign in instead
          </Link>
        </p>
      </div>
    </div>
  );
}

