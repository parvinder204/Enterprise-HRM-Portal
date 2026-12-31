import { useQuery } from "@tanstack/react-query";
import { FormEvent } from "react";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";

export default function Calendar() {
  const { data: me } = useMe();
  const { params, update } = useUrlState();
  const requested = params.get("month") ?? "";
  const month = /^20\d{2}-(0[1-9]|1[0-2])$/.test(requested) ? requested : new Date().toLocaleDateString("en-CA").slice(0, 7);
  const query = useQuery({ queryKey: ["calendar", month], queryFn: () => api<{ date: string; kind: string; title: string }[]>(`/calendar?month=${month}`) });
  const action = useAction(["calendar"]);
  const addHoliday = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    action.mutate({ path: "/holidays", body: Object.fromEntries(new FormData(form)), done: "Holiday added" }, { onSuccess: () => form.reset() });
  };
  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">Calendar</h1>
        <input type="month" className="input w-48" aria-label="Month" value={month} onChange={(e) => update("month", e.target.value)} />
      </div>
      {me?.permission_names.includes("attendance:manage") && (
        <form onSubmit={addHoliday} className="panel mb-4 flex flex-col gap-2 sm:flex-row">
          <input name="day" type="date" required className="input" aria-label="Holiday date" />
          <input name="name" required minLength={2} className="input" placeholder="Holiday name" aria-label="Holiday name" />
          <button className="btn shrink-0">Add holiday</button>
        </form>
      )}
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.length && "Nothing is scheduled this month."}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.map((e, i) => (
            <li key={i} className="flex flex-wrap items-center gap-3 py-2">
              <time className="w-28 font-medium">{e.date}</time>
              <span className="rounded bg-accent px-2 text-sm capitalize">{e.kind}</span>
              <span className="min-w-0 break-words">{e.title}</span>
            </li>
          ))}
        </ul>
      </State>
    </>
  );
}
