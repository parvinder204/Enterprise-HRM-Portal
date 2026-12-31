import { State } from "../components/ui";
import { useAction } from "../hooks/useAction";
import { useFeed } from "../hooks/useFeed";

interface Notice { id: string; title: string; body: string; read_at: string | null; created_at: string }

export default function Notifications() {
  const { query, items, sentinel } = useFeed<Notice>(["notifications"], "/notifications");
  const action = useAction(["notifications"]);
  return (
    <>
      <div className="mb-4 flex items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">Notifications</h1>
        <button className="btn-plain" onClick={() => action.mutate({ path: "/notifications/read-all", done: "All marked as read" })}>Mark all as read</button>
      </div>
      <State loading={query.isPending} error={query.error} retry={query.refetch} empty={!items.length && "You have no notifications."}>
        <ul className="panel divide-y divide-border py-0">
          {items.map((n) => (
            <li key={n.id} className="flex items-start justify-between gap-2 py-3">
              <div className="min-w-0">
                <p className={n.read_at ? "" : "font-bold"}>{n.title}</p>
                <p className="break-words text-sm">{n.body}</p>
                <p className="text-sm text-muted">{new Date(n.created_at).toLocaleString()}</p>
              </div>
              {!n.read_at && (
                <button className="btn-plain shrink-0" onClick={() => action.mutate({ path: `/notifications/${n.id}/read`, method: "PATCH", done: "Marked as read" })}>Mark read</button>
              )}
            </li>
          ))}
        </ul>
        {query.hasNextPage && (
          <div ref={sentinel} className="mt-3 text-center">
            <button className="btn-plain" disabled={query.isFetchingNextPage} onClick={() => query.fetchNextPage()}>Load more</button>
          </div>
        )}
      </State>
    </>
  );
}
