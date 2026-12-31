import { useQuery, useQueryClient } from "@tanstack/react-query";
import { NewChat } from "../components/NewChat";
import { Pagination } from "../components/Pagination";
import { Thread } from "../components/Thread";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { useUrlState } from "../hooks/useUrlState";
import { api } from "../lib/api";
import type { Conversation, Page } from "../lib/types";

export default function Messages() {
  const { data: me } = useMe();
  const { params, page, update } = useUrlState();
  const client = useQueryClient();
  const query = useQuery({ queryKey: ["conversations", page], queryFn: () => api<Page<Conversation>>(`/conversations?limit=30&page=${page}`) });
  const selected = query.data?.items.find((c) => c.id === params.get("c"));
  const label = (c: Conversation) => c.title ?? c.members.find((m) => m.user_id !== me?.id)?.full_name ?? "Conversation";
  const open = async (id: string) => {
    await client.invalidateQueries({ queryKey: ["conversations"] });
    update("c", id);
  };
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Messages</h1>
      <div className="grid gap-4 md:grid-cols-[18rem_1fr]">
        <aside className={selected ? "hidden md:block" : ""}>
          <NewChat onCreated={open} />
          <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!query.data?.items.length && "Start a conversation to see it here."}>
            <ul className="space-y-1">
              {query.data?.items.map((c) => (
                <li key={c.id}>
                  <button className={`btn-plain w-full justify-between ${c.id === selected?.id ? "!bg-accent" : ""}`}
                    onClick={() => update("c", c.id)}>
                    <span className="truncate">{label(c)}</span>
                    {c.unread > 0 && <span className="rounded-full bg-primary px-2 text-sm text-white">{c.unread}</span>}
                  </button>
                </li>
              ))}
            </ul>
          </State>
          <Pagination meta={query.data?.pagination} onPage={(p) => update("page", String(p))} />
        </aside>
        {selected && me && (
          <section className="min-w-0">
            <button className="btn-plain mb-2 md:hidden" onClick={() => update("c", "")}>Back to conversations</button>
            <h2 className="mb-2 font-bold">{label(selected)}</h2>
            <Thread key={selected.id} chat={selected} userId={me.id} />
          </section>
        )}
      </div>
    </>
  );
}
