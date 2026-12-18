import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, IndianRupee, PackageCheck, Sparkles, Truck } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { ROLES } from '../config/navigation';
import { formatInr, formatLabel, udaanApi } from '../services/api';

export default function DonorDashboard() {
  const donorId = ROLES.donor.activePersonaId;
  const [state, setState] = useState({ loading: true, error: null, assets: [], claims: [], impact: [] });

  const loadDonorData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [assetsRes, claimsRes, impactRes] = await Promise.all([
        udaanApi.listAssets({ donor_id: donorId }),
        udaanApi.listClaims(),
        udaanApi.listImpactRecords(),
      ]);
      const donorAssetIds = new Set(assetsRes.items.map((a) => a.asset_id));
      setState({
        loading: false,
        error: null,
        assets: assetsRes.items,
        claims: claimsRes.items.filter((c) => donorAssetIds.has(c.asset_id)),
        impact: impactRes.items.filter((i) => donorAssetIds.has(i.asset_id)),
      });
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, [donorId]);

  useEffect(() => {
    loadDonorData();
  }, [loadDonorData]);

  if (state.loading) return <LoadingState label="Loading donor workspace..." />;
  if (state.error) return <ErrorState message={state.error} onRetry={loadDonorData} />;

  const totalValue = state.assets.reduce((acc, a) => acc + Number(a.estimated_value_inr || 0), 0);
  const deployedCount = state.assets.filter((a) => a.status === 'deployed').length;
  const jobsSupported = state.impact.reduce((acc, r) => acc + Number(r.jobs_supported || 0), 0);

  return (
    <div>
      <PageHeader
        eyebrow="Donor Workspace"
        title="Turn Idle Equipment Into Livelihoods"
        description="Track productive machinery you have contributed to UDAAN, review partner NGO claims, and follow verified monthly household income outcomes."
        actions={
          <Link
            to="/assets"
            className="inline-flex items-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35]"
          >
            List Productive Asset
            <ArrowRight className="h-4 w-4" />
          </Link>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="My Contributed Assets"
          value={state.assets.length}
          hint="Equipment batches registered under your org"
          icon={PackageCheck}
          accent="teal"
        />
        <StatCard
          label="Estimated Asset Value"
          value={formatInr(totalValue)}
          hint="Productive capital unlocked for communities"
          icon={IndianRupee}
          accent="terracotta"
        />
        <StatCard
          label="Active NGO Claims"
          value={state.claims.length}
          hint={`${deployedCount} batch(es) currently deployed in field`}
          icon={Truck}
          accent="slate"
        />
        <StatCard
          label="Livelihoods Supported"
          value={jobsSupported || '—'}
          hint="Recorded from deployed asset impact logs"
          icon={Sparkles}
          accent="emerald"
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Panel
          title="My Contributed Assets"
          subtitle="Equipment visibility across available, claimed, and deployed stages"
          className="lg:col-span-2"
          action={
            <Link to="/assets" className="text-xs font-semibold text-[#0F4C45] hover:underline">
              Open Asset Bank
            </Link>
          }
        >
          <DataTable
            rows={state.assets}
            rowKey="asset_id"
            columns={[
              {
                key: 'title',
                header: 'Asset',
                render: (row) => (
                  <div>
                    <p className="font-medium text-[#1C1E1B]">{row.title}</p>
                    <p className="text-xs text-[#6B7069]">
                      {formatLabel(row.category)} · Qty {row.quantity} · {row.location}
                    </p>
                  </div>
                ),
              },
              {
                key: 'estimated_value_inr',
                header: 'Value',
                render: (row) => (
                  <span className="font-medium tabular-nums">
                    {formatInr(row.estimated_value_inr)}
                  </span>
                ),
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
          title="Stage 2 & 3 Roadmap"
          subtitle="Planned AWS integrations for Donor workflows"
        >
          <div className="space-y-4 text-xs leading-relaxed text-[#4E534C]">
            <div className="rounded-lg bg-[#FAF9F6] p-3.5 ring-1 ring-[#EAE7DF]">
              <p className="font-semibold text-[#1C1E1B]">Amazon S3 Condition Proof</p>
              <p className="mt-1">
                Presigned URL uploads for machine photos and inspection certificates
                will connect directly to <code className="font-mono">image_s3_key</code>.
              </p>
            </div>
            <div className="rounded-lg bg-[#FAF9F6] p-3.5 ring-1 ring-[#EAE7DF]">
              <p className="font-semibold text-[#1C1E1B]">Amazon Bedrock Matching</p>
              <p className="mt-1">
                Automated asset-to-beneficiary skill compatibility scoring will highlight
                the highest-impact NGO requests first.
              </p>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  );
}

