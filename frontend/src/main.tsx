import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ComponentType, StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom";
import { Skeleton } from "./components/ui";
import { ToastProvider } from "./context/toast";
import AppLayout from "./layouts/AppLayout";
import "./index.css";

const page = (load: () => Promise<{ default: ComponentType }>) => async () => ({ Component: (await load()).default });

const router = createBrowserRouter([
  {
    children: [
      { path: "/login", lazy: page(() => import("./pages/Login")) },
      { path: "/reset-password", lazy: page(() => import("./pages/Password")) },
      {
        element: <AppLayout />,
        children: [
          { path: "/", lazy: page(() => import("./pages/Overview")) },
          { path: "/attendance", lazy: page(() => import("./pages/Attendance")) },
          { path: "/leave", lazy: page(() => import("./pages/Leave")) },
          { path: "/projects", lazy: page(() => import("./pages/Projects")) },
          { path: "/projects/:id", lazy: page(() => import("./pages/Project")) },
          { path: "/tasks", lazy: page(() => import("./pages/Tasks")) },
          { path: "/performance", lazy: page(() => import("./pages/Performance")) },
          { path: "/analytics", lazy: page(() => import("./pages/Analytics")) },
          { path: "/announcements", lazy: page(() => import("./pages/Announcements")) },
          { path: "/calendar", lazy: page(() => import("./pages/Calendar")) },
          { path: "/teams", lazy: page(() => import("./pages/Teams")) },
          { path: "/settings", lazy: page(() => import("./pages/Settings")) },
          { path: "/messages", lazy: page(() => import("./pages/Messages")) },
          { path: "/notifications", lazy: page(() => import("./pages/Notifications")) },
          { path: "/employees", lazy: page(() => import("./pages/Employees")) },
          { path: "/employees/new", lazy: page(() => import("./pages/EmployeeForm")) },
          { path: "/employees/:id/edit", lazy: page(() => import("./pages/EmployeeForm")) },
          { path: "/admin", lazy: page(() => import("./pages/Admin")) },
          { path: "/employees/:id", lazy: page(() => import("./pages/Employee")) },
        ],
      },
      { path: "*", element: <Navigate to="/" replace /> },
    ],
  },
]);

const client = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1 } } });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <ToastProvider><RouterProvider router={router} fallbackElement={<Skeleton />} /></ToastProvider>
    </QueryClientProvider>
  </StrictMode>,
);
