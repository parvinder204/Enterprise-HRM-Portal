import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Pagination } from "../components/Pagination";
import { ProjectForm } from "../components/ProjectForm";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useUrlSearch, useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Page, Project } from "../lib/types";

export default function Projects() {
  const { data: me } = useMe();
  const { params, page, update } = useUrlState();
  const [search, setSearch] = useUrlSearch();
  const filters = new URLSearchParams({ page: String(page), limit: "20" });
  ["search", "status"].forEach((k) => params.get(k) && filters.set(k, params.get(k)!));
  const query = useQuery({ queryKey: ["projects", filters.toString()], queryFn: () => api<Page<Project>>(`/projects?${filters}`), placeholderData: keepPreviousData });
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Projects</h1>
      {me?.permission_names.includes("projects:write") && <ProjectForm />}
      <div className="mb-4 grid gap-2 sm:grid-cols-2">
        <input className="input" aria-label="Search projects" placeholder="Search projects" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input" aria-label="Status" value={params.get("status") ?? ""} onChange={(e) => update("status", e.target.value)}>
          <option value="">All statuses</option>
          {["planning", "not_started", "in_progress", "on_hold", "completed", "cancelled"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
        </select>
      </div>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No projects match."}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.items.map((p) => (
            <li key={p.id}>
              <Link to={`/projects/${p.id}`} className="grid gap-1 py-3 md:grid-cols-4">
                <span className="break-words font-medium md:col-span-2">{p.name}</span>
                <span className="capitalize">{p.status.replace("_", " ")}</span>
                <span className="text-muted">Due {p.end_date}</span>
              </Link>
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(n) => update("page", String(n))} />
    </>
  );
}
