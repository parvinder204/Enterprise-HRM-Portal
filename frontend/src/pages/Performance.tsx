import { useQuery } from "@tanstack/react-query";
import { FormEvent } from "react";
import { Chart } from "../components/Chart";
import { ConfirmButton } from "../components/ConfirmButton";
import { Goals, Reviews } from "../components/Reviews";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Cycle, Employee, Page } from "../lib/types";

export default function Performance() {
  const { data: me } = useMe();
  const { params, update } = useUrlState();
  const cycles = useQuery({ queryKey: ["cycles"], queryFn: () => api<Page<Cycle>>("/performance/cycles?limit=100&sort_by=start_date") });
  const profile = useQuery({ queryKey: ["profile"], queryFn: () => api<Employee>("/employees/me"), retry: false });
  const cycle = cycles.data?.items.find((c) => c.id === params.get("cycle")) ?? cycles.data?.items[0];
  const hr = !!me?.permission_names.includes("employees:write");
  const lead = hr || !!me?.role_names.includes("Manager");
  const summary = useQuery({
    queryKey: ["reviews", "summary", cycle?.id],
    queryFn: () => api<{ ratings: { rating: number; count: number }[] }>(`/analytics/performance?cycle_id=${cycle!.id}`),
    enabled: lead && !!cycle,
  });
  const action = useAction(["cycles", "reviews"]);
  const create = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    action.mutate({ path: "/performance/cycles", body: Object.fromEntries(new FormData(event.currentTarget)), done: "Cycle created" });
  };
  const goals = params.get("view") === "goals";
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Performance</h1>
      {hr && (
        <details className="panel">
          <summary className="cursor-pointer font-medium">New review cycle</summary>
          <form onSubmit={create} className="mt-2 grid gap-2 sm:grid-cols-5">
            <input name="name" required minLength={2} className="input" placeholder="Name" aria-label="Name" />
            <input name="start_date" type="date" required className="input" aria-label="Start date" />
            <input name="end_date" type="date" required className="input" aria-label="End date" />
            <input name="rating_max" type="number" min={3} max={10} defaultValue={5} className="input" aria-label="Highest rating" />
            <button className="btn">Create</button>
          </form>
        </details>
      )}
      <State loading={cycles.isPending} error={cycles.error} retry={cycles.refetch} empty={!cycle && "No review cycles yet."}>
        {cycle && (
          <>
            <div className="mb-3 flex flex-wrap gap-2">
              <select className="input w-60" aria-label="Review cycle" value={cycle.id} onChange={(e) => update("cycle", e.target.value)}>
                {cycles.data?.items.map((c) => <option key={c.id} value={c.id}>{c.name}{c.is_open ? "" : " (closed)"}</option>)}
              </select>
              <button className={goals ? "btn-plain" : "btn"} onClick={() => update("view", "")}>Reviews</button>
              <button className={goals ? "btn" : "btn-plain"} onClick={() => update("view", "goals")}>Goals</button>
              {hr && cycle.is_open && (
                <>
                  <button className="btn-plain" onClick={() => action.mutate({ path: `/performance/cycles/${cycle.id}/enroll`, done: "Employees enrolled" })}>Enroll employees</button>
                  <ConfirmButton label="Close cycle" onConfirm={() => action.mutate({ path: `/performance/cycles/${cycle.id}/close`, done: "Cycle closed" })} />
                </>
              )}
            </div>
            {goals ? <Goals cycle={cycle} /> : <Reviews cycle={cycle} profileId={profile.data?.id} />}
            {!goals && !!summary.data?.ratings.length && (
              <div className="mt-4">
                <Chart title="Completed manager ratings" data={summary.data.ratings.map((r) => ({ name: String(r.rating), value: r.count }))} />
              </div>
            )}
          </>
        )}
      </State>
    </div>
  );
}
