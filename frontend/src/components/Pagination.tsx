import type { Page } from "../lib/types";

export function Pagination({ meta, onPage }: { meta?: Page<unknown>["pagination"]; onPage: (page: number) => void }) {
  if (!meta) return null;
  const last = meta.total_pages || 1;
  return (
    <nav aria-label="Pagination" className="mt-4 flex items-center justify-between gap-2">
      <button className="btn-plain" disabled={!meta.has_previous} onClick={() => onPage(Math.min(meta.page - 1, last))}>Previous</button>
      <span className="text-sm text-muted">Page {meta.page} of {last}, {meta.total_items} total</span>
      <button className="btn-plain" disabled={!meta.has_next} onClick={() => onPage(meta.page + 1)}>Next</button>
    </nav>
  );
}
