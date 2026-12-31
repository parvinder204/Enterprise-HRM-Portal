import { useQuery } from "@tanstack/react-query";
import { Chart, Point, points, Stat } from "../components/Chart";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Named, Page } from "../lib/types";

type Trend = { month: string; value: number }[];
interface Hr {
  headcount: number; new_joiners: number; exits: number; attrition_rate: number | null; retention_rate: number | null;
  departments: Point[]; joiners_trend: Trend; exits_trend: Trend; attendance_trend: Trend; late_trend: Trend; leave_trend: Trend;
}
interface Projects { projects_by_status: Record<string, number>; tasks_by_status: Record<string, number>; overdue_tasks: number; delayed_projects: number; workload: Point[] }

const monthly = (trend: Trend) => trend.map((t) => ({ name: t.month, value: t.value }));
const percent = (value: number | null) => (value === null ? "Not available" : `${value}%`);

function HrSection() {
  const { params, update } = useUrlState();
  const filters = new URLSearchParams();
  ["date_from", "date_to", "department"].forEach((k) => params.get(k) && filters.set(k, params.get(k)!));
  const query = useQuery({ queryKey: ["analytics", "hr", filters.toString()], queryFn: () => api<Hr>(`/analytics/hr?${filters}`) });
  const departments = useQuery({ queryKey: ["departments"], queryFn: () => api<Page<Named>>("/departments?limit=100&sort_by=name&sort_order=asc") });
  const d = query.data;
  return (
    <section className="space-y-3">
      <h2 className="text-lg font-bold">People</h2>
      <div className="grid gap-2 sm:grid-cols-3">
        {(["date_from", "date_to"] as const).map((k) => (
          <input key={k} type="date" className="input" aria-label={k === "date_from" ? "From" : "To"} value={params.get(k) ?? ""} onChange={(e) => update(k, e.target.value)} />
        ))}
        <select className="input" aria-label="Department" value={params.get("department") ?? ""} onChange={(e) => update("department", e.target.value)}>
          <option value="">All departments</option>
          {departments.data?.items.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
        </select>
      </div>
      <State loading={query.isPending} error={query.error} retry={query.refetch}>
        {d && (
          <>
            <div className="mb-3 grid grid-cols-2 gap-2 lg:grid-cols-5">
              <Stat label="Headcount" value={d.headcount} />
              <Stat label="New joiners" value={d.new_joiners} />
              <Stat label="Exits" value={d.exits} />
              <Stat label="Attrition" value={percent(d.attrition_rate)} />
              <Stat label="Retention" value={percent(d.retention_rate)} />
            </div>
            <div className="grid gap-3 lg:grid-cols-2">
              <Chart title="Employees by department" data={d.departments} />
              <Chart title="Joiners by month" data={monthly(d.joiners_trend)} area />
              <Chart title="Exits by month" data={monthly(d.exits_trend)} />
              <Chart title="Check-ins by month" data={monthly(d.attendance_trend)} area />
              <Chart title="Late arrivals by month" data={monthly(d.late_trend)} />
              <Chart title="Approved leave days by month" data={monthly(d.leave_trend)} />
            </div>
          </>
        )}
      </State>
    </section>
  );
}

function ProjectSection() {
  const query = useQuery({ queryKey: ["analytics", "projects"], queryFn: () => api<Projects>("/analytics/projects") });
  const d = query.data;
  return (
    <section className="space-y-3">
      <h2 className="text-lg font-bold">Projects</h2>
      <State loading={query.isPending} error={query.error} retry={query.refetch}>
        {d && (
          <>
            <div className="mb-3 grid grid-cols-2 gap-2">
              <Stat label="Delayed projects" value={d.delayed_projects} />
              <Stat label="Overdue tasks" value={d.overdue_tasks} />
            </div>
            <div className="grid gap-3 lg:grid-cols-3">
              <Chart title="Projects by status" data={points(d.projects_by_status)} />
              <Chart title="Tasks by status" data={points(d.tasks_by_status)} />
              <Chart title="Open tasks per person" data={d.workload} />
            </div>
          </>
        )}
      </State>
    </section>
  );
}

export default function Analytics() {
  const { data: me } = useMe();
  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">Analytics</h1>
      {me?.permission_names.includes("employees:read") && <HrSection />}
      {me?.permission_names.includes("projects:write") && <ProjectSection />}
    </div>
  );
}
