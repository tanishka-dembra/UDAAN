import { formatLabel } from '../../services/api';

const STATUS_STYLES = {
  available: 'bg-emerald-50 text-emerald-800 ring-emerald-200/80',
  reserved: 'bg-indigo-50 text-indigo-800 ring-indigo-200/80',
  active: 'bg-emerald-50 text-emerald-800 ring-emerald-200/80',
  verified: 'bg-emerald-50 text-emerald-800 ring-emerald-200/80',
  approved: 'bg-emerald-50 text-emerald-800 ring-emerald-200/80',
  delivered: 'bg-teal-50 text-teal-800 ring-teal-200/80',
  deployed: 'bg-teal-50 text-teal-800 ring-teal-200/80',
  graduated: 'bg-teal-50 text-teal-900 ring-teal-300/80',
  on_track: 'bg-emerald-50 text-emerald-800 ring-emerald-200/80',
  claimed: 'bg-amber-50 text-amber-800 ring-amber-200/80',
  matched: 'bg-amber-50 text-amber-800 ring-amber-200/80',
  pending_review: 'bg-amber-50 text-amber-800 ring-amber-200/80',
  pending_verification: 'bg-amber-50 text-amber-800 ring-amber-200/80',
  in_transit: 'bg-sky-50 text-sky-800 ring-sky-200/80',
  training: 'bg-sky-50 text-sky-800 ring-sky-200/80',
  maintenance: 'bg-stone-100 text-stone-700 ring-stone-200',
  needs_support: 'bg-orange-50 text-orange-800 ring-orange-200/80',
  rejected: 'bg-rose-50 text-rose-800 ring-rose-200/80',
  suspended: 'bg-rose-50 text-rose-800 ring-rose-200/80',
};

export default function StatusBadge({ status }) {
  const tone =
    STATUS_STYLES[status] || 'bg-stone-100 text-stone-700 ring-stone-200';

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${tone}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current opacity-75" />
      {formatLabel(status)}
    </span>
  );
}

