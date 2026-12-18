import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Image as ImageIcon, IndianRupee, PackageCheck, Sparkles, Truck } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { formatInr, formatLabel, resolveMediaUrl, udaanApi } from '../services/api';

export default function DonorDashboard() {
  const [state, setState] = useState({
    loading: true,
    error: null,
    summary: null,
    assets: [],
    claims: [],
  });

  const loadDonorData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [summaryRes, assetsRes, claimsRes] = await Promise.all([
        udaanApi.getDashboardSummary(),
        udaanApi.listAssets({ mine: true }),
        udaanApi.listClaims(),
      ]);
      setState({
        loading: false,
        error: null,
        summary: summaryRes,
        assets: assetsRes.items,
        claims: claimsRes.items,
      });
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, []);

  useEffect(() => {
    loadDonorData();
  }, [loadDonorData]);

  if (state.loading) return <LoadingState label="Loading donor workspace..." />;
  if (state.error) return <ErrorState message={state.error} onRetry={loadDonorData} />;

  const metrics = state.summary?.metrics || {};

  return (
    <div>
      <PageHeader
        eyebrow="Donor Workspace"
        title="Turn Idle Equipment Into Livelihoods"
        description="Track productive machinery you have contributed to UDAAN, upload equipment photos to S3, and monitor claims from verified NGOs."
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
          value={metrics.total_assets || 0}
          hint={`${metrics.available_assets || 0} currently available for claims`}
          icon={PackageCheck}
          accent="teal"
        />
        <StatCard
          label="Estimated Asset Value"
          value={formatInr(metrics.total_asset_value_inr)}
          hint="Productive capital unlocked for communities"
          icon={IndianRupee}
          accent="terracotta"
        />
        <StatCard
          label="Claims On My Assets"
          value={metrics.total_claims || 0}
          hint={`${metrics.deployed_assets || 0} batch(es) deployed in field`}
          icon={Truck}
          accent="slate"
        />
        <StatCard
          label="Livelihoods Supported"
          value={metrics.total_jobs_supported || 0}
          hint="Recorded from deployed asset impact logs"
          icon={Sparkles}
          accent="emerald"
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Panel
          title="My Contributed Assets"
          subtitle="Equipment visibility across available, reserved, claimed, and deployed stages"
          className="lg:col-span-2"
          action={
            <Link to="/assets" className="text-xs font-semibold text-[#0F4C45] hover:underline">
              Manage &amp; Upload Photos
            </Link>
          }
        >
          <DataTable
            rows={state.assets}
            rowKey="asset_id"
            emptyTitle="No assets listed yet"
            emptyDescription="Click 'List Productive Asset' to contribute equipment and upload photos."
            columns={[
              {
                key: 'title',
                header: 'Asset',
                render: (row) => (
                  <div className="flex items-center gap-3">
                    {row.image_url ? (
                      <img
                        src={resolveMediaUrl(row.image_url)}
                        alt={row.title}
                        className="h-10 w-10 shrink-0 rounded-lg border border-[#E6E4DD] object-cover"
                      />
                    ) : (
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-dashed border-[#D8D5CC] bg-[#FAF9F6] text-[#8E938B]">
                        <ImageIcon className="h-4 w-4" />
                      </div>
                    )}
                    <div>
                      <p className="font-medium text-[#1C1E1B]">{row.title}</p>
                      <p className="text-xs text-[#6B7069]">
                        {formatLabel(row.category)} · Qty {row.quantity} · {row.location}
                      </p>
                    </div>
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
          title="Recent Claims Against My Assets"
          subtitle="NGOs requesting your equipment"
          action={
            <Link to="/claims" className="text-xs font-semibold text-[#0F4C45] hover:underline">
              View All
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
                  Asset {claim.asset_id} · NGO {claim.ngo_id}
                </p>
              </div>
            ))}
            {state.claims.length === 0 && (
              <p className="text-xs text-[#6B7069]">
                No NGO claims have been submitted for your assets yet.
              </p>
            )}
          </div>
        </Panel>
      </div>
    </div>
  );
}
