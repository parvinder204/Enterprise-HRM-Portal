import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { FormEvent } from "react";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Employee, Page } from "../lib/types";
import { ConfirmButton } from "./ConfirmButton";
import { Pagination } from "./Pagination";
import { State } from "./ui";

interface Item { id: string; name: string; head_id?: string | null }

export function OrgPanel({ kind }: { kind: "departments" | "designations" }) {
  const { page, update } = useUrlState();
  const query = useQuery({ queryKey: [kind, page], queryFn: () => api<Page<Item>>(`/${kind}?page=${page}&limit=20&sort_by=name&sort_order=asc`), placeholderData: keepPreviousData });
  const departments = kind === "departments";
  const people = useQuery({ queryKey: ["employees", "picker"], queryFn: () => api<Page<Employee>>("/employees?limit=100&sort_by=name&sort_order=asc"), enabled: departments });
  const action = useAction([kind]);
  const add = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    action.mutate({ path: `/${kind}`, body: { name: new FormData(form).get("name") }, done: "Added" }, { onSuccess: () => form.reset() });
  };
  return (
    <>
      <form onSubmit={add} className="mb-4 flex gap-2">
        <input name="name" required minLength={2} maxLength={100} className="input" placeholder="Name" aria-label="Name" />
        <button className="btn shrink-0" disabled={action.isPending}>Add</button>
      </form>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && `No ${kind} yet.`}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.items.map((item) => (
            <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <span className="font-medium">{item.name}</span>
              <div className="flex flex-wrap items-center gap-2">
                {departments && people.data && (
                  <select className="input w-52" aria-label={`Head of ${item.name}`} value={item.head_id ?? ""}
                    onChange={(e) => action.mutate({ path: `/${kind}/${item.id}`, method: "PATCH", body: { name: item.name, head_id: e.target.value || null }, done: "Head updated" })}>
                    <option value="">No head</option>
                    {people.data.items.map((p) => <option key={p.id} value={p.id}>{p.full_name}</option>)}
                  </select>
                )}
                <ConfirmButton label="Deactivate" onConfirm={() => action.mutate({ path: `/${kind}/${item.id}`, method: "DELETE", done: "Deactivated" })} />
              </div>
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
    </>
  );
}
