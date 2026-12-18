export default function Panel({ title, subtitle, action, children, className = '' }) {
  return (
    <section
      className={`rounded-xl border border-[#E6E4DD] bg-white ${className}`}
    >
      {(title || action) && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#EFECE6] px-5 py-4">
          <div>
            {title && (
              <h2 className="text-base font-semibold text-[#1C1E1B]">{title}</h2>
            )}
            {subtitle && (
              <p className="mt-0.5 text-xs text-[#6B7069]">{subtitle}</p>
            )}
          </div>
          {action && <div className="flex items-center gap-2">{action}</div>}
        </div>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

