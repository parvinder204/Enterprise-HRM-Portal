import { useQuery } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";
import type { Page } from "../lib/types";
import { Pagination } from "./Pagination";
import { State } from "./ui";

function List({ taskId }: { taskId: string }) {
  const [page, setPage] = useState(1);
  const query = useQuery({ queryKey: ["comments", taskId, page], queryFn: () => api<Page<{ id: string; author_name: string; body: string }>>(`/tasks/${taskId}/comments?page=${page}&limit=10`) });
  const action = useAction(["comments"]);
  const add = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    action.mutate({ path: `/tasks/${taskId}/comments`, body: { body: new FormData(form).get("body") }, done: "Comment added" }, { onSuccess: () => form.reset() });
  };
  return (
    <div className="space-y-2 text-sm">
      <State loading={query.isPending} error={query.error} retry={query.refetch}>
        {query.data?.items.map((c) => <p key={c.id} className="break-words"><b>{c.author_name}:</b> {c.body}</p>)}
        {(query.data?.pagination.total_pages ?? 0) > 1 && <Pagination meta={query.data?.pagination} onPage={setPage} />}
      </State>
      <form onSubmit={add} className="flex gap-2">
        <input name="body" required maxLength={2000} className="input" aria-label="Comment" placeholder="Add a comment" />
        <button className="btn-plain" disabled={action.isPending}>Post</button>
      </form>
    </div>
  );
}

export function Comments({ taskId }: { taskId: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div>
      <button type="button" className="text-sm text-primary underline" aria-expanded={open} onClick={() => setOpen(!open)}>Comments</button>
      {open && <div className="mt-2"><List taskId={taskId} /></div>}
    </div>
  );
}
