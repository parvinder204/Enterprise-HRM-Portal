import { zodResolver } from "@hookform/resolvers/zod";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { useUrlSearch, useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Page } from "../lib/types";
import { ConfirmButton } from "./ConfirmButton";
import { Pagination } from "./Pagination";
import { State } from "./ui";

interface User { id: string; full_name: string; email: string; is_active: boolean; role_names: string[] }
const schema = z.object({ full_name: z.string().min(2, "Enter a name"), email: z.string().email("Enter a valid email"), role: z.string() });

export function UsersPanel() {
  const { data: me } = useMe();
  const { page, update } = useUrlState();
  const [search, setSearch] = useUrlSearch();
  const { params } = useUrlState();
  const filters = new URLSearchParams({ page: String(page), limit: "20", search: params.get("search") ?? "" });
  const query = useQuery({ queryKey: ["users", filters.toString()], queryFn: () => api<Page<User>>(`/users?${filters}`), placeholderData: keepPreviousData });
  const { register, handleSubmit, reset, formState: { errors } } = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema), defaultValues: { role: "HR" } });
  const action = useAction(["users"]);
  const error = Object.values(errors)[0]?.message;
  return (
    <>
      <form noValidate className="panel mb-4 grid gap-2 sm:grid-cols-4"
        onSubmit={handleSubmit((body) => action.mutate({ path: "/users", body, done: "Invitation sent" }, { onSuccess: () => reset() }))}>
        <input className="input" placeholder="Full name" aria-label="Full name" {...register("full_name")} />
        <input className="input" placeholder="Email" aria-label="Email" {...register("email")} />
        <select className="input" aria-label="Role" {...register("role")}>{["HR", "Manager", "Employee", "SuperAdmin"].map((r) => <option key={r}>{r}</option>)}</select>
        <button className="btn" disabled={action.isPending}>Invite user</button>
        {error && <p role="alert" className="text-danger sm:col-span-4">{error}</p>}
      </form>
      <input className="input mb-3" placeholder="Search users" aria-label="Search users" value={search} onChange={(e) => setSearch(e.target.value)} />
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No users match."}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.items.map((u) => (
            <li key={u.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div className="min-w-0">
                <p className="font-medium">{u.full_name}</p>
                <p className="break-words text-sm text-muted">{u.email}, {u.role_names.join(", ")}{u.is_active ? "" : ", deactivated"}</p>
              </div>
              {u.id !== me?.id && (
                <ConfirmButton label={u.is_active ? "Deactivate" : "Activate"}
                  onConfirm={() => action.mutate({ path: `/users/${u.id}/status`, method: "PATCH", body: { is_active: !u.is_active }, done: "Status updated" })} />
              )}
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
    </>
  );
}
