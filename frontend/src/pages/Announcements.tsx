import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { ConfirmButton } from "../components/ConfirmButton";
import { Pagination } from "../components/Pagination";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Named, Page } from "../lib/types";

interface Item { id: string; title: string; body: string; scope: string; important: boolean; publish_at: string; author_id: string }

function Composer({ hr }: { hr: boolean }) {
  const [scope, setScope] = useState(hr ? "organization" : "team");
  const action = useAction(["announcements"]);
  const targets = useQuery({
    queryKey: ["targets", scope],
    queryFn: () => api<Page<Named>>(`/${scope}s?limit=100&sort_by=name&sort_order=asc`),
    enabled: scope !== "organization",
  });
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const when = (key: string) => (data.get(key) ? new Date(String(data.get(key))).toISOString() : null);
    action.mutate({
      path: "/announcements",
      body: { title: data.get("title"), body: data.get("body"), scope, scope_id: scope === "organization" ? null : data.get("scope_id"),
        important: data.has("important"), publish_at: when("publish_at"), expires_at: when("expires_at") },
      done: "Announcement saved",
    }, { onSuccess: () => form.reset() });
  };
  return (
    <details className="panel mb-4">
      <summary className="cursor-pointer font-medium">New announcement</summary>
      <form onSubmit={submit} className="mt-3 grid gap-3 sm:grid-cols-2">
        <input name="title" required minLength={3} maxLength={150} className="input sm:col-span-2" placeholder="Title" aria-label="Title" />
        <textarea name="body" required minLength={3} maxLength={4000} rows={4} className="input sm:col-span-2" placeholder="Message" aria-label="Message" />
        <select className="input" aria-label="Audience" value={scope} onChange={(e) => setScope(e.target.value)}>
          {(hr ? ["organization", "department", "team"] : ["team"]).map((s) => <option key={s}>{s}</option>)}
        </select>
        {scope !== "organization" && (
          <select name="scope_id" required className="input" aria-label="Target">
            {targets.data?.items.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
        )}
        <label>Publish at (optional)<input name="publish_at" type="datetime-local" className="input" /></label>
        <label>Expires (optional)<input name="expires_at" type="datetime-local" className="input" /></label>
        <label className="flex items-center gap-2"><input name="important" type="checkbox" />Mark as important</label>
        <button className="btn sm:w-fit" disabled={action.isPending}>Save announcement</button>
      </form>
    </details>
  );
}

export default function Announcements() {
  const { data: me } = useMe();
  const { page, update } = useUrlState();
  const hr = !!me?.permission_names.includes("employees:write");
  const action = useAction(["announcements"]);
  const query = useQuery({ queryKey: ["announcements", page], queryFn: () => api<Page<Item>>(`/announcements?page=${page}&limit=10`), placeholderData: keepPreviousData });
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Announcements</h1>
      {(hr || me?.permission_names.includes("teams:write")) && <Composer hr={hr} />}
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "There are no announcements."}>
        <ul className="space-y-3">
          {query.data?.items.map((a) => (
            <li key={a.id} className={`panel ${a.important ? "border-l-4 !border-l-primary" : ""}`}>
              <h2 className="break-words font-bold">{a.important && <span className="mr-2 rounded bg-accent px-2 text-sm">Important</span>}{a.title}</h2>
              <p className="text-sm text-muted">{new Date(a.publish_at).toLocaleString()}, {a.scope}{new Date(a.publish_at) > new Date() ? ", scheduled" : ""}</p>
              <p className="my-2 whitespace-pre-wrap break-words">{a.body}</p>
              {(hr || a.author_id === me?.id) && <ConfirmButton label="Delete" onConfirm={() => action.mutate({ path: `/announcements/${a.id}`, method: "DELETE", done: "Deleted" })} />}
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
    </>
  );
}
