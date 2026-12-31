import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { BarChart3, Calendar, CalendarDays, Megaphone, Target, Clock, FolderKanban, Home, ListTodo, MessageSquare, Settings, UserCog, UsersRound, LogOut, Menu, PanelLeft, Users } from "lucide-react";
import { Navigate, NavLink, Outlet, ScrollRestoration, useLocation, useNavigate } from "react-router-dom";
import { Bell } from "../components/Bell";
import { RealtimeProvider } from "../context/realtime";
import { Skeleton } from "../components/ui";
import { canSeeDirectory, useMe } from "../context/auth";
import { ThemeToggle } from "../context/theme";
import { api } from "../lib/api";

export default function AppLayout() {
  const { data: me, isPending } = useMe();
  const [open, setOpen] = useState(false);
  const [small, setSmall] = useState(false);
  const client = useQueryClient();
  const navigate = useNavigate();
  const location = useLocation();
  if (isPending) return <div className="p-8"><Skeleton /></div>;
  if (!me) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;

  const links = [
    { to: "/", label: "Overview", icon: Home },
    { to: "/attendance", label: "Attendance", icon: Clock },
    { to: "/leave", label: "Leave", icon: CalendarDays },
    { to: "/projects", label: "Projects", icon: FolderKanban },
    { to: "/tasks", label: "Tasks", icon: ListTodo },
    { to: "/messages", label: "Messages", icon: MessageSquare },
    { to: "/performance", label: "Performance", icon: Target },
    ...(me.permission_names.some((p) => p === "employees:read" || p === "projects:write") ? [{ to: "/analytics", label: "Analytics", icon: BarChart3 }] : []),
    { to: "/announcements", label: "Announcements", icon: Megaphone },
    { to: "/calendar", label: "Calendar", icon: Calendar },
    { to: "/teams", label: "Teams", icon: UsersRound },
    ...(canSeeDirectory(me) ? [{ to: "/employees", label: "Employees", icon: Users }] : []),
    ...(me.permission_names.some((p) => p === "departments:write" || p === "users:manage") ? [{ to: "/admin", label: "Administration", icon: Settings }] : []),
    { to: "/settings", label: "Settings", icon: UserCog },
  ];
  const logout = async () => {
    await api("/auth/logout", "POST").catch(() => undefined);
    client.clear();
    navigate("/login", { replace: true });
  };

  return (
    <RealtimeProvider userId={me.id}>
    <div className="min-h-screen md:flex">
      {open && <button aria-label="Close menu" className="fixed inset-0 z-10 bg-black/50 md:hidden" onClick={() => setOpen(false)} />}
      <aside className={`fixed inset-y-0 z-20 bg-sidebar p-3 text-white overflow-y-auto md:sticky md:top-0 md:h-screen ${open ? "block" : "hidden md:block"} ${small ? "w-56 md:w-16" : "w-56"}`}>
        <nav className="space-y-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === "/"} title={label} onClick={() => setOpen(false)}
              className={({ isActive }) => `flex items-center gap-3 rounded-md border-l-4 px-2 py-2 ${isActive ? "border-accent bg-primary" : "border-transparent hover:bg-white/10"}`}>
              <Icon size={18} className="shrink-0" />
              <span className={small ? "md:hidden" : ""}>{label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="min-w-0 flex-1">
        <header className="flex items-center gap-2 border-b border-border bg-card px-4 py-2">
          <button className="btn-plain md:hidden" aria-label="Open menu" onClick={() => setOpen(true)}><Menu size={18} /></button>
          <button className="btn-plain hidden md:inline-flex" aria-label="Collapse sidebar" onClick={() => setSmall(!small)}><PanelLeft size={18} /></button>
          <span className="ml-auto truncate">{me.full_name}</span>
          <Bell />
          <ThemeToggle />
          <button className="btn-plain" aria-label="Sign out" onClick={logout}><LogOut size={18} /></button>
        </header>
        <main className="mx-auto max-w-6xl p-4 md:p-8"><Outlet /></main>
      </div>
      <ScrollRestoration />
    </div>
    </RealtimeProvider>
  );
}
