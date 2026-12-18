import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Filter, Image as ImageIcon, Plus, Upload, X } from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import ConfirmDialog from '../components/ui/ConfirmDialog';
import DataTable from '../components/ui/DataTable';
import { ErrorState, LoadingState } from '../components/ui/EmptyState';
import Panel from '../components/ui/Panel';
import StatusBadge from '../components/ui/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatInr, formatLabel, resolveMediaUrl, udaanApi } from '../services/api';

const CATEGORIES = [
  'winter_blankets',
  'warm_clothing',
  'winter_heating',
  'tailoring',
  'agriculture',
  'dairy',
  'food_processing',
  'digital_tools',
  'artisan_tools',
];

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_BYTES = 5 * 1024 * 1024;

const INITIAL_FORM = {
  title: '',
  category: 'tailoring',
  condition: 'good',
  quantity: 1,
  estimated_value_inr: 25000,
  location: '',
  description: '',
};

function AssetThumbnail({ asset }) {
  const [broken, setBroken] = useState(false);
  const src = resolveMediaUrl(asset.image_url);

  if (!src || broken) {
    return (
      <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg border border-dashed border-[#D8D5CC] bg-[#FAF9F6] text-[#8E938B]">
        <ImageIcon className="h-4.5 w-4.5" />
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={asset.title}
      onError={() => setBroken(true)}
      className="h-12 w-12 shrink-0 rounded-lg border border-[#E6E4DD] object-cover"
    />
  );
}

export default function AssetsPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const role = user?.role;

  const [state, setState] = useState({ loading: true, error: null, items: [] });
  const [categoryFilter, setCategoryFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [mineOnly, setMineOnly] = useState(false);

  const [showCreateForm, setShowCreateForm] = useState(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [submitError, setSubmitError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  // Existing-asset photo upload modal state
  const [uploadTarget, setUploadTarget] = useState(null);
  const [modalFile, setModalFile] = useState(null);
  const [modalPreview, setModalPreview] = useState(null);
  const [modalError, setModalError] = useState(null);
  const [modalUploading, setModalUploading] = useState(false);

  // Status update confirmation
  const [statusConfirm, setStatusConfirm] = useState(null);
  const [statusBusy, setStatusBusy] = useState(false);
  const [actionError, setActionError] = useState(null);

  const loadAssets = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const res = await udaanApi.listAssets({
        category: categoryFilter,
        status: statusFilter,
        mine: mineOnly,
      });
      setState({ loading: false, error: null, items: res.items });
    } catch (err) {
      setState({ loading: false, error: err.message, items: [] });
    }
  }, [categoryFilter, statusFilter, mineOnly]);

  useEffect(() => {
    loadAssets();
  }, [loadAssets]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      if (modalPreview) URL.revokeObjectURL(modalPreview);
    };
  }, [previewUrl, modalPreview]);

  const validateImageFile = (file) => {
    if (!file) return null;
    if (!ALLOWED_TYPES.includes(file.type)) {
      return 'Only JPEG, PNG, and WebP images are supported.';
    }
    if (file.size > MAX_BYTES || file.size <= 0) {
      return 'Image must be between 1 byte and 5 MB.';
    }
    return null;
  };

  const uploadImageForAsset = async (assetId, file) => {
    const presigned = await udaanApi.presignAssetImage(assetId, {
      filename: file.name,
      content_type: file.type,
      file_size_bytes: file.size,
    });
    await udaanApi.uploadFileToPresignedUrl(presigned.upload_url, file);
    await udaanApi.confirmAssetImage(assetId, presigned.object_key);
  };

  const handleFileSelection = (e, isModal = false) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const validationErr = validateImageFile(file);
    if (validationErr) {
      if (isModal) {
        setModalError(validationErr);
        setModalFile(null);
      } else {
        setSubmitError(validationErr);
        setSelectedFile(null);
      }
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    if (isModal) {
      if (modalPreview) URL.revokeObjectURL(modalPreview);
      setModalError(null);
      setModalFile(file);
      setModalPreview(objectUrl);
    } else {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setSubmitError(null);
      setSelectedFile(file);
      setPreviewUrl(objectUrl);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await udaanApi.createAsset({
        ...form,
        quantity: Number(form.quantity),
        estimated_value_inr: Number(form.estimated_value_inr),
      });

      if (selectedFile) {
        try {
          await uploadImageForAsset(created.asset_id, selectedFile);
        } catch (uploadErr) {
          setSubmitError(
            `Asset saved (${created.asset_id}), but image upload failed: ${uploadErr.message}`
          );
          await loadAssets();
          setSubmitting(false);
          return;
        }
      }

      setForm(INITIAL_FORM);
      setSelectedFile(null);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      setShowCreateForm(false);
      await loadAssets();
    } catch (err) {
      setSubmitError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleExistingUpload = async (e) => {
    e.preventDefault();
    if (!uploadTarget || !modalFile) return;
    setModalUploading(true);
    setModalError(null);
    try {
      await uploadImageForAsset(uploadTarget.asset_id, modalFile);
      setUploadTarget(null);
      setModalFile(null);
      if (modalPreview) URL.revokeObjectURL(modalPreview);
      setModalPreview(null);
      await loadAssets();
    } catch (err) {
      setModalError(err.message);
    } finally {
      setModalUploading(false);
    }
  };

  const executeStatusChange = async () => {
    if (!statusConfirm) return;
    setStatusBusy(true);
    setActionError(null);
    try {
      await udaanApi.updateAssetStatus(
        statusConfirm.asset.asset_id,
        statusConfirm.nextStatus
      );
      setStatusConfirm(null);
      await loadAssets();
    } catch (err) {
      setStatusConfirm(null);
      setActionError(err.message);
      if (err.status === 409) {
        await loadAssets();
      }
    } finally {
      setStatusBusy(false);
    }
  };

  const canManageRow = (row) =>
    role === 'admin' || (role === 'donor' && row.donor_id === user?.user_id);

  return (
    <div>
      <PageHeader
        eyebrow="Productive Asset Inventory"
        title="UDAAN Asset Bank"
        description="Browse unused productive equipment contributed by donors. Equipment photos are stored securely in Amazon S3 via pre-signed URLs."
        actions={
          (role === 'donor' || role === 'admin') && (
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
          title="Register Productive Asset & Upload Photo"
          subtitle="Creates the asset record in DynamoDB and uploads the equipment image via pre-signed URL"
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

            {/* S3 Image Upload with Preview */}
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#383C36]">
                Asset Photo (JPEG, PNG, or WebP · Max 5 MB)
              </label>
              <div className="mt-1.5 flex flex-wrap items-center gap-4 rounded-xl border border-dashed border-[#D2CFC5] bg-[#FAF9F6] p-4">
                {previewUrl ? (
                  <img
                    src={previewUrl}
                    alt="Selected preview"
                    className="h-20 w-20 rounded-lg border border-[#E6E4DD] object-cover"
                  />
                ) : (
                  <div className="flex h-20 w-20 items-center justify-center rounded-lg border border-[#E6E4DD] bg-white text-[#8E938B]">
                    <ImageIcon className="h-6 w-6" />
                  </div>
                )}
                <div className="flex-1">
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={(e) => handleFileSelection(e, false)}
                    className="block w-full text-xs text-[#4E534C] file:mr-3 file:rounded-lg file:border-0 file:bg-[#0F4C45] file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white hover:file:bg-[#0B3A35]"
                  />
                  <p className="mt-1.5 text-[11px] text-[#6B7069]">
                    Uploaded securely via pre-signed URL; only the S3 object key is saved in
                    DynamoDB.
                  </p>
                </div>
              </div>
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
                {submitting ? 'Saving & Uploading...' : 'Save Asset'}
              </button>
            </div>
          </form>
        </Panel>
      )}

      {actionError && (
        <div className="mb-4 flex items-center justify-between gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-800">
          <span>{actionError}</span>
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

      <Panel
        title="Asset Directory"
        subtitle={`${state.items.length} asset batch(es) shown`}
        action={
          <div className="flex flex-wrap items-center gap-2">
            {role === 'donor' && (
              <button
                type="button"
                onClick={() => setMineOnly((v) => !v)}
                className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors ${
                  mineOnly
                    ? 'border-[#0F4C45] bg-[#0F4C45] text-white'
                    : 'border-[#DAD7CE] bg-white text-[#2A2D28]'
                }`}
              >
                My Assets Only
              </button>
            )}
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
              <option value="reserved">Reserved</option>
              <option value="claimed">Claimed</option>
              <option value="deployed">Deployed</option>
              <option value="maintenance">Maintenance</option>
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
                  <div className="flex max-w-md items-start gap-3">
                    <AssetThumbnail asset={row} />
                    <div>
                      <p className="font-medium text-[#1C1E1B]">{row.title}</p>
                      <p className="mt-0.5 text-xs text-[#6B7069]">{row.description}</p>
                    </div>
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
              {
                key: 'actions',
                header: 'Actions',
                render: (row) => (
                  <div className="flex flex-wrap items-center gap-1.5">
                    {canManageRow(row) && (
                      <>
                        <button
                          type="button"
                          onClick={() => {
                            setUploadTarget(row);
                            setModalFile(null);
                            setModalPreview(null);
                            setModalError(null);
                          }}
                          className="inline-flex items-center gap-1 rounded-md border border-[#DAD7CE] bg-white px-2.5 py-1 text-xs font-medium text-[#2A2D28] hover:bg-[#FAF9F6]"
                        >
                          <Upload className="h-3 w-3" />
                          {row.image_s3_key ? 'Replace Photo' : 'Add Photo'}
                        </button>
                        {(row.status === 'available' || row.status === 'maintenance') && (
                          <button
                            type="button"
                            onClick={() =>
                              setStatusConfirm({
                                asset: row,
                                nextStatus:
                                  row.status === 'available' ? 'maintenance' : 'available',
                              })
                            }
                            className="rounded-md border border-[#DAD7CE] px-2.5 py-1 text-xs font-medium text-[#4E534C] hover:bg-[#FAF9F6]"
                          >
                            {row.status === 'available' ? 'Maintenance' : 'Mark Available'}
                          </button>
                        )}
                      </>
                    )}
                    {role === 'ngo' && row.status === 'available' && (
                      <button
                        type="button"
                        onClick={() => navigate(`/claims?asset=${row.asset_id}`)}
                        className="rounded-md bg-[#0F4C45] px-2.5 py-1 text-xs font-medium text-white hover:bg-[#0B3A35]"
                      >
                        Claim Asset
                      </button>
                    )}
                  </div>
                ),
              },
            ]}
          />
        )}
      </Panel>

      {/* Upload Photo Modal for existing assets */}
      {uploadTarget && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md rounded-xl border border-[#E6E4DD] bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-base font-semibold text-[#1C1E1B]">
                  Upload Asset Photo
                </h3>
                <p className="mt-0.5 text-xs text-[#6B7069]">{uploadTarget.title}</p>
              </div>
              <button
                type="button"
                onClick={() => setUploadTarget(null)}
                className="rounded p-1 text-[#6B7069] hover:bg-stone-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleExistingUpload} className="mt-4 space-y-4">
              {modalPreview && (
                <img
                  src={modalPreview}
                  alt="Upload preview"
                  className="h-44 w-full rounded-lg border border-[#E6E4DD] object-cover"
                />
              )}
              <input
                type="file"
                required
                accept="image/jpeg,image/png,image/webp"
                onChange={(e) => handleFileSelection(e, true)}
                className="block w-full text-xs text-[#4E534C] file:mr-3 file:rounded-lg file:border-0 file:bg-[#0F4C45] file:px-3 py-1.5 file:text-xs file:font-medium file:text-white"
              />
              {modalError && (
                <p className="text-xs font-medium text-rose-700">{modalError}</p>
              )}
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setUploadTarget(null)}
                  className="rounded-lg border border-[#DAD7CE] px-3.5 py-1.5 text-xs font-medium text-[#383C36]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!modalFile || modalUploading}
                  className="rounded-lg bg-[#0F4C45] px-4 py-1.5 text-xs font-semibold text-white disabled:opacity-60"
                >
                  {modalUploading ? 'Uploading to S3...' : 'Upload Image'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(statusConfirm)}
        title="Update Asset Availability"
        message={`Change "${statusConfirm?.asset?.title}" status to "${formatLabel(
          statusConfirm?.nextStatus
        )}"?`}
        confirmLabel="Update Status"
        busy={statusBusy}
        onConfirm={executeStatusChange}
        onCancel={() => setStatusConfirm(null)}
      />
    </div>
  );
}
