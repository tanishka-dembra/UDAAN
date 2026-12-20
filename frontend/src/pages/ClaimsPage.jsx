import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle, Check, PackageCheck, Plus, Truck, X } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import ConfirmDialog from '../components/ui/ConfirmDialog';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatusBadge from '../components/ui/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatLabel, udaanApi } from '../services/api';

export default function ClaimsPage() {
  const { user } = useAuth();
  const role = user?.role;
  const [searchParams] = useSearchParams();
  const preselectedAsset = searchParams.get('asset') || '';

  const [state, setState] = useState({
    loading: true,
    error: null,
    claims: [],
    availableAssets: [],
    beneficiaries: [],
  });
  const [showClaimForm, setShowClaimForm] = useState(Boolean(preselectedAsset));
  const [form, setForm] = useState({
    asset_id: preselectedAsset,
    beneficiary_id: '',
    purpose_summary: '',
  });
  const [actionError, setActionError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [pendingDecision, setPendingDecision] = useState(null);
  const [decisionBusy, setDecisionBusy] = useState(false);

  const loadClaimsData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const requests = [udaanApi.listClaims()];
      if (role === 'ngo' || role === 'admin') {
        requests.push(udaanApi.listAssets({ status: 'available' }));
        requests.push(udaanApi.listBeneficiaries());
      }
      const [claimsRes, assetsRes, benRes] = await Promise.all(requests);
      const avail = assetsRes?.items || [];
      const bens = benRes?.items || [];

      setState({
        loading: false,
        error: null,
        claims: claimsRes.items,
        availableAssets: avail,
        beneficiaries: bens,
      });
      setForm((prev) => ({
        ...prev,
        asset_id: prev.asset_id || avail[0]?.asset_id || '',
        beneficiary_id: bens.some((b) => b.beneficiary_id === prev.beneficiary_id)
          ? prev.beneficiary_id
          : bens[0]?.beneficiary_id || '',
      }));
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, [role]);

  useEffect(() => {
    loadClaimsData();
  }, [loadClaimsData]);

  const handleSubmitClaim = async (e) => {
    e.preventDefault();
    if (submitting || !form.asset_id || !form.beneficiary_id) return;
    setActionError(null);
    setSubmitting(true);
    try {
      await udaanApi.createClaim(form);
      setForm((prev) => ({ ...prev, asset_id: '', purpose_summary: '' }));
      setShowClaimForm(false);
      await loadClaimsData();
    } catch (err) {
      setActionError(err.message);
      if (err.status === 409) {
        await loadClaimsData();
      }
    } finally {
      setSubmitting(false);
    }
  };

  const executeStatusDecision = async () => {
    if (!pendingDecision || decisionBusy) return;
    setDecisionBusy(true);
    setActionError(null);
    try {
      await udaanApi.updateClaimStatus(
        pendingDecision.claim.claim_id,
        pendingDecision.nextStatus
      );
      setPendingDecision(null);
      await loadClaimsData();
    } catch (err) {
      setPendingDecision(null);
      setActionError(err.message);
      if (err.status === 409) {
        await loadClaimsData();
      }
    } finally {
      setDecisionBusy(false);
    }
  };

  const isNgoPending = role === 'ngo' && user?.status !== 'active';

  return (
    <div>
      <PageHeader
        eyebrow="Asset Allocation Pipeline"
        title={role === 'donor' ? 'Claims On My Assets' : 'Asset Claims & Approvals'}
        description={
          role === 'donor'
            ? 'Track NGO requests and field delivery milestones for equipment you contributed.'
            : 'Submit, review, and track asset claims connecting productive equipment to verified beneficiaries.'
        }
        actions={
          role === 'ngo' && !isNgoPending && (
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

      {isNgoPending && (
        <div className="mb-6 flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3.5 text-xs text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <span>
            Your NGO account is currently <strong>Pending Verification</strong>. Once an
            Admin approves your organization, you can submit claims for available assets.
          </span>
        </div>
      )}

      {actionError && (
        <div
          role="alert"
          className="mb-4 flex items-start justify-between gap-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-800"
        >
          <div className="flex items-start gap-2">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" />
            <span>{actionError}</span>
          </div>
          <button
            type="button"
            onClick={() => setActionError(null)}
            className="rounded p-0.5 text-rose-700 hover:bg-rose-100"
            aria-label="Dismiss error"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {showClaimForm && role === 'ngo' && !isNgoPending && (
        <Panel
          title="Submit NGO Asset Claim"
          subtitle="Links an available asset and one of your registered beneficiaries"
          className="mb-6"
        >
          {state.availableAssets.length === 0 || state.beneficiaries.length === 0 ? (
            <p className="text-xs text-[#6B7069]">
              You need at least one available asset and one registered beneficiary under
              your NGO to submit a claim.
            </p>
          ) : (
            <form onSubmit={handleSubmitClaim} className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-[#383C36]">
                  Available Asset
                </label>
                <select
                  required
                  disabled={submitting}
                  value={form.asset_id}
                  onChange={(e) => setForm({ ...form, asset_id: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none disabled:opacity-60"
                >
                  {form.asset_id && !state.availableAssets.some((a) => a.asset_id === form.asset_id) && (
                    <option value={form.asset_id}>{form.asset_id} (Unavailable)</option>
                  )}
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
                  disabled={submitting}
                  value={form.beneficiary_id}
                  onChange={(e) =>
                    setForm({ ...form, beneficiary_id: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none disabled:opacity-60"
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
                  disabled={submitting}
                  value={form.purpose_summary}
                  onChange={(e) =>
                    setForm({ ...form, purpose_summary: e.target.value })
                  }
                  placeholder="Explain how the beneficiary will generate sustainable income with this asset."
                  className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none disabled:opacity-60"
                />
              </div>

              <div className="flex justify-end gap-2 sm:col-span-2">
                <button
                  type="submit"
                  disabled={submitting || !form.asset_id || !form.beneficiary_id}
                  className="rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35] disabled:opacity-60"
                >
                  {submitting ? 'Submitting...' : 'Submit Claim'}
                </button>
              </div>
            </form>
          )}
        </Panel>
      )}

      <Panel
        title="Claims Ledger"
        subtitle={`${state.claims.length} claim(s) visible to your account`}
      >
        {state.loading ? (
          <LoadingState label="Loading claims pipeline..." />
        ) : state.error ? (
          <ErrorState message={state.error} onRetry={loadClaimsData} />
        ) : (
          <DataTable
            rows={state.claims}
            rowKey="claim_id"
            emptyTitle="No claims found"
            emptyDescription="Submitted asset claims will appear here."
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
                header: role === 'donor' ? '' : 'Lifecycle Actions',
                render: (row) => {
                  if (role === 'admin') {
                    return (
                      <div className="flex flex-wrap items-center gap-1.5">
                        {row.status === 'pending_review' && (
                          <>
                            <button
                              type="button"
                              onClick={() =>
                                setPendingDecision({ claim: row, nextStatus: 'approved' })
                              }
                              className="inline-flex items-center gap-1 rounded-md bg-[#0F4C45] px-2.5 py-1 text-xs font-medium text-white hover:bg-[#0B3A35]"
                            >
                              <Check className="h-3.5 w-3.5" />
                              Approve
                            </button>
                            <button
                              type="button"
                              onClick={() =>
                                setPendingDecision({ claim: row, nextStatus: 'rejected' })
                              }
                              className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                            >
                              Reject
                            </button>
                          </>
                        )}
                        {row.status === 'approved' && (
                          <button
                            type="button"
                            onClick={() =>
                              setPendingDecision({ claim: row, nextStatus: 'in_transit' })
                            }
                            className="inline-flex items-center gap-1 rounded-md border border-[#DAD7CE] px-2.5 py-1 text-xs font-medium text-[#2A2D28] hover:bg-[#FAF9F6]"
                          >
                            <Truck className="h-3.5 w-3.5" />
                            Mark In Transit
                          </button>
                        )}
                        {(row.status === 'approved' || row.status === 'in_transit') && (
                          <button
                            type="button"
                            onClick={() =>
                              setPendingDecision({ claim: row, nextStatus: 'delivered' })
                            }
                            className="inline-flex items-center gap-1 rounded-md bg-teal-800 px-2.5 py-1 text-xs font-medium text-white hover:bg-teal-900"
                          >
                            <PackageCheck className="h-3.5 w-3.5" />
                            Mark Delivered
                          </button>
                        )}
                      </div>
                    );
                  }

                  if (
                    role === 'ngo' &&
                    (row.status === 'approved' || row.status === 'in_transit')
                  ) {
                    return (
                      <button
                        type="button"
                        onClick={() =>
                          setPendingDecision({ claim: row, nextStatus: 'delivered' })
                        }
                        className="inline-flex items-center gap-1 rounded-md bg-[#0F4C45] px-2.5 py-1 text-xs font-medium text-white hover:bg-[#0B3A35]"
                      >
                        <PackageCheck className="h-3.5 w-3.5" />
                        Confirm Delivery
                      </button>
                    );
                  }

                  return null;
                },
              },
            ]}
          />
        )}
      </Panel>

      <ConfirmDialog
        open={Boolean(pendingDecision)}
        title={`Update Claim ${pendingDecision?.claim?.claim_id}`}
        message={`Set status to "${formatLabel(
          pendingDecision?.nextStatus
        )}"? This also synchronizes the linked asset lifecycle status.`}
        confirmLabel={`Confirm ${formatLabel(pendingDecision?.nextStatus)}`}
        tone={pendingDecision?.nextStatus === 'rejected' ? 'danger' : 'primary'}
        busy={decisionBusy}
        onConfirm={executeStatusDecision}
        onCancel={() => setPendingDecision(null)}
      />
    </div>
  );
}


