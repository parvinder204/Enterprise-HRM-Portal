import { useQuery } from "@tanstack/react-query";
import { Bell as BellIcon } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";

export function Bell() {
  const { data } = useQuery({ queryKey: ["notifications", "count"], queryFn: () => api<{ unread: number }>("/notifications?limit=1") });
  return (
    <Link to="/notifications" className="btn-plain relative" aria-label={`Notifications, ${data?.unread ?? 0} unread`}>
      <BellIcon size={18} />
      {!!data?.unread && <span className="absolute -right-1 -top-1 rounded-full bg-primary px-1.5 text-xs text-white">{data.unread > 99 ? "99+" : data.unread}</span>}
    </Link>
  );
}
