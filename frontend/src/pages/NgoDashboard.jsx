import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight, ClipboardCheck, Package, TrendingUp, Users } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatInr, formatLabel, udaanApi } from '../services/api';

export default function NgoDashboard() {
  const { user } = useAuth();
  const [state, setState] = useState({
    loading: true,
    error: null,
    summary: null,
    availableAssets: [],
    beneficiaries: [],
  });

  const loadNgoData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [summaryRes, assetsRes, benRes] = await Promise.all([
        udaanApi.getDashboardSummary(),
        udaanApi.listAssets({ status: 'available' }),
        udaanApi.listBeneficiaries(),
      ]);
      setState({
        loading: false,
        error: null,
        summary: summaryRes,
        availableAssets: assetsRes.items,
        beneficiaries: benRes.items,
      });
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, []);

  useEffect(() => {
    loadNgoData();
  }, [loadNgoData]);

  if (state.loading) return <LoadingState label="Loading NGO partner workspace..." />;
  if (state.error) return <ErrorState message={state.error} onRetry={loadNgoData} />;

  const metrics = state.summary?.metrics || {};
  const avgBaseline = state.beneficiaries.length
    ? Math.round(
        state.beneficiaries.reduce(
          (acc, b) => acc + Number(b.monthly_income_baseline_inr || 0),
          0
        ) / state.beneficiaries.length
      )
    : 0;

  return (
    <div>
      <PageHeader
        eyebrow="NGO Partner Workspace"
        title="Match Productive Assets to Verified Livelihoods"
        description="Browse available donor equipment, maintain verified beneficiary profiles, submit claims, and report monthly livelihood impact."
        actions={
          <Link
            to="/assets"
            className="inline-flex items-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35]"
          >
            Browse Available Assets
            <ArrowRight className="h-4 w-4" />
          </Link>
        }
      />

      {user?.status === 'pending_verification' && (
        <div className="mb-6 flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3.5 text-xs text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <div>
            <p className="font-semibold">Account Pending Admin Verification</p>
            <p className="mt-0.5">
              You can browse available assets and register beneficiaries now. Asset claim
              submissions unlock once an UDAAN Admin verifies your NGO organization.
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Available Assets"
          value={state.availableAssets.length}
          hint="Ready to claim from verified donors"
          icon={Package}
          accent="teal"
        />
        <StatCard
          label="My Beneficiaries"
          value={metrics.total_beneficiaries || 0}
          hint="Women, youth & SHG cohorts registered"
          icon={Users}
          accent="terracotta"
        />
        <StatCard
          label="Submitted Claims"
          value={metrics.total_claims || 0}
          hint={`${metrics.pending_claims || 0} awaiting Admin review`}
          icon={ClipboardCheck}
          accent="slate"
        />
        <StatCard
          label="Baseline Monthly Avg"
          value={formatInr(avgBaseline)}
          hint="Pre-asset household income benchmark"
          icon={TrendingUp}
          accent="emerald"
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Panel
          title="Ready-to-Claim Assets"
          subtitle="Equipment currently available in the UDAAN Asset Bank"
          action={
            <Link to="/claims" className="text-xs font-semibold text-[#0F4C45] hover:underline">
              Submit Claim
            </Link>
          }
        >
          <DataTable
            rows={state.availableAssets}
            rowKey="asset_id"
            columns={[
              {
                key: 'title',
                header: 'Asset',
                render: (row) => (
                  <div>
                    <p className="font-medium text-[#1C1E1B]">{row.title}</p>
                    <p className="text-xs text-[#6B7069]">
                      {formatLabel(row.category)} · {row.location}
                    </p>
                  </div>
                ),
              },
              {
                key: 'quantity',
                header: 'Qty',
                render: (row) => <span className="tabular-nums">{row.quantity}</span>,
              },
              {
                key: 'status',
                header: 'Status',
                render: (row) => <StatusBadge status={row.status} />,
              },
            ]}
          />
        </Panel>

        <Panel
          title="My Registered Beneficiaries"
          subtitle="Individuals & SHGs prepared for asset deployment"
          action={
            <Link
              to="/beneficiaries"
              className="text-xs font-semibold text-[#0F4C45] hover:underline"
            >
              Manage Roster
            </Link>
          }
        >
          <DataTable
            rows={state.beneficiaries}
            rowKey="beneficiary_id"
            emptyTitle="No beneficiaries registered yet"
            emptyDescription="Add your first beneficiary profile from the Beneficiaries tab."
            columns={[
              {
                key: 'full_name',
                header: 'Beneficiary',
                render: (row) => (
                  <div>
                    <p className="font-medium text-[#1C1E1B]">{row.full_name}</p>
                    <p className="text-xs text-[#6B7069]">{row.skill_focus}</p>
                  </div>
                ),
              },
              {
                key: 'demographic_group',
                header: 'Cohort',
                render: (row) => (
                  <span className="text-xs text-[#4E534C]">
                    {formatLabel(row.demographic_group)}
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
        </Panel>
      </div>
    </div>
  );
}
