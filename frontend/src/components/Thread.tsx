import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useRealtime } from "../context/realtime";
import { useToast } from "../context/toast";
import { useFeed } from "../hooks/useFeed";
import { api } from "../lib/api";
import type { Conversation, Message } from "../lib/types";
import { FilesToggle } from "./Documents";
import { State } from "./ui";

export function Thread({ chat, userId }: { chat: Conversation; userId: string }) {
  const { query, items, sentinel } = useFeed<Message>(["messages", chat.id], `/conversations/${chat.id}/messages`);
  const { typing, send } = useRealtime();
  const [body, setBody] = useState("");
  const clientId = useRef(crypto.randomUUID());
  const lastTyped = useRef(0);
  const client = useQueryClient();
  const toast = useToast();
  const others = chat.members.filter((m) => m.user_id !== userId);
  const name = (id: string) => chat.members.find((m) => m.user_id === id)?.full_name ?? "Former member";
  const presence = useQuery({
    queryKey: ["presence", chat.id],
    queryFn: () => api<Record<string, boolean>>(`/conversations/presence?${others.map((m) => `user_ids=${m.user_id}`).join("&")}`),
    refetchInterval: 30_000,
    enabled: others.length > 0 && others.length <= 50,
  });

  useEffect(() => {
    if (chat.unread) api(`/conversations/${chat.id}/read`, "POST").then(() => client.invalidateQueries({ queryKey: ["conversations"] })).catch(() => undefined);
  }, [chat.id, chat.unread]);

  const post = useMutation({
    mutationFn: (text: string) => api(`/conversations/${chat.id}/messages`, "POST", { client_id: clientId.current, body: text }),
    onSuccess: () => {
      setBody("");
      clientId.current = crypto.randomUUID();
      client.invalidateQueries({ queryKey: ["messages", chat.id] });
    },
    onError: (e) => toast(e.message, true),
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (body.trim() && !post.isPending) post.mutate(body.trim());
  };
  const receipt = (at: string) => {
    const reached = (value: string | null) => !!value && new Date(value) >= new Date(at);
    if (others.every((m) => reached(m.last_read_at))) return "Read";
    return others.every((m) => reached(m.last_delivered_at)) ? "Delivered" : "Sent";
  };
  const writer = typing[chat.id];
  const online = others.filter((m) => presence.data?.[m.user_id]).length;

  return (
    <div className="panel flex h-[70vh] flex-col">
      <p className="text-sm text-muted">{writer ? `${name(writer)} is typing` : `${online} of ${others.length} online`}</p>
      <div className="max-h-48 overflow-y-auto"><FilesToggle owner="conversation" ownerId={chat.id} /></div>
      <State loading={query.isPending} error={query.error} retry={query.refetch}>
        <ul className="flex min-h-0 flex-1 flex-col-reverse gap-2 overflow-y-auto py-2">
          {items.map((m, i) => {
            const mine = m.sender_id === userId;
            return (
              <li key={m.id} className={`max-w-[85%] rounded-lg px-3 py-2 ${mine ? "self-end bg-accent" : "self-start border border-border"}`}>
                {!mine && <p className="text-sm font-bold">{name(m.sender_id)}</p>}
                <p className="whitespace-pre-wrap break-words">{m.body}</p>
                <p className="text-xs text-muted">{new Date(m.created_at).toLocaleString()}{mine && i === 0 ? `, ${receipt(m.created_at)}` : ""}</p>
              </li>
            );
          })}
          {query.hasNextPage && <li ref={sentinel} className="text-center"><button className="btn-plain" onClick={() => query.fetchNextPage()}>Load older</button></li>}
        </ul>
      </State>
      <form onSubmit={submit} className="mt-auto flex gap-2">
        <input className="input" aria-label="Message" placeholder="Write a message" maxLength={4000} value={body}
          onChange={(e) => {
            setBody(e.target.value);
            clientId.current = crypto.randomUUID();
            if (Date.now() - lastTyped.current > 2000) { lastTyped.current = Date.now(); send("typing", chat.id); }
          }} />
        <button className="btn" disabled={!body.trim() || post.isPending}>Send</button>
      </form>
    </div>
  );
}
