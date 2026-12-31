import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";
import type { Employee, Page } from "../lib/types";

const schema = z.object({
  name: z.string().min(2, "Enter a project name").max(150),
  start_date: z.string().min(1, "Choose a start date"),
  end_date: z.string().min(1, "Choose an end date"),
  priority: z.string(),
  manager_id: z.string().optional(),
}).refine((v) => v.end_date >= v.start_date, { path: ["end_date"], message: "End date is before start date" });
type Values = z.infer<typeof schema>;

export function ProjectForm() {
  const { data: me } = useMe();
  const admin = !!me?.role_names.includes("SuperAdmin");
  const managers = useQuery({ queryKey: ["employees", "picker"], queryFn: () => api<Page<Employee>>("/employees?limit=100&sort_by=name&sort_order=asc"), enabled: admin });
  const { register, handleSubmit, reset, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { priority: "medium" } });
  const action = useAction(["projects"], () => reset());
  const error = Object.values(errors)[0]?.message;
  return (
    <details className="panel mb-4">
      <summary className="cursor-pointer font-medium">New project</summary>
      <form noValidate className="mt-3 grid gap-3 sm:grid-cols-2"
        onSubmit={handleSubmit(({ manager_id, ...v }) => action.mutate({ path: "/projects", body: { ...v, manager_id: manager_id || null }, done: "Project created" }))}>
        <label>Name<input className="input" {...register("name")} /></label>
        <label>Priority
          <select className="input" {...register("priority")}>{["low", "medium", "high", "critical"].map((p) => <option key={p}>{p}</option>)}</select>
        </label>
        <label>Start<input type="date" className="input" {...register("start_date")} /></label>
        <label>End<input type="date" className="input" {...register("end_date")} /></label>
        {admin && (
          <label>Project manager
            <select className="input" {...register("manager_id")}>
              <option value="">Choose</option>
              {managers.data?.items.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
            </select>
          </label>
        )}
        {error && <p role="alert" className="text-danger sm:col-span-2">{error}</p>}
        <button className="btn sm:w-fit" disabled={action.isPending}>Create project</button>
      </form>
    </details>
  );
}
