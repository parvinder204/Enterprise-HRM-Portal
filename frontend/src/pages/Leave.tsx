import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { LeaveForm } from "../components/LeaveForm";
import { Pagination } from "../components/Pagination";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Employee, Leave, Page } from "../lib/types";

const open = ["pending", "manager_approved", "approved"];
type Choice = { leave: Leave; verb: "approve" | "reject" | "cancel" };

export default function LeavePage() {
  const { data: me } = useMe();
  const { params, page, update } = useUrlState();
  const dialog = useRef<HTMLDialogElement>(null);
  const [choice, setChoice] = useState<Choice>();
  const filters = new URLSearchParams({ page: String(page), limit: "20" });
  if (params.get("status")) filters.set("status", params.get("status")!);
  const query = useQuery({
    queryKey: ["leaves", filters.toString()],
    queryFn: () => api<Page<Leave>>(`/leaves?${filters}`),
    placeholderData: keepPreviousData,
  });
  const profile = useQuery({ queryKey: ["profile"], queryFn: () => api<Employee>("/employees/me"), retry: false });
  const action = useAction(["leaves", "balances"], () => dialog.current?.close());

  const verbs = (leave: Leave): Choice["verb"][] => {
    if (leave.employee_id === profile.data?.id) {
      const future = leave.start_date > new Date().toLocaleDateString("en-CA");
      return open.includes(leave.status) && (leave.status !== "approved" || future) ? ["cancel"] : [];
    }
    const awaiting = leave.status === "pending" || (leave.status === "manager_approved" && me?.permission_names.includes("employees:write"));
    return awaiting && me?.permission_names.includes("leaves:approve") ? ["approve", "reject"] : [];
  };
  const ask = (next: Choice) => { setChoice(next); dialog.current?.showModal(); };

  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Leave</h1>
      <LeaveForm />
      <select className="input mb-4 sm:w-60" aria-label="Status" value={params.get("status") ?? ""} onChange={(e) => update("status", e.target.value)}>
        <option value="">All statuses</option>
        {[...open, "rejected", "cancelled"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
      </select>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No leave requests here."}>
        <ul className="panel divide-y divide-border py-0">
          {query.data?.items.map((l) => (
            <li key={l.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div className="min-w-0">
                <p className="font-medium">{l.employee_name}: {l.leave_type_name}</p>
                <p className="text-sm text-muted">{l.start_date} to {l.end_date} ({l.days} {l.days === 1 ? "day" : "days"})</p>
                <p className="break-words text-sm">{l.reason}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="rounded bg-accent px-2 text-sm capitalize">{l.status.replace("_", " ")}</span>
                {verbs(l).map((verb) => <button key={verb} className="btn-plain capitalize" onClick={() => ask({ leave: l, verb })}>{verb}</button>)}
              </div>
            </li>
          ))}
        </ul>
      </State>
      <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
      <dialog ref={dialog} className="panel w-full max-w-sm text-fg backdrop:bg-black/50">
        <p className="mb-4 capitalize">{choice?.verb} leave for {choice?.leave.employee_name}?</p>
        <div className="flex justify-end gap-2">
          <button className="btn-plain" onClick={() => dialog.current?.close()}>Keep as is</button>
          <button className="btn capitalize" disabled={action.isPending}
            onClick={() => choice && action.mutate({ path: `/leaves/${choice.leave.id}/${choice.verb}`, done: "Leave request updated" })}>
            {choice?.verb}
          </button>
        </div>
      </dialog>
    </>
  );
}
