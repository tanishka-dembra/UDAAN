export default function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-[#E6E4DD] pb-5">
      <div>
        {eyebrow && (
          <p className="text-xs font-semibold tracking-wider text-[#0F4C45] uppercase">
            {eyebrow}
          </p>
        )}
        <h1 className="mt-1 font-serif text-3xl tracking-tight text-[#181A17]">
          {title}
        </h1>
        {description && (
          <p className="mt-1.5 max-w-2xl text-sm text-[#5C615B]">{description}</p>
        )}
      </div>
      {actions && <div className="flex items-center gap-2.5">{actions}</div>}
    </div>
  );
}

