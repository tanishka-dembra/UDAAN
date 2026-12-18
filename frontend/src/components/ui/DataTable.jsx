import { EmptyState } from './EmptyState';

export default function DataTable({
  columns,
  rows,
  rowKey,
  emptyTitle = 'No matching records',
  emptyDescription,
}) {
  if (!rows || rows.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-[#EFECE6] text-xs font-semibold tracking-wide text-[#6B7069] uppercase">
            {columns.map((col) => (
              <th key={col.key} className={`py-3 pr-4 pl-2 ${col.className || ''}`}>
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#F2EFE9]">
          {rows.map((row) => (
            <tr
              key={typeof rowKey === 'function' ? rowKey(row) : row[rowKey]}
              className="transition-colors hover:bg-[#FAF9F6]"
            >
              {columns.map((col) => (
                <td
                  key={col.key}
                  className={`py-3.5 pr-4 pl-2 align-top text-[#262924] ${col.cellClassName || ''}`}
                >
                  {col.render ? col.render(row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

