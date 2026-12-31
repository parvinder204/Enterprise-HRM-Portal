import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { State } from "../components/ui";
import { useToast } from "../context/toast";
import { useAction } from "../hooks/useAction";
import { api } from "../lib/api";

interface Preference { category: string; in_app: boolean; email: boolean }
const categories = ["message", "project", "task", "leave", "announcement", "hr"];

export default function Settings() {
  const query = useQuery({ queryKey: ["preferences"], queryFn: () => api<Preference[]>("/notifications/preferences") });
  const action = useAction(["preferences"]);
  const client = useQueryClient();
  const navigate = useNavigate();
  const toast = useToast();
  const password = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    try {
      await api("/auth/change-password", "POST", Object.fromEntries(new FormData(event.currentTarget)));
      toast("Password changed. Sign in again.");
      client.clear();
      navigate("/login", { replace: true });
    } catch (e) {
      toast((e as Error).message, true);
    }
  };
  return (
    <div className="max-w-xl space-y-4">
      <h1 className="text-2xl font-bold">Settings</h1>
      <section className="panel">
        <h2 className="mb-2 font-bold">Notifications</h2>
        <State loading={query.isPending} error={query.error} retry={query.refetch}>
          {categories.map((category) => {
            const current = query.data?.find((p) => p.category === category) ?? { category, in_app: true, email: category !== "message" };
            return (
              <div key={category} className="flex items-center gap-4 py-1">
                <span className="mr-auto capitalize">{category}</span>
                {([["in_app", "In app"], ["email", "Email"]] as const).map(([key, label]) => (
                  <label key={key} className="flex gap-1">
                    <input type="checkbox" checked={current[key]} disabled={action.isPending}
                      onChange={(e) => action.mutate({ path: "/notifications/preferences", method: "PUT", body: { ...current, [key]: e.target.checked }, done: "Preference saved" })} />
                    {label}
                  </label>
                ))}
              </div>
            );
          })}
        </State>
      </section>
      <form onSubmit={password} className="panel space-y-2">
        <h2 className="font-bold">Change password</h2>
        <input name="current_password" type="password" required autoComplete="current-password" className="input" placeholder="Current password" aria-label="Current password" />
        <input name="new_password" type="password" required minLength={12} autoComplete="new-password" className="input" placeholder="New password" aria-label="New password" />
        <p className="text-sm text-muted">12 or more characters with upper and lower case, a digit and a symbol.</p>
        <button className="btn">Change password</button>
      </form>
    </div>
  );
}
