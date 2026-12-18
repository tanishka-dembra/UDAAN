import { useCallback, useEffect, useState } from 'react';
import { Plus, X } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatusBadge from '../components/ui/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatInr, formatLabel, udaanApi } from '../services/api';

const INITIAL_FORM = {
  full_name: '',
  demographic_group: 'woman_entrepreneur',
  skill_focus: '',
  location: '',
  monthly_income_baseline_inr: 4000,
};

export default function BeneficiariesPage() {
  const { user } = useAuth();
  const role = user?.role;

  const [state, setState] = useState({ loading: true, error: null, items: [] });
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  const loadBeneficiaries = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const res = await udaanApi.listBeneficiaries();
      setState({ loading: false, error: null, items: res.items });
    } catch (err) {
      setState({ loading: false, error: err.message, items: [] });
    }
  }, []);

  useEffect(() => {
    loadBeneficiaries();
  }, [loadBeneficiaries]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError(null);
    try {
      await udaanApi.createBeneficiary({
        ...form,
        monthly_income_baseline_inr: Number(form.monthly_income_baseline_inr),
      });
      setForm(INITIAL_FORM);
      setShowForm(false);
      await loadBeneficiaries();
    } catch (err) {
      setSubmitError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Community Roster"
        title="Verified Beneficiaries & Self-Help Groups"
        description="Skilled women, youth, and artisan collectives onboarded by partner NGOs to receive productive livelihood assets."
        actions={
          (role === 'ngo' || role === 'admin') && (
            <button
              type="button"
              onClick={() => setShowForm((v) => !v)}
              className="inline-flex items-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35]"
            >
              {showForm ? <X className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
              {showForm ? 'Close Form' : 'Register Beneficiary'}
            </button>
          )
        }
      />

      {showForm && (
        <Panel
          title="Register Beneficiary Profile"
          subtitle="Binds automatically to your authenticated NGO account"
          className="mb-6"
        >
          <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Beneficiary / SHG Name
              </label>
              <input
                required
                minLength={2}
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="e.g., Sunita Kumari"
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Demographic Cohort
              </label>
              <select
                value={form.demographic_group}
                onChange={(e) =>
                  setForm({ ...form, demographic_group: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              >
                <option value="winter_shelter">Winter Shelter</option>
                <option value="woman_entrepreneur">Woman Entrepreneur</option>
                <option value="youth">Youth</option>
                <option value="skilled_artisan">Skilled Artisan</option>
                <option value="self_help_group">Self-Help Group</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Livelihood Skill Focus
              </label>
              <input
                required
                minLength={3}
                value={form.skill_focus}
                onChange={(e) => setForm({ ...form, skill_focus: e.target.value })}
                placeholder="e.g., Garment alteration & boutique stitching"
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                District / Location
              </label>
              <input
                required
                minLength={2}
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                placeholder="e.g., Jaipur, Rajasthan"
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Baseline Monthly Income (INR)
              </label>
              <input
                type="number"
                min={0}
                required
                value={form.monthly_income_baseline_inr}
                onChange={(e) =>
                  setForm({ ...form, monthly_income_baseline_inr: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            {submitError && (
              <p className="text-xs font-medium text-rose-700 sm:col-span-2">
                {submitError}
              </p>
            )}

            <div className="flex items-end justify-end gap-2">
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35] disabled:opacity-60"
              >
                {submitting ? 'Saving...' : 'Save Beneficiary'}
              </button>
            </div>
          </form>
        </Panel>
      )}

      <Panel
        title="Beneficiary Profiles"
        subtitle={`${state.items.length} profile(s) registered`}
      >
        {state.loading ? (
          <LoadingState label="Loading beneficiaries..." />
        ) : state.error ? (
          <ErrorState message={state.error} onRetry={loadBeneficiaries} />
        ) : (
          <DataTable
            rows={state.items}
            rowKey="beneficiary_id"
            emptyTitle="No beneficiaries registered yet"
            emptyDescription="Register women, youth, or SHG entrepreneurs to prepare them for asset claims."
            columns={[
              {
                key: 'full_name',
                header: 'Beneficiary / Group',
                render: (row) => (
                  <div>
                    <p className="font-medium text-[#1C1E1B]">{row.full_name}</p>
                    <p className="text-xs text-[#6B7069]">{row.location}</p>
                  </div>
                ),
              },
              {
                key: 'demographic_group',
                header: 'Cohort',
                render: (row) => (
                  <span className="text-xs font-medium text-[#4E534C]">
                    {formatLabel(row.demographic_group)}
                  </span>
                ),
              },
              {
                key: 'skill_focus',
                header: 'Skill Focus',
                render: (row) => <span className="text-xs">{row.skill_focus}</span>,
              },
              {
                key: 'monthly_income_baseline_inr',
                header: 'Baseline Income',
                render: (row) => (
                  <span className="font-medium tabular-nums">
                    {formatInr(row.monthly_income_baseline_inr)}
                  </span>
                ),
              },
              {
                key: 'readiness_status',
                header: 'Readiness',
                render: (row) => <StatusBadge status={row.readiness_status} />,
              },
            ]}
          />
        )}
      </Panel>
    </div>
  );
}
