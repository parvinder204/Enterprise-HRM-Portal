import type { ReactNode } from "react";

export const Skeleton = () => (
  <div className="space-y-2" aria-label="Loading">
    {[0, 1, 2].map((i) => <div key={i} className="h-10 animate-pulse rounded-md bg-border motion-reduce:animate-none" />)}
  </div>
);

export function State({ loading, error, empty, retry, children }: {
  loading: boolean; error: Error | null; empty?: string | false; retry: () => void; children: ReactNode;
}) {
  if (loading) return <Skeleton />;
  if (error) return (
    <div role="alert" className="panel text-danger">
      <p>{error.message}</p>
      <button className="btn-plain mt-2" onClick={retry}>Try again</button>
    </div>
  );
  return <>{empty ? <p className="panel text-muted">{empty}</p> : children}</>;
}
