import { useCallback, useEffect, useState } from 'react';
import { ArrowUpRight, Briefcase, IndianRupee, Sprout } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { formatInr, udaanApi } from '../services/api';

export default function ImpactPage() {
  const [state, setState] = useState({ loading: true, error: null, items: [] });

  const loadImpact = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const res = await udaanApi.listImpactRecords();
      setState({ loading: false, error: null, items: res.items });
    } catch (err) {
      setState({ loading: false, error: err.message, items: [] });
    }
  }, []);

  useEffect(() => {
    loadImpact();
  }, [loadImpact]);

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
      />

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
          hint="Across active reporting periods"
          icon={Briefcase}
          accent="terracotta"
        />
        <StatCard
          label="Checkpoints Logged"
          value={state.items.length}
          hint="Stored in `udaan_impact_records`"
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
                const gain = Number(row.monthly_income_inr) - Number(row.baseline_income_inr);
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

