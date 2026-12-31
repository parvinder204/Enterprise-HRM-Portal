import { useQuery } from "@tanstack/react-query";
import { FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";
import type { Project } from "../lib/types";
import { ConfirmButton } from "./ConfirmButton";

export function ProjectSettings({ project }: { project: Project }) {
  const navigate = useNavigate();
  const action = useAction(["project", "projects"]);
  const path = `/projects/${project.id}`;
  const save = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    action.mutate({ path, method: "PATCH", body: Object.fromEntries(new FormData(event.currentTarget)), done: "Project updated" });
  };
  return (
    <details className="panel">
      <summary className="cursor-pointer font-medium">Project settings</summary>
      <form onSubmit={save} className="my-3 grid gap-2 sm:grid-cols-4">
        <select name="status" defaultValue={project.status} className="input" aria-label="Status">
          {["planning", "not_started", "in_progress", "on_hold", "completed", "cancelled"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
        </select>
        <select name="priority" defaultValue={project.priority} className="input" aria-label="Priority">
          {["low", "medium", "high", "critical"].map((p) => <option key={p}>{p}</option>)}
        </select>
        <input name="end_date" type="date" required defaultValue={project.end_date} className="input" aria-label="End date" />
        <button className="btn">Save</button>
      </form>
      <ul className="mb-3">
        {project.member_ids.map((id, i) => (
          <li key={id} className="flex items-center justify-between gap-2 py-1">
            {project.member_names[i]}
            <ConfirmButton label="Remove" onConfirm={() => action.mutate({ path: `${path}/members/${id}`, method: "DELETE", done: "Member removed" })} />
          </li>
        ))}
      </ul>
      <ConfirmButton label="Archive project" onConfirm={() => action.mutate({ path, method: "DELETE", done: "Project archived" }, { onSuccess: () => navigate("/projects") })} />
    </details>
  );
}

export function Milestones({ projectId, canManage }: { projectId: string; canManage: boolean }) {
  const query = useQuery({ queryKey: ["milestones", projectId], queryFn: () => api<{ id: string; title: string; due_date: string }[]>(`/projects/${projectId}/milestones`) });
  const action = useAction(["milestones"]);
  const add = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    action.mutate({ path: `/projects/${projectId}/milestones`, body: Object.fromEntries(new FormData(form)), done: "Milestone added" }, { onSuccess: () => form.reset() });
  };
  return (
    <section className="panel space-y-2">
      <h2 className="font-bold">Milestones</h2>
      {query.data?.length ? query.data.map((m) => <p key={m.id}>{m.due_date}: {m.title}</p>) : <p className="text-muted">No milestones yet.</p>}
      {canManage && (
        <form onSubmit={add} className="flex flex-col gap-2 sm:flex-row">
          <input name="title" required minLength={2} className="input" placeholder="Milestone" aria-label="Milestone" />
          <input name="due_date" type="date" required className="input sm:w-48" aria-label="Due date" />
          <button className="btn-plain shrink-0">Add</button>
        </form>
      )}
    </section>
  );
}
