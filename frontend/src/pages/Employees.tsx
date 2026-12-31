import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { State } from "../components/ui";
import { useUrlSearch, useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Employee, Named, Page } from "../lib/types";

export default function Employees() {
  const { params, page, update } = useUrlState();
  const [search, setSearch] = useUrlSearch();
  const filters = new URLSearchParams({ page: String(page), limit: "20" });
  ["search", "department", "status", "sort_by", "sort_order"].forEach((k) => {
    const value = params.get(k);
    if (value) filters.set(k, value);
  });
  if (params.get("sort_by") === "name" && !params.get("sort_order")) filters.set("sort_order", "asc");
  const query = useQuery({
    queryKey: ["employees", filters.toString()],
    queryFn: () => api<Page<Employee>>(`/employees?${filters}`),
    placeholderData: keepPreviousData,
  });
  const departments = useQuery({ queryKey: ["departments"], queryFn: () => api<Page<Named>>("/departments?limit=100&sort_by=name&sort_order=asc") });
  const department = (id: string | null) => departments.data?.items.find((d) => d.id === id)?.name ?? "Unassigned";
  const meta = query.data?.pagination;

  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Employees</h1>
      <div className="mb-4 grid gap-2 sm:grid-cols-4">
        <input className="input" aria-label="Search employees" placeholder="Search name, email or ID" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input" aria-label="Department" value={params.get("department") ?? ""} onChange={(e) => update("department", e.target.value)}>
          <option value="">All departments</option>
          {departments.data?.items.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </select>
        <select className="input" aria-label="Status" value={params.get("status") ?? ""} onChange={(e) => update("status", e.target.value)}>
          <option value="">All statuses</option>
          {["active", "probation", "notice"].map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <select className="input" aria-label="Sort by" value={params.get("sort_by") ?? "created_at"} onChange={(e) => update("sort_by", e.target.value)}>
          <option value="created_at">Recently added</option>
          <option value="name">Name, A to Z</option>
          <option value="joining_date">Latest joiners</option>
        </select>
      </div>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No employees match these filters."}>
        <ul className="overflow-hidden rounded-lg border border-border bg-card">
          <li className="hidden grid-cols-4 gap-4 border-b border-border bg-accent px-4 py-2 font-medium md:grid">
            <span>Name</span><span>Employee ID</span><span>Department</span><span>Status</span>
          </li>
          {query.data?.items.map((e) => (
            <li key={e.id} className="border-b border-border last:border-0">
              <Link to={`/employees/${e.id}`} className="grid gap-1 px-4 py-3 hover:bg-accent/40 md:grid-cols-4 md:gap-4">
                <span className="break-words font-medium">{e.full_name}</span>
                <span className="text-muted">{e.employee_code}</span>
                <span>{department(e.department_id)}</span>
                <span className="w-fit rounded bg-accent px-2 text-sm capitalize">{e.status}</span>
              </Link>
            </li>
          ))}
        </ul>
      </State>
      {meta && (
        <nav aria-label="Pagination" className="mt-4 flex items-center justify-between gap-2">
          <button className="btn-plain" disabled={!meta.has_previous} onClick={() => update("page", String(Math.min(page - 1, meta.total_pages || 1)))}>Previous</button>
          <span className="text-sm text-muted">Page {meta.page} of {meta.total_pages || 1}, {meta.total_items} total</span>
          <button className="btn-plain" disabled={!meta.has_next} onClick={() => update("page", String(page + 1))}>Next</button>
        </nav>
      )}
    </>
  );
}
