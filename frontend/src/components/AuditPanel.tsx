import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useUrlSearch, useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Page } from "../lib/types";
import { Pagination } from "./Pagination";
import { State } from "./ui";

interface Log { id: string; action: string; resource_type: string; actor_id: string | null; created_at: string }

export function AuditPanel() {
  const { params, page, update } = useUrlState();
  const [search, setSearch] = useUrlSearch();
  const filters = new URLSearchParams({ page: String(page), limit: "30", search: params.get("search") ?? "" });
  const query = useQuery({ queryKey: ["audit", filters.toString()], queryFn: () => api<Page<Log>>(`/audit-logs?${filters}`), placeholderData: keepPreviousData });
  return (
    <>
      <input className="input mb-3" placeholder="Filter by action" aria-label="Filter by action" value={search} onChange={(e) => setSearch(e.target.value)} />
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No matching events."}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.items.map((log) => (
            <li key={log.id} className="grid gap-1 py-2 md:grid-cols-3">
              <span className="font-medium">{log.action}</span>
              <span className="break-all text-sm text-muted">Actor {log.actor_id ?? "unknown"}</span>
              <span className="text-sm">{new Date(log.created_at).toLocaleString()}</span>
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
    </>
  );
}
