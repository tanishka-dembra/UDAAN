import { useCallback, useEffect, useState } from 'react';
import { ArrowUpRight, Briefcase, IndianRupee, Plus, Sprout, X } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatInr, udaanApi } from '../services/api';

const INITIAL_FORM = {
  claim_id: '',
  reporting_month: '2026-12',
  monthly_income_inr: 12000,
  jobs_supported: 1,
  sustainability_status: 'on_track',
  milestone_note: '',
};

export default function ImpactPage() {
  const { user } = useAuth();
  const role = user?.role;
  const canRecord = role === 'ngo' || role === 'admin';

  const [state, setState] = useState({
    loading: true,
    error: null,
    items: [],
    eligibleClaims: [],
  });
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  const loadImpact = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const requests = [udaanApi.listImpactRecords()];
      if (canRecord) requests.push(udaanApi.listClaims());

      const [impactRes, claimsRes] = await Promise.all(requests);
      const eligible = (claimsRes?.items || []).filter((c) =>
        ['approved', 'in_transit', 'delivered'].includes(c.status)
      );

      setState({
        loading: false,
        error: null,
        items: impactRes.items,
        eligibleClaims: eligible,
      });
      setForm((prev) => ({
        ...prev,
        claim_id: prev.claim_id || eligible[0]?.claim_id || '',
      }));
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, [canRecord]);

  useEffect(() => {
    loadImpact();
  }, [loadImpact]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError(null);
    try {
      await udaanApi.createImpactRecord({
        ...form,
        monthly_income_inr: Number(form.monthly_income_inr),
        jobs_supported: Number(form.jobs_supported),
      });
      setForm((prev) => ({ ...INITIAL_FORM, claim_id: prev.claim_id }));
      setShowForm(false);
      await loadImpact();
    } catch (err) {
      setSubmitError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (state.loading) return <LoadingState label="Loading impact ledger..." />;
  if (state.error) return <ErrorState message={state.error} onRetry={loadImpact} />;

  const totalJobs = state.items.reduce((acc, r) => acc + Number(r.jobs_supported || 0), 0);
  const avgIncome = state.items.length
    ? Math.round(
        state.items.reduce((acc, r) => acc + Number(r.monthly_income_inr || 0), 0) /
          state.items.length
      )
    : 0;
  const avgBaseline = state.items.length
    ? Math.round(
        state.items.reduce((acc, r) => acc + Number(r.baseline_income_inr || 0), 0) /
          state.items.length
      )
    : 0;

  return (
    <div>
      <PageHeader
        eyebrow="Outcome Measurement"
        title="Livelihood Impact Ledger"
        description="Monthly post-deployment income checkpoints verifying how donated assets convert into durable household earnings."
        actions={
          canRecord && (
            <button
              type="button"
              onClick={() => setShowForm((v) => !v)}
              className="inline-flex items-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35]"
            >
              {showForm ? <X className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
              {showForm ? 'Close Form' : 'Record Impact'}
            </button>
          )
        }
      />

      {showForm && canRecord && (
        <Panel
          title="Record Monthly Livelihood Outcome"
          subtitle="Tracks income uplift and jobs supported for an approved or delivered claim"
          className="mb-6"
        >
          {state.eligibleClaims.length === 0 ? (
            <p className="text-xs text-[#6B7069]">
              No approved or delivered claims available yet. Submit and approve a claim
              before recording field impact.
            </p>
          ) : (
            <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-[#383C36]">
                  Linked Claim
                </label>
                <select
                  required
                  value={form.claim_id}
                  onChange={(e) => setForm({ ...form, claim_id: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
                >
                  {state.eligibleClaims.map((c) => (
                    <option key={c.claim_id} value={c.claim_id}>
                      {c.claim_id} — Asset {c.asset_id} ({c.status})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-[#383C36]">
                  Reporting Month (YYYY-MM)
                </label>
                <input
                  required
                  pattern="\d{4}-\d{2}"
                  value={form.reporting_month}
                  onChange={(e) =>
                    setForm({ ...form, reporting_month: e.target.value })
                  }
                  placeholder="2026-12"
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#383C36]">
                  Monthly Income Earned (INR)
                </label>
                <input
                  type="number"
                  min={0}
                  required
                  value={form.monthly_income_inr}
                  onChange={(e) =>
                    setForm({ ...form, monthly_income_inr: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#383C36]">
                  Jobs Supported
                </label>
                <input
                  type="number"
                  min={1}
                  required
                  value={form.jobs_supported}
                  onChange={(e) =>
                    setForm({ ...form, jobs_supported: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#383C36]">
                  Sustainability Trajectory
                </label>
                <select
                  value={form.sustainability_status}
                  onChange={(e) =>
                    setForm({ ...form, sustainability_status: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
                >
                  <option value="on_track">On Track</option>
                  <option value="needs_support">Needs Support</option>
                  <option value="graduated">Graduated</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-[#383C36]">
                  Field Milestone Note
                </label>
                <input
                  required
                  minLength={3}
                  value={form.milestone_note}
                  onChange={(e) =>
                    setForm({ ...form, milestone_note: e.target.value })
                  }
                  placeholder="e.g., Fulfilled first school uniform batch order"
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
                />
              </div>

              {submitError && (
                <p className="text-xs font-medium text-rose-700 sm:col-span-2">
                  {submitError}
                </p>
              )}

              <div className="flex justify-end gap-2 sm:col-span-2">
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35] disabled:opacity-60"
                >
                  {submitting ? 'Recording...' : 'Save Impact Record'}
                </button>
              </div>
            </form>
          )}
        </Panel>
      )}

      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Avg Monthly Income"
          value={formatInr(avgIncome)}
          hint={`Up from ${formatInr(avgBaseline)} baseline`}
          icon={IndianRupee}
          accent="teal"
        />
        <StatCard
          label="Jobs Supported"
          value={totalJobs}
          hint="Across visible reporting periods"
          icon={Briefcase}
          accent="terracotta"
        />
        <StatCard
          label="Checkpoints Logged"
          value={state.items.length}
          hint="Persisted in `udaan_impact_records`"
          icon={Sprout}
          accent="emerald"
        />
      </div>

      <Panel
        title="Monthly Impact Records"
        subtitle="Comparing pre-asset baseline income against verified post-deployment monthly earnings"
      >
        <DataTable
          rows={state.items}
          rowKey="impact_id"
          emptyTitle="No impact records visible yet"
          emptyDescription="Impact checkpoints appear once deployed assets generate monthly reports."
          columns={[
            {
              key: 'reporting_month',
              header: 'Period',
              render: (row) => (
                <div>
                  <p className="font-mono text-xs font-semibold text-[#0F4C45]">
                    {row.reporting_month}
                  </p>
                  <p className="text-[11px] text-[#6B7069]">{row.impact_id}</p>
                </div>
              ),
            },
            {
              key: 'milestone_note',
              header: 'Field Milestone',
              render: (row) => (
                <div className="max-w-md">
                  <p className="text-xs leading-relaxed text-[#262924]">
                    {row.milestone_note}
                  </p>
                  <p className="mt-1 text-[11px] text-[#6B7069]">
                    Asset {row.asset_id} · Beneficiary {row.beneficiary_id}
                  </p>
                </div>
              ),
            },
            {
              key: 'monthly_income_inr',
              header: 'Income Uplift',
              render: (row) => {
                const gain =
                  Number(row.monthly_income_inr) - Number(row.baseline_income_inr);
                return (
                  <div className="text-xs tabular-nums">
                    <p className="font-semibold text-[#1C1E1B]">
                      {formatInr(row.monthly_income_inr)}/mo
                    </p>
                    <p className="inline-flex items-center gap-0.5 text-emerald-700">
                      <ArrowUpRight className="h-3 w-3" />+{formatInr(gain)} vs baseline
                    </p>
                  </div>
                );
              },
            },
            {
              key: 'jobs_supported',
              header: 'Jobs',
              render: (row) => (
                <span className="font-medium tabular-nums">{row.jobs_supported}</span>
              ),
            },
            {
              key: 'sustainability_status',
              header: 'Trajectory',
              render: (row) => <StatusBadge status={row.sustainability_status} />,
            },
          ]}
        />
      </Panel>
    </div>
  );
}
