import { useQuery } from "@tanstack/react-query";
import { FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { FilesToggle } from "../components/Documents";
import { Milestones, ProjectSettings } from "../components/ProjectManage";
import { TaskBoard } from "../components/TaskBoard";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";
import type { Employee, Page, Project } from "../lib/types";

export default function ProjectDetail() {
  const { id } = useParams();
  const { data: me } = useMe();
  const query = useQuery({ queryKey: ["project", id], queryFn: () => api<Project>(`/projects/${id}`) });
  const profile = useQuery({ queryKey: ["profile"], queryFn: () => api<Employee>("/employees/me"), retry: false });
  const p = query.data;
  const canManage = !!(me?.role_names.includes("SuperAdmin") || (me?.permission_names.includes("projects:write") && p?.manager_id === profile.data?.id));
  const people = useQuery({ queryKey: ["employees", "picker"], queryFn: () => api<Page<Employee>>("/employees?limit=100&sort_by=name&sort_order=asc"), enabled: canManage });
  const action = useAction(["project", "tasks"]);

  const addTask = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    action.mutate({ path: "/tasks", body: { project_id: id, title: data.get("title"), due_date: data.get("due") || null }, done: "Task added" },
      { onSuccess: () => form.reset() });
  };

  return (
    <State loading={query.isPending} error={query.error} retry={query.refetch}>
      {p && (
        <div className="space-y-4">
          <nav aria-label="Breadcrumb" className="text-sm"><Link to="/projects" className="text-primary underline">Projects</Link> / {p.name}</nav>
          <h1 className="break-words text-2xl font-bold">{p.name}</h1>
          <p className="text-muted">{p.start_date} to {p.end_date}{p.budget ? `, budget ${p.budget}` : ""}</p>
          <label className="block">{p.progress}% complete<progress className="block w-full accent-primary" max={100} value={p.progress} /></label>
          <p>Members: {p.member_names.join(", ") || "none yet"}</p>
          {canManage && (
            <div className="panel space-y-3">
              <select className="input" aria-label="Add member" value=""
                onChange={(e) => action.mutate({ path: `/projects/${id}/members`, body: { employee_ids: [e.target.value] }, done: "Member added" })}>
                <option value="">Add a member</option>
                {people.data?.items.filter((e) => !p.member_ids.includes(e.id)).map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
              </select>
              <form onSubmit={addTask} className="flex flex-col gap-2 sm:flex-row">
                <input name="title" required minLength={2} maxLength={150} className="input" placeholder="Task title" aria-label="Task title" />
                <input name="due" type="date" className="input sm:w-48" aria-label="Due date" />
                <button className="btn shrink-0" disabled={action.isPending}>Add task</button>
              </form>
            </div>
          )}
          <FilesToggle owner="project" ownerId={p.id} />
          {canManage && <ProjectSettings project={p} />}
          <Milestones projectId={p.id} canManage={canManage} />
          <TaskBoard filters={`project_id=${id}`} project={p} canManage={canManage} />
        </div>
      )}
    </State>
  );
}
