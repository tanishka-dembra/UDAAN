import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Ban,
  CheckCircle2,
  ClipboardCheck,
  IndianRupee,
  Layers,
  Users,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import ConfirmDialog from '../components/ui/ConfirmDialog';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatInr, formatLabel, udaanApi } from '../services/api';

export default function AdminDashboard() {
  const { user: currentAdmin } = useAuth();
  const [state, setState] = useState({
    loading: true,
    error: null,
    summary: null,
    users: [],
    claims: [],
  });
  const [pendingAction, setPendingAction] = useState(null);
  const [busy, setBusy] = useState(false);

  const loadAdminData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [summaryRes, usersRes, claimsRes] = await Promise.all([
        udaanApi.getDashboardSummary(),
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

  const executeStatusChange = async () => {
    if (!pendingAction) return;
    setBusy(true);
    try {
      await udaanApi.updateUserStatus(pendingAction.user.user_id, pendingAction.nextStatus);
      setPendingAction(null);
      await loadAdminData();
    } catch (err) {
      setPendingAction(null);
      setState((prev) => ({ ...prev, error: err.message }));
    } finally {
      setBusy(false);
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
        description="Verify partner NGOs, oversee asset listings and pending claims, and monitor verified livelihood outcomes across the platform."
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
          title="Users & Partner NGO Verification"
          subtitle="Manage account verification and platform access"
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
                      {row.full_name} · {row.email} · {row.location}
                    </p>
                  </div>
                ),
              },
              {
                key: 'role',
                header: 'Role',
                render: (row) => (
                  <span className="text-xs font-semibold uppercase text-[#4E534C]">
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
                header: 'Governance',
                render: (row) => {
                  if (row.user_id === currentAdmin?.user_id) {
                    return <span className="text-[11px] text-[#6B7069]">You</span>;
                  }
                  if (row.status === 'pending_verification' || row.status === 'suspended') {
                    return (
                      <button
                        type="button"
                        onClick={() =>
                          setPendingAction({ user: row, nextStatus: 'active' })
                        }
                        className="inline-flex items-center gap-1 rounded-md bg-[#0F4C45] px-2.5 py-1 text-xs font-medium text-white hover:bg-[#0B3A35]"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        {row.status === 'suspended' ? 'Reactivate' : 'Verify'}
                      </button>
                    );
                  }
                  return (
                    <button
                      type="button"
                      onClick={() =>
                        setPendingAction({ user: row, nextStatus: 'suspended' })
                      }
                      className="inline-flex items-center gap-1 rounded-md border border-rose-200 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                    >
                      <Ban className="h-3.5 w-3.5" />
                      Suspend
                    </button>
                  );
                },
              },
            ]}
          />
        </Panel>

        <Panel
          title="Recent Claims Queue"
          subtitle="Latest requests linking NGOs & beneficiaries"
          action={
            <Link to="/claims" className="text-xs font-semibold text-[#0F4C45] hover:underline">
              Review All
            </Link>
          }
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
            Active data source: <span className="font-semibold">{formatLabel(state.summary?.data_source || 'mock')}</span>
          </div>
        </Panel>
      </div>

      <ConfirmDialog
        open={Boolean(pendingAction)}
        title={
          pendingAction?.nextStatus === 'suspended'
            ? 'Suspend Account'
            : 'Verify & Activate Account'
        }
        message={
          pendingAction?.nextStatus === 'suspended'
            ? `Suspend ${pendingAction?.user?.organization_name}? They will immediately lose API access.`
            : `Activate ${pendingAction?.user?.organization_name} (${pendingAction?.user?.role?.toUpperCase()}) on UDAAN?`
        }
        confirmLabel={
          pendingAction?.nextStatus === 'suspended' ? 'Suspend User' : 'Confirm Activation'
        }
        tone={pendingAction?.nextStatus === 'suspended' ? 'danger' : 'primary'}
        busy={busy}
        onConfirm={executeStatusChange}
        onCancel={() => setPendingAction(null)}
      />
    </div>
  );
}
