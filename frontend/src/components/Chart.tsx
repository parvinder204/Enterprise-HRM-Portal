import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export interface Point { name: string; value: number }
export const points = (record: Record<string, number>) => Object.entries(record).map(([name, value]) => ({ name: name.replace("_", " "), value }));

export function Chart({ title, data, area }: { title: string; data: Point[]; area?: boolean }) {
  const Root = area ? AreaChart : BarChart;
  const axis = { stroke: "rgb(var(--muted))", fontSize: 12 };
  return (
    <figure className="panel min-w-0">
      <figcaption className="mb-2 font-bold">{title}</figcaption>
      {data.length ? (
        <ResponsiveContainer width="100%" height={240}>
          <Root data={data}>
            <CartesianGrid stroke="rgb(var(--border))" vertical={false} />
            <XAxis dataKey="name" {...axis} />
            <YAxis allowDecimals={false} width={32} {...axis} />
            <Tooltip contentStyle={{ background: "rgb(var(--card))", borderColor: "rgb(var(--border))" }} cursor={{ fill: "rgb(var(--accent) / 0.4)" }} />
            {area
              ? <Area dataKey="value" stroke="rgb(var(--primary))" fill="rgb(var(--primary) / 0.25)" />
              : <Bar dataKey="value" fill="rgb(var(--primary))" radius={[4, 4, 0, 0]} />}
          </Root>
        </ResponsiveContainer>
      ) : <p className="text-muted">No data for this selection.</p>}
    </figure>
  );
}

export const Stat = ({ label, value }: { label: string; value: string | number }) => (
  <div className="panel"><p className="text-sm text-muted">{label}</p><p className="text-2xl font-bold">{value}</p></div>
);
