import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useToast } from "../context/toast";
import { api } from "../lib/api";
import type { Conversation, Named, Page } from "../lib/types";

export function NewChat({ onCreated }: { onCreated: (id: string) => void }) {
  const [search, setSearch] = useState("");
  const [picked, setPicked] = useState<{ id: string; full_name: string }[]>([]);
  const [title, setTitle] = useState("");
  const toast = useToast();
  const contacts = useQuery({
    queryKey: ["contacts", search],
    queryFn: () => api<Page<Named & { full_name: string }>>(`/conversations/contacts?limit=8&sort_by=name&sort_order=asc&search=${encodeURIComponent(search)}`),
  });
  const start = async () => {
    try {
      const chat = await api<Conversation>("/conversations", "POST", { user_ids: picked.map((p) => p.id), title: picked.length > 1 ? title : null });
      setPicked([]);
      onCreated(chat.id);
    } catch (e) {
      toast((e as Error).message, true);
    }
  };
  return (
    <details className="panel mb-3">
      <summary className="cursor-pointer font-medium">New conversation</summary>
      <input className="input my-2" placeholder="Find people" aria-label="Find people" value={search} onChange={(e) => setSearch(e.target.value)} />
      {contacts.data?.items.map((c) => (
        <label key={c.id} className="flex gap-2 py-1">
          <input type="checkbox" checked={picked.some((p) => p.id === c.id)}
            onChange={(e) => setPicked(e.target.checked ? [...picked, c] : picked.filter((p) => p.id !== c.id))} />
          {c.full_name}
        </label>
      ))}
      {picked.length > 0 && <p className="my-2 text-sm">Selected: {picked.map((p) => p.full_name).join(", ")}</p>}
      {picked.length > 1 && <input className="input mb-2" placeholder="Group name" aria-label="Group name" value={title} onChange={(e) => setTitle(e.target.value)} />}
      <button className="btn" disabled={!picked.length || (picked.length > 1 && title.length < 2)} onClick={start}>Start</button>
    </details>
  );
}
