import { AlertCircle, Inbox, RefreshCw } from 'lucide-react';

export function LoadingState({ label = 'Loading UDAAN data...' }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-[#DAD7CE] bg-white/70 px-6 py-14 text-center">
      <div className="h-6 w-6 animate-spin rounded-full border-2 border-[#0F4C45] border-t-transparent" />
      <p className="mt-3 text-sm font-medium text-[#4A4F48]">{label}</p>
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-rose-200 bg-rose-50/60 px-6 py-10 text-center">
      <AlertCircle className="h-6 w-6 text-rose-600" />
      <p className="mt-2.5 text-sm font-semibold text-rose-950">
        Could not load data
      </p>
      <p className="mt-1 max-w-md text-xs text-rose-800">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-white px-3.5 py-1.5 text-xs font-medium text-rose-900 ring-1 ring-rose-200 hover:bg-rose-50"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Retry request
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title = 'No records yet', description }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-[#DAD7CE] bg-[#FAF9F6] px-6 py-12 text-center">
      <Inbox className="h-6 w-6 text-[#7B8078]" />
      <p className="mt-2.5 text-sm font-medium text-[#2A2D28]">{title}</p>
      {description && (
        <p className="mt-1 max-w-sm text-xs text-[#6B7069]">{description}</p>
      )}
    </div>
  );
}

