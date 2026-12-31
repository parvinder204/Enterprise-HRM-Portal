import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";

const schema = z.object({
  leave_type_id: z.string().min(1, "Choose a leave type"),
  start_date: z.string().min(1, "Choose a start date"),
  end_date: z.string().min(1, "Choose an end date"),
  reason: z.string().min(3, "Give a short reason").max(500),
}).refine((v) => v.end_date >= v.start_date, { path: ["end_date"], message: "End date is before start date" });
type Values = z.infer<typeof schema>;
interface Balance { leave_type_id: string; name: string; remaining: number | null }

export function LeaveForm() {
  const balances = useQuery({ queryKey: ["balances"], queryFn: () => api<Balance[]>("/leaves/balances"), retry: false });
  const { register, handleSubmit, reset, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema) });
  const action = useAction(["leaves", "balances"], () => reset());
  if (!balances.data) return balances.error ? <p className="panel mb-6 text-muted">{balances.error.message}</p> : null;
  const error = Object.values(errors)[0]?.message;
  return (
    <section className="mb-6 space-y-3">
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {balances.data.map((b) => (
          <div key={b.leave_type_id} className="panel">
            <dt className="text-sm text-muted">{b.name}</dt>
            <dd className="text-xl font-bold">{b.remaining === null ? "No limit" : `${b.remaining} left`}</dd>
          </div>
        ))}
      </dl>
      <form className="panel grid gap-3 sm:grid-cols-3" noValidate
        onSubmit={handleSubmit((body) => action.mutate({ path: "/leaves", body, done: "Leave requested" }))}>
        <label>Leave type
          <select className="input" {...register("leave_type_id")}>
            <option value="">Choose</option>
            {balances.data.map((b) => <option key={b.leave_type_id} value={b.leave_type_id}>{b.name}</option>)}
          </select>
        </label>
        <label>From<input type="date" className="input" {...register("start_date")} /></label>
        <label>To<input type="date" className="input" {...register("end_date")} /></label>
        <label className="sm:col-span-3">Reason<input className="input" {...register("reason")} /></label>
        {error && <p role="alert" className="text-danger sm:col-span-3">{error}</p>}
        <button className="btn sm:w-fit" disabled={action.isPending}>Request leave</button>
      </form>
    </section>
  );
}
