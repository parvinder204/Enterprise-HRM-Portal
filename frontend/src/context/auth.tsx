import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { Me } from "../lib/types";

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/auth/me"), retry: false, staleTime: 60_000 });
export const canSeeDirectory = (me: Me) => me.permission_names.includes("employees:read") || me.role_names.includes("Manager");
