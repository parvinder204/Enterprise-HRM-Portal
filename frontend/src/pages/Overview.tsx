import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Chart, Point, Stat } from "../components/Chart";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { api } from "../lib/api";

interface Entry { title: string; detail?: string; body?: string }
interface Data {
  stats: { label: string; value: number; link: string | null }[];
  charts: { title: string; data: Point[] }[];
  lists: { title: string; empty: string; items: Entry[] }[];
}

const Card = ({ title, items, empty }: { title: string; items: Entry[]; empty: string }) => (
  <section className="panel min-w-0">
    <h2 className="mb-1 font-bold">{title}</h2>
    {items.length ? (
      <ul className="divide-y divide-border">
        {items.map((item, i) => (
          <li key={i} className="py-2">
            <p className="break-words font-medium">{item.title}</p>
            <p className="line-clamp-2 text-sm text-muted">{item.detail ?? item.body}</p>
          </li>
        ))}
      </ul>
    ) : <p className="text-muted">{empty}</p>}
  </section>
);

function Feed({ title, path, empty }: { title: string; path: string; empty: string }) {
  const query = useQuery({ queryKey: [path], queryFn: () => api<{ items: Entry[] }>(path) });
  return (
    <State loading={query.isPending} error={query.error} retry={query.refetch}>
      <Card title={title} items={query.data?.items ?? []} empty={empty} />
    </State>
  );
}

export default function Overview() {
  const { data: me } = useMe();
  const query = useQuery({ queryKey: ["dashboard"], queryFn: () => api<Data>("/dashboard") });
  const data = query.data;
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Welcome, {me?.full_name}</h1>
      <State loading={query.isPending} error={query.error} retry={query.refetch}>
        {data && (
          <>
            <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
              {data.stats.map((s) =>
                s.link ? <Link key={s.label} to={s.link} className="block rounded-lg hover:brightness-95"><Stat label={s.label} value={s.value} /></Link>
                  : <Stat key={s.label} label={s.label} value={s.value} />)}
            </div>
            <div className="mb-4 grid gap-3 lg:grid-cols-2">
              {data.charts.map((c) => <Chart key={c.title} title={c.title} data={c.data} />)}
            </div>
            <div className="grid items-start gap-3 md:grid-cols-2 xl:grid-cols-3">
              {data.lists.map((l) => <Card key={l.title} {...l} />)}
              <Feed title="Announcements" path="/announcements?limit=3" empty="There are no announcements." />
              <Feed title="Recent notifications" path="/notifications?limit=5" empty="You have no notifications." />
            </div>
          </>
        )}
      </State>
    </div>
  );
}
