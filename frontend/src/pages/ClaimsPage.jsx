import { useCallback, useEffect, useState } from 'react';
import { Check, Plus, X } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatusBadge from '../components/ui/StatusBadge';
import { ROLES } from '../config/navigation';
import { udaanApi } from '../services/api';

export default function ClaimsPage({ activeRole }) {
  const [state, setState] = useState({
    loading: true,
    error: null,
    claims: [],
    availableAssets: [],
    beneficiaries: [],
  });
  const [showClaimForm, setShowClaimForm] = useState(false);
  const [form, setForm] = useState({
    asset_id: '',
    beneficiary_id: '',
    purpose_summary: '',
  });
  const [actionError, setActionError] = useState(null);
  const [busyId, setBusyId] = useState(null);

  const loadClaimsData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [claimsRes, assetsRes, benRes] = await Promise.all([
        udaanApi.listClaims(),
        udaanApi.listAssets({ status: 'available' }),
        udaanApi.listBeneficiaries(),
      ]);
      setState({
        loading: false,
        error: null,
        claims: claimsRes.items,
        availableAssets: assetsRes.items,
        beneficiaries: benRes.items,
      });
      setForm((prev) => ({
        ...prev,
        asset_id: prev.asset_id || assetsRes.items[0]?.asset_id || '',
        beneficiary_id: prev.beneficiary_id || benRes.items[0]?.beneficiary_id || '',
      }));
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, []);

  useEffect(() => {
    loadClaimsData();
  }, [loadClaimsData]);

  const handleSubmitClaim = async (e) => {
    e.preventDefault();
    setActionError(null);
    setBusyId('new-claim');
    try {
      await udaanApi.createClaim({
        ...form,
        ngo_id: ROLES.ngo.activePersonaId,
      });
      setForm((prev) => ({ ...prev, purpose_summary: '' }));
      setShowClaimForm(false);
      await loadClaimsData();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleUpdateClaimStatus = async (claimId, nextStatus) => {
    setActionError(null);
    setBusyId(claimId);
    try {
      await udaanApi.updateClaimStatus(claimId, nextStatus);
      await loadClaimsData();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Asset Allocation Pipeline"
        title="Asset Claims & Approvals"
        description="Track NGO claims connecting available productive assets to verified beneficiaries."
        actions={
          activeRole === 'ngo' && (
            <button
              type="button"
              onClick={() => setShowClaimForm((v) => !v)}
              className="inline-flex items-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35]"
            >
              {showClaimForm ? <X className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
              {showClaimForm ? 'Close Form' : 'Submit Asset Claim'}
            </button>
          )
        }
      />

      {showClaimForm && (
        <Panel
          title="Submit NGO Asset Claim"
          subtitle="Links an available asset and beneficiary in `udaan_claims`"
          className="mb-6"
        >
          <form onSubmit={handleSubmitClaim} className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Available Asset
              </label>
              <select
                required
                value={form.asset_id}
                onChange={(e) => setForm({ ...form, asset_id: e.target.value })}
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              >
                {state.availableAssets.map((a) => (
                  <option key={a.asset_id} value={a.asset_id}>
                    {a.title} ({a.asset_id})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Beneficiary
              </label>
              <select
                required
                value={form.beneficiary_id}
                onChange={(e) => setForm({ ...form, beneficiary_id: e.target.value })}
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              >
                {state.beneficiaries.map((b) => (
                  <option key={b.beneficiary_id} value={b.beneficiary_id}>
                    {b.full_name} ({b.beneficiary_id})
                  </option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#383C36]">
                Livelihood Deployment Plan
              </label>
              <textarea
                rows={2}
                required
                minLength={5}
                value={form.purpose_summary}
                onChange={(e) =>
                  setForm({ ...form, purpose_summary: e.target.value })
                }
                placeholder="Explain how the beneficiary will generate sustainable income with this asset."
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div className="flex justify-end gap-2 sm:col-span-2">
              <button
                type="submit"
                disabled={busyId === 'new-claim'}
                className="rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35] disabled:opacity-60"
              >
                {busyId === 'new-claim' ? 'Submitting...' : 'Submit Claim'}
              </button>
            </div>
          </form>
        </Panel>
      )}

      {actionError && (
        <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-800">
          {actionError}
        </div>
      )}

      <Panel
        title="Claims Ledger"
        subtitle={`${state.claims.length} claim(s) recorded`}
      >
        {state.loading ? (
          <LoadingState label="Loading claims pipeline..." />
        ) : state.error ? (
          <ErrorState message={state.error} onRetry={loadClaimsData} />
        ) : (
          <DataTable
            rows={state.claims}
            rowKey="claim_id"
            columns={[
              {
                key: 'claim_id',
                header: 'Claim ID',
                render: (row) => (
                  <span className="font-mono text-xs font-semibold text-[#0F4C45]">
                    {row.claim_id}
                  </span>
                ),
              },
              {
                key: 'purpose_summary',
                header: 'Deployment Purpose',
                render: (row) => (
                  <div className="max-w-md">
                    <p className="text-xs leading-relaxed text-[#262924]">
                      {row.purpose_summary}
                    </p>
                    <p className="mt-1 text-[11px] text-[#6B7069]">
                      Asset {row.asset_id} · NGO {row.ngo_id} · Beneficiary{' '}
                      {row.beneficiary_id}
                    </p>
                  </div>
                ),
              },
              {
                key: 'status',
                header: 'Status',
                render: (row) => <StatusBadge status={row.status} />,
              },
              {
                key: 'actions',
                header: activeRole === 'admin' ? 'Review' : '',
                render: (row) =>
                  activeRole === 'admin' && row.status === 'pending_review' ? (
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={busyId === row.claim_id}
                        onClick={() => handleUpdateClaimStatus(row.claim_id, 'approved')}
                        className="inline-flex items-center gap-1 rounded-md bg-[#0F4C45] px-2.5 py-1 text-xs font-medium text-white hover:bg-[#0B3A35] disabled:opacity-60"
                      >
                        <Check className="h-3.5 w-3.5" />
                        Approve
                      </button>
                      <button
                        type="button"
                        disabled={busyId === row.claim_id}
                        onClick={() => handleUpdateClaimStatus(row.claim_id, 'rejected')}
                        className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-60"
                      >
                        Reject
                      </button>
                    </div>
                  ) : null,
              },
            ]}
          />
        )}
      </Panel>
    </div>
  );
}

