import { useQuery } from "@tanstack/react-query";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";
import type { Page, Project, Task } from "../lib/types";
import { Comments } from "./Comments";
import { FilesToggle } from "./Documents";
import { State } from "./ui";

const columns = { todo: "To do", in_progress: "In progress", in_review: "In review", blocked: "Blocked", completed: "Completed" };

export function TaskBoard({ filters, project, canManage }: { filters: string; project?: Project; canManage?: boolean }) {
  const query = useQuery({ queryKey: ["tasks", filters], queryFn: () => api<Page<Task>>(`/tasks?limit=100&${filters}`) });
  const action = useAction(["tasks", "project"]);
  const move = (id: string, status: string) => action.mutate({ path: `/tasks/${id}`, method: "PATCH", body: { status }, done: "Task moved" });
  const toggle = (task: Task, id: string) => {
    const ids = task.assignee_ids.includes(id) ? task.assignee_ids.filter((x) => x !== id) : [...task.assignee_ids, id];
    action.mutate({ path: `/tasks/${task.id}/assign`, body: { employee_ids: ids }, done: "Assignees updated" });
  };
  const items = query.data?.items ?? [];
  return (
    <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!items.length && "No tasks here."}>
      {query.data?.pagination.has_next && <p className="mb-2 text-sm text-muted">Showing the first 100 tasks.</p>}
      <div className="grid items-start gap-3 lg:grid-cols-5">
        {Object.entries(columns).map(([status, label]) => (
          <section key={status} className="min-w-0 rounded-lg bg-accent/40 p-2" onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => { const id = e.dataTransfer.getData("task"); if (items.some((t) => t.id === id && t.status !== status)) move(id, status); }}>
            <h3 className="mb-2 font-bold">{label} <span className="font-normal text-muted">{items.filter((t) => t.status === status).length}</span></h3>
            <ul className="space-y-2">
              {items.filter((t) => t.status === status).map((t) => (
                <li key={t.id} draggable onDragStart={(e) => e.dataTransfer.setData("task", t.id)} className="panel space-y-2 p-3">
                  <p className="break-words font-medium">{t.title}</p>
                  <p className="text-sm text-muted">{[t.priority, t.due_date].filter(Boolean).join(", ")}</p>
                  <p className="text-sm">{t.assignee_names.join(", ") || "Unassigned"}</p>
                  <select className="input text-sm" aria-label={`Status of ${t.title}`} value={t.status} onChange={(e) => move(t.id, e.target.value)}>
                    {Object.entries(columns).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </select>
                  {canManage && project && (
                    <select className="input text-sm" aria-label={`Assign ${t.title}`} value="" onChange={(e) => toggle(t, e.target.value)}>
                      <option value="">Assign or remove</option>
                      {project.member_ids.map((id, i) => (
                        <option key={id} value={id}>{t.assignee_ids.includes(id) ? "Remove " : "Add "}{project.member_names[i]}</option>
                      ))}
                    </select>
                  )}
                  <FilesToggle owner="task" ownerId={t.id} />
                  <Comments taskId={t.id} />
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </State>
  );
}
