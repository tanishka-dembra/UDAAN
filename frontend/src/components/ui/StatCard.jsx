export default function StatCard({
  label,
  value,
  hint,
  icon: Icon,
  accent = 'teal',
}) {
  const accentMap = {
    teal: 'bg-[#0F4C45]/8 text-[#0F4C45]',
    terracotta: 'bg-[#C26D3A]/10 text-[#A55526]',
    slate: 'bg-stone-100 text-stone-700',
    emerald: 'bg-emerald-50 text-emerald-700',
  };

  return (
    <div className="rounded-xl border border-[#E6E4DD] bg-white p-5 transition-colors hover:border-[#D4D1C7]">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium tracking-wide text-[#5C615B] uppercase">
            {label}
          </p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-[#1C1E1B] tabular-nums">
            {value}
          </p>
        </div>
        {Icon && (
          <div
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
              accentMap[accent] || accentMap.teal
            }`}
          >
            <Icon className="h-4.5 w-4.5" strokeWidth={1.8} />
          </div>
        )}
      </div>
      {hint && <p className="mt-2.5 text-xs text-[#6B7069]">{hint}</p>}
    </div>
  );
}

