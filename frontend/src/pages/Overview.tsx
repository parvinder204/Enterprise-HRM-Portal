import { useQuery } from "@tanstack/react-query";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { api } from "../lib/api";

interface Item { id: string; title: string; status?: string; body?: string }

function List({ heading, path, empty }: { heading: string; path: string; empty: string }) {
  const query = useQuery({ queryKey: [path], queryFn: () => api<{ items: Item[] }>(path) });
  return (
    <section>
      <h2 className="mb-2 text-lg font-bold">{heading}</h2>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && empty}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.items.map((i) => (
            <li key={i.id} className="py-3">
              <p className="font-medium">{i.title}</p>
              <p className="text-sm text-muted">{i.body ?? i.status?.replace("_", " ")}</p>
            </li>
          ))}
        </ul>
      </State>
    </section>
  );
}

export default function Overview() {
  const { data: me } = useMe();
  return (
    <>
      <h1 className="mb-6 text-2xl font-bold">Welcome, {me?.full_name}</h1>
      <div className="grid gap-6 lg:grid-cols-2">
        <List heading="My tasks" path="/tasks?mine=true&limit=5&sort_by=due_date&sort_order=asc" empty="No tasks are assigned to you." />
        <List heading="Recent notifications" path="/notifications?limit=5" empty="You have no notifications." />
      </div>
    </>
  );
}
