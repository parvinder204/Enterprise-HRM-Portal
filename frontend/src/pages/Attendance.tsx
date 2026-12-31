import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Correction } from "../components/Correction";
import { Pagination } from "../components/Pagination";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Attendance, Employee, Page } from "../lib/types";

const time = (value: string | null) => (value ? new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "Open");
const hours = (minutes: number) => `${Math.floor(minutes / 60)}h ${minutes % 60}m`;

function Clock() {
  const me = useQuery({ queryKey: ["profile"], queryFn: () => api<Employee>("/employees/me"), retry: false });
  const latest = useQuery({
    queryKey: ["attendance", "latest", me.data?.id],
    queryFn: () => api<Page<Attendance>>(`/attendance?employee_id=${me.data!.id}&sort_by=work_date&limit=1`),
    enabled: !!me.data,
  });
  const action = useAction(["attendance"]);
  if (!me.data || !latest.data) return null;
  const record = latest.data.items.find((r) => r.work_date === new Date().toLocaleDateString("en-CA"));
  if (record?.check_out) return <p className="text-muted">Checked out for today</p>;
  return (
    <button className="btn" disabled={action.isPending}
      onClick={() => action.mutate({ path: `/attendance/${record ? "check-out" : "check-in"}`, done: record ? "Checked out" : "Checked in" })}>
      {record ? "Check out" : "Check in"}
    </button>
  );
}

export default function AttendancePage() {
  const { params, page, update } = useUrlState();
  const { data: me } = useMe();
  const filters = new URLSearchParams({ page: String(page), limit: "20", sort_by: "work_date" });
  ["date_from", "date_to"].forEach((k) => params.get(k) && filters.set(k, params.get(k)!));
  const query = useQuery({
    queryKey: ["attendance", filters.toString()],
    queryFn: () => api<Page<Attendance>>(`/attendance?${filters}`),
    placeholderData: keepPreviousData,
  });
  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">Attendance</h1>
        <Clock />
      </div>
      <div className="mb-4 flex flex-wrap gap-2">
        {([["date_from", "From"], ["date_to", "To"]] as const).map(([key, label]) => (
          <label key={key}>{label}
            <input type="date" className="input" value={params.get(key) ?? ""} onChange={(e) => update(key, e.target.value)} />
          </label>
        ))}
      </div>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No attendance in this period."}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.items.map((r) => (
            <li key={r.id} className="grid gap-1 py-3 md:grid-cols-4">
              <span className="font-medium">{r.employee_name}</span>
              <span>{r.work_date}</span>
              <span>{time(r.check_in)} to {time(r.check_out)}</span>
              <span className="text-muted">
                {[r.check_out && hours(r.worked_minutes), r.is_late && "Late", r.left_early && "Left early"].filter(Boolean).join(", ")}
              </span>
              {me?.permission_names.includes("attendance:manage") && <Correction id={r.id} />}
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
    </>
  );
}
