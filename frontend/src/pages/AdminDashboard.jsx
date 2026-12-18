import { useCallback, useEffect, useState } from 'react';
import {
  CheckCircle2,
  ClipboardCheck,
  IndianRupee,
  Layers,
  Users,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { formatInr, formatLabel, udaanApi } from '../services/api';

export default function AdminDashboard() {
  const [state, setState] = useState({
    loading: true,
    error: null,
    summary: null,
    users: [],
    claims: [],
  });
  const [updatingId, setUpdatingId] = useState(null);

  const loadAdminData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [summaryRes, usersRes, claimsRes] = await Promise.all([
        udaanApi.getDashboardSummary('admin'),
        udaanApi.listUsers(),
        udaanApi.listClaims(),
      ]);
      setState({
        loading: false,
        error: null,
        summary: summaryRes,
        users: usersRes.items,
        claims: claimsRes.items,
      });
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, []);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  const handleApproveUser = async (userId) => {
    setUpdatingId(userId);
    try {
      await udaanApi.updateUserStatus(userId, 'active');
      await loadAdminData();
    } catch (err) {
      setState((prev) => ({ ...prev, error: err.message }));
    } finally {
      setUpdatingId(null);
    }
  };

  if (state.loading) return <LoadingState label="Loading platform governance overview..." />;
  if (state.error) return <ErrorState message={state.error} onRetry={loadAdminData} />;

  const metrics = state.summary?.metrics || {};

  return (
    <div>
      <PageHeader
        eyebrow="Platform Administration"
        title="UDAAN Governance & Impact Overview"
        description="Monitor asset liquidity across donors, verify partner NGOs, oversee pending asset claims, and track verified livelihood outcomes."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total Asset Value"
          value={formatInr(metrics.total_asset_value_inr)}
          hint={`${metrics.available_assets || 0} of ${metrics.total_assets || 0} asset batches available`}
          icon={IndianRupee}
          accent="teal"
        />
        <StatCard
          label="Registered Organizations"
          value={metrics.total_users || 0}
          hint="Donors, partner NGOs & admins"
          icon={Users}
          accent="slate"
        />
        <StatCard
          label="Pending Claim Reviews"
          value={metrics.pending_claims || 0}
          hint={`${metrics.total_claims || 0} total asset claims tracked`}
          icon={ClipboardCheck}
          accent="terracotta"
        />
        <StatCard
          label="Avg Recorded Income"
          value={formatInr(metrics.avg_monthly_income_inr)}
          hint={`${metrics.total_jobs_supported || 0} livelihood jobs supported`}
          icon={Layers}
          accent="emerald"
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Panel
          title="Platform Directory & Verification"
          subtitle="Users stored in `udaan_users` DynamoDB schema"
          className="lg:col-span-2"
        >
          <DataTable
            rows={state.users}
            rowKey="user_id"
            columns={[
              {
                key: 'full_name',
                header: 'Organization / Contact',
                render: (row) => (
                  <div>
                    <p className="font-medium text-[#1C1E1B]">{row.organization_name}</p>
                    <p className="text-xs text-[#6B7069]">
                      {row.full_name} · {row.location}
                    </p>
                  </div>
                ),
              },
              {
                key: 'role',
                header: 'Role',
                render: (row) => (
                  <span className="text-xs font-medium uppercase text-[#4E534C]">
                    {row.role}
                  </span>
                ),
              },
              {
                key: 'status',
                header: 'Status',
                render: (row) => <StatusBadge status={row.status} />,
              },
              {
                key: 'actions',
                header: '',
                render: (row) =>
                  row.status === 'pending_verification' ? (
                    <button
                      type="button"
                      disabled={updatingId === row.user_id}
                      onClick={() => handleApproveUser(row.user_id)}
                      className="inline-flex items-center gap-1 rounded-md bg-[#0F4C45] px-2.5 py-1 text-xs font-medium text-white hover:bg-[#0B3A35] disabled:opacity-60"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Verify NGO
                    </button>
                  ) : null,
              },
            ]}
          />
        </Panel>

        <Panel
          title="Recent Claims Queue"
          subtitle="Latest requests linking NGOs & beneficiaries"
        >
          <div className="space-y-3">
            {state.claims.slice(0, 4).map((claim) => (
              <div
                key={claim.claim_id}
                className="rounded-lg border border-[#ECE9E1] bg-[#FAF9F6] p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-[#0F4C45]">
                    {claim.claim_id}
                  </span>
                  <StatusBadge status={claim.status} />
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#383C36]">
                  {claim.purpose_summary}
                </p>
                <p className="mt-2 text-[11px] text-[#6B7069]">
                  Asset {claim.asset_id} → Beneficiary {claim.beneficiary_id}
                </p>
              </div>
            ))}
            {state.claims.length === 0 && (
              <p className="text-xs text-[#6B7069]">No claims submitted yet.</p>
            )}
          </div>
          <div className="mt-4 border-t border-[#EFECE6] pt-3 text-[11px] text-[#6B7069]">
            DynamoDB tables active: <span className="font-mono">users</span>,{' '}
            <span className="font-mono">assets</span>,{' '}
            <span className="font-mono">beneficiaries</span>,{' '}
            <span className="font-mono">claims</span>,{' '}
            <span className="font-mono">impact_records</span>
            {' · '}
            {formatLabel(state.summary?.data_source || 'mock')}
          </div>
        </Panel>
      </div>
    </div>
  );
}

