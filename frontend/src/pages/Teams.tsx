import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Pagination } from "../components/Pagination";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useToast } from "../context/toast";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Employee, Page } from "../lib/types";

interface Team { id: string; name: string; kind: string; lead_id: string | null; member_ids: string[] }

function TeamForm({ team, people, onDone }: { team?: Team; people: Employee[]; onDone: () => void }) {
  const action = useAction(["teams"], onDone);
  const [members, setMembers] = useState(team?.member_ids ?? []);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const lead = String(data.get("lead_id"));
    action.mutate({ path: team ? `/teams/${team.id}` : "/teams", method: team ? "PUT" : "POST", done: "Team saved",
      body: { name: data.get("name"), kind: data.get("kind"), lead_id: members.includes(lead) ? lead : null, employee_ids: members } });
  };
  return (
    <form onSubmit={submit} className="my-3 grid gap-2 sm:grid-cols-3">
      <input name="name" required minLength={2} maxLength={100} defaultValue={team?.name} className="input" placeholder="Name" aria-label="Name" />
      <select name="kind" defaultValue={team?.kind} className="input" aria-label="Kind"><option value="team">Team</option><option value="group">Group</option></select>
      <select name="lead_id" defaultValue={team?.lead_id ?? ""} className="input" aria-label="Lead">
        <option value="">No lead</option>
        {people.filter((p) => members.includes(p.id)).map((p) => <option key={p.id} value={p.id}>{p.full_name}</option>)}
      </select>
      <fieldset className="max-h-48 overflow-y-auto sm:col-span-3">
        <legend className="text-sm text-muted">Members</legend>
        {people.map((p) => (
          <label key={p.id} className="flex gap-2 py-1">
            <input type="checkbox" checked={members.includes(p.id)} onChange={(e) => setMembers(e.target.checked ? [...members, p.id] : members.filter((x) => x !== p.id))} />
            {p.full_name}
          </label>
        ))}
      </fieldset>
      <button className="btn sm:w-fit" disabled={action.isPending}>Save team</button>
    </form>
  );
}

export default function Teams() {
  const { data: me } = useMe();
  const { page, update } = useUrlState();
  const [editing, setEditing] = useState("");
  const navigate = useNavigate();
  const toast = useToast();
  const client = useQueryClient();
  const write = !!me?.permission_names.includes("teams:write");
  const query = useQuery({ queryKey: ["teams", page], queryFn: () => api<Page<Team>>(`/teams?page=${page}&limit=10`) });
  const people = useQuery({ queryKey: ["employees", "picker"], queryFn: () => api<Page<Employee>>("/employees?limit=100&sort_by=name&sort_order=asc"), enabled: write });
  const chat = async (team_id: string) => {
    try {
      const { id } = await api<{ id: string }>("/conversations", "POST", { team_id });
      await client.invalidateQueries({ queryKey: ["conversations"] });
      navigate(`/messages?c=${id}`);
    } catch (e) {
      toast((e as Error).message, true);
    }
  };
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Teams and groups</h1>
      {write && (
        <details className="panel mb-4">
          <summary className="cursor-pointer font-medium">New team or group</summary>
          {people.data && <TeamForm key={query.dataUpdatedAt} people={people.data.items} onDone={() => setEditing("")} />}
        </details>
      )}
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "You aren’t in any teams yet."}>
        <ul className="space-y-2">
          {query.data?.items.map((t) => (
            <li key={t.id} className="panel">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-medium">{t.name} <span className="text-sm text-muted">{t.kind}, {t.member_ids.length} members</span></p>
                <div className="flex gap-2">
                  <button className="btn-plain" onClick={() => chat(t.id)}>Open chat</button>
                  {write && <button className="btn-plain" onClick={() => setEditing(editing === t.id ? "" : t.id)}>Edit</button>}
                </div>
              </div>
              {editing === t.id && people.data && <TeamForm team={t} people={people.data.items} onDone={() => setEditing("")} />}
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
    </>
  );
}
