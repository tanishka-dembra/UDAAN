import { useCallback, useEffect, useState } from 'react';
import { Filter, Plus, X } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatusBadge from '../components/ui/StatusBadge';
import { ROLES } from '../config/navigation';
import { formatInr, formatLabel, udaanApi } from '../services/api';

const CATEGORIES = [
  'tailoring',
  'agriculture',
  'dairy',
  'food_processing',
  'digital_tools',
  'artisan_tools',
];

const INITIAL_FORM = {
  title: '',
  category: 'tailoring',
  condition: 'good',
  quantity: 1,
  estimated_value_inr: 25000,
  location: '',
  description: '',
};

export default function AssetsPage({ activeRole }) {
  const [state, setState] = useState({ loading: true, error: null, items: [] });
  const [categoryFilter, setCategoryFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitError, setSubmitError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const loadAssets = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const res = await udaanApi.listAssets({
        category: categoryFilter,
        status: statusFilter,
      });
      setState({ loading: false, error: null, items: res.items });
    } catch (err) {
      setState({ loading: false, error: err.message, items: [] });
    }
  }, [categoryFilter, statusFilter]);

  useEffect(() => {
    loadAssets();
  }, [loadAssets]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError(null);
    try {
      await udaanApi.createAsset({
        ...form,
        donor_id: ROLES.donor.activePersonaId,
        quantity: Number(form.quantity),
        estimated_value_inr: Number(form.estimated_value_inr),
      });
      setForm(INITIAL_FORM);
      setShowCreateForm(false);
      await loadAssets();
    } catch (err) {
      setSubmitError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Productive Asset Inventory"
        title="UDAAN Asset Bank"
        description="Browse unused productive equipment contributed by donors and enterprises. S3 photo uploads will attach here in Stage 2."
        actions={
          (activeRole === 'donor' || activeRole === 'admin') && (
            <button
              type="button"
              onClick={() => setShowCreateForm((v) => !v)}
              className="inline-flex items-center gap-2 rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35]"
            >
              {showCreateForm ? <X className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
              {showCreateForm ? 'Close Form' : 'List Productive Asset'}
            </button>
          )
        }
      />

      {showCreateForm && (
        <Panel
          title="Register Productive Asset"
          subtitle="Creates a new record in `udaan_assets` via FastAPI POST /api/v1/assets"
          className="mb-6"
        >
          <form onSubmit={handleCreate} className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#383C36]">
                Asset Title
              </label>
              <input
                required
                minLength={3}
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g., Commercial Overlock Sewing Machine"
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">Category</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {formatLabel(cat)}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">Condition</label>
              <select
                value={form.condition}
                onChange={(e) => setForm({ ...form, condition: e.target.value })}
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] bg-white px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              >
                <option value="new">New</option>
                <option value="good">Good</option>
                <option value="refurbished">Refurbished</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">Quantity</label>
              <input
                type="number"
                min={1}
                required
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#383C36]">
                Estimated Value (INR)
              </label>
              <input
                type="number"
                min={0}
                required
                value={form.estimated_value_inr}
                onChange={(e) =>
                  setForm({ ...form, estimated_value_inr: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#383C36]">
                Pickup City / Location
              </label>
              <input
                required
                minLength={2}
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                placeholder="e.g., Nashik, Maharashtra"
                className="mt-1 w-full rounded-lg border border-[#D8D5CC] px-3 py-2 text-sm focus:border-[#0F4C45] focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#383C36]">
                Operational Notes &amp; Livelihood Suitability
              </label>
              <textarea
                rows={2}
                required
                minLength={5}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Describe machine specs, power needs, and ideal beneficiary use case."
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
                type="button"
                onClick={() => setShowCreateForm(false)}
                className="rounded-lg border border-[#DAD7CE] px-4 py-2 text-sm font-medium text-[#383C36] hover:bg-[#FAF9F6]"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-[#0F4C45] px-4 py-2 text-sm font-medium text-white hover:bg-[#0B3A35] disabled:opacity-60"
              >
                {submitting ? 'Saving...' : 'Save Asset'}
              </button>
            </div>
          </form>
        </Panel>
      )}

      <Panel
        title="Asset Directory"
        subtitle={`${state.items.length} asset batch(es) shown`}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Filter className="h-3.5 w-3.5 text-[#6B7069]" />
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-lg border border-[#DAD7CE] bg-white px-2.5 py-1.5 text-xs text-[#2A2D28]"
            >
              <option value="">All Categories</option>
              {CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {formatLabel(cat)}
                </option>
              ))}
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-[#DAD7CE] bg-white px-2.5 py-1.5 text-xs text-[#2A2D28]"
            >
              <option value="">All Statuses</option>
              <option value="available">Available</option>
              <option value="claimed">Claimed</option>
              <option value="deployed">Deployed</option>
            </select>
          </div>
        }
      >
        {state.loading ? (
          <LoadingState label="Loading asset directory..." />
        ) : state.error ? (
          <ErrorState message={state.error} onRetry={loadAssets} />
        ) : (
          <DataTable
            rows={state.items}
            rowKey="asset_id"
            emptyTitle="No assets match the selected filters"
            emptyDescription="Clear filters or register a new productive asset."
            columns={[
              {
                key: 'title',
                header: 'Asset & Notes',
                render: (row) => (
                  <div className="max-w-md">
                    <p className="font-medium text-[#1C1E1B]">{row.title}</p>
                    <p className="mt-0.5 text-xs text-[#6B7069]">{row.description}</p>
                  </div>
                ),
              },
              {
                key: 'category',
                header: 'Category',
                render: (row) => (
                  <span className="text-xs font-medium text-[#4E534C]">
                    {formatLabel(row.category)}
                  </span>
                ),
              },
              {
                key: 'location',
                header: 'Location',
                render: (row) => <span className="text-xs">{row.location}</span>,
              },
              {
                key: 'quantity',
                header: 'Qty / Value',
                render: (row) => (
                  <div className="text-xs tabular-nums">
                    <p className="font-semibold text-[#1C1E1B]">
                      {formatInr(row.estimated_value_inr)}
                    </p>
                    <p className="text-[#6B7069]">
                      {row.quantity} unit(s) · {formatLabel(row.condition)}
                    </p>
                  </div>
                ),
              },
              {
                key: 'status',
                header: 'Status',
                render: (row) => <StatusBadge status={row.status} />,
              },
            ]}
          />
        )}
      </Panel>
    </div>
  );
}

