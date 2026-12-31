import { useQueryClient } from "@tanstack/react-query";
import { createContext, ReactNode, useContext, useEffect, useRef, useState } from "react";
import { api, ApiError } from "../lib/api";
import { useToast } from "./toast";

interface Realtime { typing: Record<string, string | undefined>; send: (type: string, conversation_id: string) => void }
const Context = createContext<Realtime>({ typing: {}, send: () => {} });
export const useRealtime = () => useContext(Context);

export function RealtimeProvider({ userId, children }: { userId: string; children: ReactNode }) {
  const client = useQueryClient();
  const toast = useToast();
  const socket = useRef<WebSocket>();
  const [typing, setTyping] = useState<Realtime["typing"]>({});
  const send = (type: string, conversation_id?: string) => {
    if (socket.current?.readyState === WebSocket.OPEN) socket.current.send(JSON.stringify({ type, conversation_id }));
  };

  useEffect(() => {
    let stopped = false;
    let delay = 1000;
    let retry: number;
    const timers: Record<string, number> = {};
    const refresh = (...keys: string[]) => keys.forEach((key) => client.invalidateQueries({ queryKey: [key] }));
    const connect = () => {
      const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/api/v1/ws`);
      socket.current = ws;
      ws.onopen = () => { delay = 1000; send("ping"); refresh("conversations", "messages", "notifications"); };
      ws.onmessage = ({ data: raw }) => {
        const { type, data } = JSON.parse(raw);
        const id: string = data.conversation_id;
        if (type === "typing") {
          setTyping((t) => ({ ...t, [id]: data.user_id }));
          clearTimeout(timers[id]);
          timers[id] = window.setTimeout(() => setTyping((t) => ({ ...t, [id]: undefined })), 3000);
        } else if (type === "notification") {
          toast(data.title);
          refresh("notifications", "/notifications?limit=5");
        } else {
          if (type === "message" && data.sender_id !== userId) send("delivered", id);
          if (type === "message") client.invalidateQueries({ queryKey: ["messages", id] });
          refresh("conversations");
        }
      };
      ws.onclose = () => {
        if (stopped) return;
        retry = window.setTimeout(async () => {
          try {
            await api("/auth/me");
          } catch (e) {
            if (e instanceof ApiError && e.status === 401) return void client.resetQueries({ queryKey: ["me"] });
          }
          if (!stopped) connect();
        }, delay);
        delay = Math.min(delay * 2, 30_000);
      };
    };
    connect();
    const ping = window.setInterval(() => send("ping"), 25_000);
    return () => {
      stopped = true;
      clearInterval(ping);
      clearTimeout(retry);
      Object.values(timers).forEach(clearTimeout);
      socket.current?.close();
    };
  }, [userId]);

  return <Context.Provider value={{ typing, send }}>{children}</Context.Provider>;
}
