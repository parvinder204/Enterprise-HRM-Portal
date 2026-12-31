import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { useToast } from "../context/toast";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";
import type { Page } from "../lib/types";
import { ConfirmButton } from "./ConfirmButton";
import { Pagination } from "./Pagination";
import { State } from "./ui";

interface Doc { id: string; filename: string; category: string; size: number }

export function Documents({ owner, ownerId }: { owner: "employee" | "project" | "task" | "conversation"; ownerId: string }) {
  const [page, setPage] = useState(1);
  const [busy, setBusy] = useState(false);
  const client = useQueryClient();
  const toast = useToast();
  const action = useAction(["documents"]);
  const query = useQuery({
    queryKey: ["documents", owner, ownerId, page],
    queryFn: () => api<Page<Doc>>(`/documents?owner_type=${owner}&owner_id=${ownerId}&page=${page}&limit=10`),
  });
  const upload = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const body = new FormData(form);
    body.set("owner_type", owner);
    body.set("owner_id", ownerId);
    setBusy(true);
    try {
      await api("/documents", "POST", body);
      form.reset();
      client.invalidateQueries({ queryKey: ["documents", owner, ownerId] });
      toast("File uploaded");
    } catch (e) {
      toast((e as Error).message, true);
    } finally {
      setBusy(false);
    }
  };
  const download = async (id: string) => {
    try {
      await api("/auth/me");
      location.assign(`/api/v1/documents/${id}/download`);
    } catch (e) {
      toast((e as Error).message, true);
    }
  };
  return (
    <div className="space-y-2">
      <form onSubmit={upload} className="flex flex-wrap items-center gap-2">
        <input name="file" type="file" required aria-label="File" accept=".pdf,.png,.jpg,.jpeg,.docx,.xlsx,.txt,.csv" className="min-w-0 max-w-full text-sm" />
        {owner === "employee" && (
          <select name="category" className="input w-44" aria-label="Category">
            {["general", "identity", "contract", "qualification", "payroll"].map((c) => <option key={c}>{c}</option>)}
          </select>
        )}
        <button className="btn-plain" disabled={busy}>{busy ? "Uploading" : "Upload"}</button>
      </form>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "No files yet."}>
        <ul className="divide-y divide-border">
          {query.data?.items.map((d) => (
            <li key={d.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <button className="min-w-0 break-all text-left text-primary underline" onClick={() => download(d.id)}>{d.filename}</button>
              <span className="flex items-center gap-2 text-sm text-muted">
                {d.category}, {Math.ceil(d.size / 1024)} KB
                <ConfirmButton label="Delete" onConfirm={() => action.mutate({ path: `/documents/${d.id}`, method: "DELETE", done: "File deleted" })} />
              </span>
            </li>
          ))}
        </ul>
        {(query.data?.pagination.total_pages ?? 0) > 1 && <Pagination meta={query.data?.pagination} onPage={setPage} />}
      </State>
    </div>
  );
}

export function FilesToggle({ owner, ownerId }: Parameters<typeof Documents>[0]) {
  const [open, setOpen] = useState(false);
  return (
    <div>
      <button type="button" className="text-sm text-primary underline" aria-expanded={open} onClick={() => setOpen(!open)}>Files</button>
      {open && <div className="mt-2"><Documents owner={owner} ownerId={ownerId} /></div>}
    </div>
  );
}
