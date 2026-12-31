import { useQuery } from "@tanstack/react-query";
import { FormEvent } from "react";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Cycle, Employee, Page } from "../lib/types";
import { Pagination } from "./Pagination";
import { State } from "./ui";

interface Review {
  id: string; employee_id: string; employee_name: string; status: string;
  self_rating: number | null; self_comment: string | null; manager_rating: number | null; manager_comment: string | null;
}

export function Reviews({ cycle, profileId }: { cycle: Cycle; profileId?: string }) {
  const { page, update } = useUrlState();
  const query = useQuery({ queryKey: ["reviews", cycle.id, page], queryFn: () => api<Page<Review>>(`/performance/reviews?cycle_id=${cycle.id}&page=${page}`) });
  const action = useAction(["reviews"]);
  const submit = (id: string, stage: string) => (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    action.mutate({ path: `/performance/reviews/${id}/${stage}`, method: "PUT", body: { rating: Number(data.get("rating")), comment: data.get("comment") }, done: "Assessment saved" });
  };
  return (
    <>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No reviews in this cycle."}>
        <ul className="space-y-2">
          {query.data?.items.map((r) => {
            const own = r.employee_id === profileId;
            const stage = own ? "self" : "manager";
            const due = cycle.is_open && r.status !== "completed" && (own || r.status === "pending_manager");
            return (
              <li key={r.id} className="panel space-y-2">
                <p className="font-medium">{r.employee_name} <span className="text-sm text-muted">({r.status.replace("_", " ")})</span></p>
                {r.self_rating && <p className="break-words text-sm">Self: {r.self_rating} of {cycle.rating_max}. {r.self_comment}</p>}
                {r.manager_rating && <p className="break-words text-sm">Manager: {r.manager_rating} of {cycle.rating_max}. {r.manager_comment}</p>}
                {due && (
                  <details>
                    <summary className="cursor-pointer text-primary">{own ? "Write self-assessment" : "Write manager assessment"}</summary>
                    <form onSubmit={submit(r.id, stage)} className="mt-2 flex flex-col gap-2">
                      <input name="rating" type="number" min={1} max={cycle.rating_max} required className="input" placeholder={`Rating, 1 to ${cycle.rating_max}`} aria-label="Rating" />
                      <textarea name="comment" required minLength={3} maxLength={3000} className="input" placeholder="Comments" aria-label="Comments" />
                      <button className="btn w-fit" disabled={action.isPending}>Submit</button>
                    </form>
                  </details>
                )}
              </li>
            );
          })}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
    </>
  );
}

export function Goals({ cycle }: { cycle: Cycle }) {
  const query = useQuery({ queryKey: ["goals", cycle.id], queryFn: () => api<Page<{ id: string; employee_name: string; title: string; unit: string; current: string; target: string; progress: number }>>(`/performance/goals?cycle_id=${cycle.id}&limit=100`) });
  const people = useQuery({ queryKey: ["employees", "picker"], queryFn: () => api<Page<Employee>>("/employees?limit=100&sort_by=name&sort_order=asc") });
  const action = useAction(["goals"]);
  const add = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    action.mutate({ path: "/performance/goals", body: { cycle_id: cycle.id, ...Object.fromEntries(new FormData(form)) }, done: "Goal added" }, { onSuccess: () => form.reset() });
  };
  const record = (id: string) => (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    action.mutate({ path: `/performance/goals/${id}/progress`, body: { value: new FormData(event.currentTarget).get("value") }, done: "Progress recorded" });
  };
  return (
    <>
      {cycle.is_open && (
        <form onSubmit={add} className="panel mb-3 grid gap-2 sm:grid-cols-5">
          <select name="employee_id" required className="input" aria-label="Employee">
            {people.data?.items.map((p) => <option key={p.id} value={p.id}>{p.full_name}</option>)}
          </select>
          <input name="title" required minLength={3} className="input" placeholder="Goal" aria-label="Goal" />
          <input name="target" type="number" step="0.01" required className="input" placeholder="Target" aria-label="Target" />
          <input name="unit" required className="input" placeholder="Unit" aria-label="Unit" />
          <button className="btn" disabled={action.isPending}>Add goal</button>
        </form>
      )}
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No goals in this cycle."}>
        <ul className="space-y-2">
          {query.data?.items.map((g) => (
            <li key={g.id} className="panel space-y-1">
              <p className="font-medium">{g.title} <span className="text-sm text-muted">{g.employee_name}</span></p>
              <p className="text-sm">{g.current} of {g.target} {g.unit} ({g.progress}%)</p>
              <progress className="w-full accent-primary" max={100} value={g.progress} />
              {cycle.is_open && (
                <form onSubmit={record(g.id)} className="flex gap-2">
                  <input name="value" type="number" step="0.01" required className="input" placeholder="New value" aria-label={`New value for ${g.title}`} />
                  <button className="btn-plain shrink-0">Record</button>
                </form>
              )}
            </li>
          ))}
        </ul>
      </State>
    </>
  );
}
